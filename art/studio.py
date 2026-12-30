"""Materials, modelling tools, camera and lights shared by the models in this folder.
Units are tiles, +Y points into the water, +Z is up. The camera reproduces Factorio's projection."""

import bpy, bmesh, math, sys, os, argparse, random
import numpy as np
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--dirs", default="north,east,south,west")
ap.add_argument("--frames", default="0")
ap.add_argument("--px", type=int, default=128)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--passes", default="main,shadow,contact,glass")
ap.add_argument("--threads", type=int, default=3)
ap.add_argument("--angle", type=float, default=None)
ap.add_argument("--border", default="")
ap.add_argument("--pitch", type=float, default=None)
ap.add_argument("--wreck", action="store_true")
ap.add_argument("--icon", action="store_true")
ap.add_argument("--hide", default="")
A = ap.parse_args(argv)
NF = 32
V = Vector
RT = math.sqrt(2)
pi = math.pi
_ns = A.dirs in ("north", "south") and A.angle is None
FF, LF = (RT, 1.0) if _ns else (1.0, RT)
if A.angle is not None:
    FF = LF = 1.12


def P(x, y, z):
    return V((x * LF, y * FF, z))  # tiles to model space


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


# ------------------------------------------------------------------------------------------------- materials
def lin(h):
    c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(
        (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c
    ) + (1,)


class Graph:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()
        s.tc = s.n("ShaderNodeTexCoord")
        s.coord = s.tc.outputs["Object"]

    def n(s, k, **kw):
        x = s.t.nodes.new(k)
        for a, b in kw.items():
            setattr(x, a, b)
        return x

    def link(s, a, b):
        s.t.links.new(a, b)

    def put(s, sock, v):
        if isinstance(v, (int, float, tuple)):
            sock.default_value = v
        else:
            s.link(v, sock)

    def noise(s, scale, detail=5, rough=0.6, off=0.0, stretch=(1, 1, 1), dist=0.0):
        mp = s.n("ShaderNodeMapping")
        mp.inputs["Location"].default_value = (off, off * 0.7 + 3, off * 1.3)
        mp.inputs["Scale"].default_value = stretch
        s.link(s.coord, mp.inputs[0])
        x = s.n("ShaderNodeTexNoise")
        s.link(mp.outputs[0], x.inputs["Vector"])
        x.inputs["Scale"].default_value = scale
        x.inputs["Detail"].default_value = detail
        x.inputs["Roughness"].default_value = rough
        x.inputs["Distortion"].default_value = dist
        return x.outputs["Fac"]

    def step(s, f, a, b):
        x = s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        s.put(x.inputs[0], f)
        x.inputs[1].default_value = min(a, b)
        x.inputs[2].default_value = max(a, b)
        if a > b:
            x.inputs[3].default_value, x.inputs[4].default_value = 1, 0
        return x.outputs[0]

    def math(s, op, a, b=0.0, clamp=True):
        x = s.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        s.put(x.inputs[0], a)
        s.put(x.inputs[1], b)
        return x.outputs[0]

    def grey(s, v):
        x = s.n("ShaderNodeCombineColor")
        [s.put(k, v) for k in x.inputs]
        return x.outputs[0]

    def mix(s, f, a, b, mode="MIX"):
        x = s.n("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        s.put(x.inputs[0], f)
        s.put(x.inputs[6], a)
        s.put(x.inputs[7], b)
        return x.outputs[2]

    def fmix(s, f, a, b):
        x = s.n("ShaderNodeMix", data_type="FLOAT")
        s.put(x.inputs[0], f)
        s.put(x.inputs[2], a)
        s.put(x.inputs[3], b)
        return x.outputs[0]


def worn(
    name,
    a,
    b,
    bare=("#8d8578", "#5f584d"),
    rust=("#3f2215", "#8a4a1f"),
    chip=0.5,
    rust_amt=0.6,
    streak=0.7,
    grime=0.55,
    dust=0.35,
    rough=0.62,
    metallic=0.0,
    bare_metal=0.75,
    edge=0.7,
    bump=0.35,
    bevel=0.016,
    scale=1.0,
    wet=False,
    sym=0,
    scratch=0.35,
    runs_from=None,
):
    """Something that has stood outside for years: uneven paint or oxide, chipped where it gets knocked, with rust around
    the chips and running down from every seam, soot low down and dust on top."""
    g = Graph(name)
    out = g.n("ShaderNodeOutputMaterial")
    p = g.n("ShaderNodeBsdfPrincipled")
    geo = g.n("ShaderNodeNewGeometry")
    if sym:  # looks the same after a turn of 360/sym degrees, so that a spinning wheel loops without a jump
        xyz = g.n("ShaderNodeSeparateXYZ")
        g.link(g.tc.outputs["Object"], xyz.inputs[0])
        an = g.math(
            "MULTIPLY",
            g.math("ARCTAN2", xyz.outputs[1], xyz.outputs[0], False),
            float(sym),
            False,
        )
        rr = g.math(
            "ADD",
            g.math("POWER", xyz.outputs[0], 2.0, False),
            g.math("POWER", xyz.outputs[1], 2.0, False),
            False,
        )
        cmb = g.n("ShaderNodeCombineXYZ")
        g.link(
            g.math("MULTIPLY", g.math("COSINE", an, 0.0, False), 0.27, False),
            cmb.inputs[0],
        )
        g.link(
            g.math("MULTIPLY", g.math("SINE", an, 0.0, False), 0.27, False), cmb.inputs[1]
        )
        g.link(
            g.math("ADD", g.math("SQRT", rr, 0.0, False), xyz.outputs[2], False),
            cmb.inputs[2],
        )
        g.coord = cmb.outputs[0]
    bv = g.n("ShaderNodeBevel", samples=6)
    bv.inputs["Radius"].default_value = bevel
    dot = g.n("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    g.link(bv.outputs[0], dot.inputs[0])
    g.link(geo.outputs["Normal"], dot.inputs[1])
    ao = g.n("ShaderNodeAmbientOcclusion", samples=8)
    ao.inputs["Distance"].default_value = 0.20
    cavity = g.step(ao.outputs["AO"], 0.74, 0.22)
    near = g.step(ao.outputs["AO"], 0.97, 0.50)
    nz = g.n("ShaderNodeSeparateXYZ")
    g.link(geo.outputs["Normal"], nz.inputs[0])
    top = g.step(nz.outputs[2], 0.45, 0.92)
    ps = g.n("ShaderNodeSeparateXYZ")
    g.link(geo.outputs["Position"], ps.inputs[0])
    low = g.step(ps.outputs[2], 0.30, -0.30)
    broad = g.noise(1.5 * scale, 3, 0.55, 2.0)
    mid = g.noise(4.6 * scale, 6, 0.68, 7.0)
    fine = g.noise(13 * scale, 5, 0.7, 4.0)
    grain = g.noise(30 * scale, 3, 0.7, 11.0)
    run = g.noise(8.5 * scale, 4, 0.62, 9.0, (1.4, 1.4, 0.13))
    scr = g.noise(9 * scale, 3, 0.6, 17.0, (0.35, 3.2, 1.6))
    knocked = g.step(dot.outputs["Value"], 0.992, 0.90)
    # paint: blotchy, scratched and bleached
    col = g.mix(g.step(broad, 0.32, 0.68), lin(a), lin(b))
    tone = g.fmix(g.step(mid, 0.30, 0.70), 0.58, 1.30)
    col = g.mix(
        1.0,
        col,
        g.grey(g.math("MULTIPLY", tone, g.fmix(grain, 0.80, 1.20), False)),
        "MULTIPLY",
    )
    col = g.mix(
        g.math("MULTIPLY", g.step(scr, 0.56, 0.66), scratch),
        col,
        g.mix(0.5, lin(bare[0]), lin(a)),
    )
    # chips down to the metal
    where = g.math(
        "ADD",
        g.math(
            "ADD",
            mid,
            g.math("MULTIPLY", g.math("SUBTRACT", fine, 0.5, False), 0.16, False),
            False,
        ),
        g.math("MULTIPLY", knocked, 0.26 * edge, False),
        False,
    )
    lim = 0.80 - 0.27 * chip
    halo = g.step(where, lim - 0.050, lim - 0.005)
    chips = g.step(where, lim, lim + 0.02)
    # rust: blooms, halos around the chips, runs below the seams
    bloom = g.step(
        g.math(
            "ADD",
            g.noise(3.0 * scale, 6, 0.70, 21.0),
            g.math("MULTIPLY", near, 0.34, False),
            False,
        ),
        0.66,
        0.80,
    )
    runs = g.math("MULTIPLY", g.step(run, 0.43, 0.60), g.step(near, 0.02, 0.42))
    rm = g.math(
        "MAXIMUM",
        g.math("MULTIPLY", bloom, rust_amt),
        g.math(
            "MAXIMUM",
            g.math("MULTIPLY", halo, min(1.0, 0.35 + rust_amt)),
            g.math("MULTIPLY", runs, streak),
        ),
    )
    if runs_from:
        cx, cy, r0, r1, ztop, zlen = runs_from
        ob = g.n("ShaderNodeSeparateXYZ")
        g.link(g.coord, ob.inputs[0])
        dx = (
            g.math("SUBTRACT", g.math("ABSOLUTE", ob.outputs[0], 0.0, False), cx, False)
            if cx
            else ob.outputs[0]
        )
        dy = g.math("SUBTRACT", ob.outputs[1], cy, False)
        rad = g.math(
            "SQRT",
            g.math(
                "ADD",
                g.math("MULTIPLY", dx, dx, False),
                g.math("MULTIPLY", dy, dy, False),
                False,
            ),
            0.0,
            False,
        )
        side = (
            g.math("MULTIPLY", g.math("SIGN", ob.outputs[0], 0.0, False), 5.0, False)
            if cx
            else 0.0
        )

        def around(
            k, off
        ):  # noise that only changes with the angle, plus a little wobble
            v = g.n("ShaderNodeCombineXYZ")
            g.put(
                v.inputs[0],
                g.math(
                    "ADD",
                    g.math("MULTIPLY", g.math("DIVIDE", dx, rad, False), k, False),
                    side,
                    False,
                ),
            )
            g.put(
                v.inputs[1],
                g.math("MULTIPLY", g.math("DIVIDE", dy, rad, False), k, False),
            )
            g.put(
                v.inputs[2],
                g.math("ADD", g.math("MULTIPLY", ob.outputs[2], 0.35, False), off, False),
            )
            t = g.n("ShaderNodeTexNoise")
            g.link(v.outputs[0], t.inputs["Vector"])
            t.inputs["Scale"].default_value = 1.0
            t.inputs["Detail"].default_value = 4
            t.inputs["Roughness"].default_value = 0.65
            return t.outputs["Fac"]

        ragged = g.math(
            "MULTIPLY", g.math("SUBTRACT", around(6.5, 3.0), 0.40, False), 2.4, False
        )
        cap = g.step(
            g.math(
                "ADD",
                g.math("DIVIDE", g.math("SUBTRACT", rad, r0, False), r1 - r0, False),
                ragged,
                False,
            ),
            1.0,
            0.05,
        )
        wall = g.math(
            "MULTIPLY",
            g.step(
                g.math(
                    "ADD",
                    g.math(
                        "DIVIDE",
                        g.math("SUBTRACT", ztop, ob.outputs[2], False),
                        zlen,
                        False,
                    ),
                    g.math(
                        "MULTIPLY",
                        g.math("SUBTRACT", around(10.0, 8.0), 0.41, False),
                        4.2,
                        False,
                    ),
                    False,
                ),
                1.0,
                0.1,
            ),
            g.step(rad, r1, r1 + 0.02),
        )
        rm = g.math(
            "MAXIMUM",
            rm,
            g.math(
                "MULTIPLY",
                g.math("MAXIMUM", cap, wall),
                g.fmix(g.step(mid, 0.30, 0.62), 0.25, 0.92),
            ),
        )
    rcol = g.mix(
        g.step(
            g.math(
                "ADD",
                g.math("MULTIPLY", fine, 0.5, False),
                g.math("MULTIPLY", mid, 0.5, False),
                False,
            ),
            0.40,
            0.60,
        ),
        lin(rust[0]),
        lin(rust[1]),
    )
    metalc = g.mix(g.step(fine, 0.3, 0.7), lin(bare[1]), lin(bare[0]))
    col = g.mix(rm, col, rcol)
    col = g.mix(chips, col, metalc)
    rub = g.math(
        "MULTIPLY",
        g.step(dot.outputs["Value"], 0.985, 0.86),
        g.fmix(g.step(fine, 0.30, 0.60), 0.30, 0.85),
    )
    col = g.mix(rub, col, g.mix(0.45, lin(bare[0]), lin("#d8cdb4")))
    # grime in the creases and low down, dust on top
    film = g.math(
        "MAXIMUM",
        g.math(
            "MULTIPLY",
            g.step(g.noise(2.3 * scale, 5, 0.65, 41.0), 0.42, 0.72),
            grime * 0.75,
        ),
        g.math("MULTIPLY", low, g.fmix(mid, grime * 0.35, grime)),
    )
    col = g.mix(film, col, g.mix(1.0, col, lin("#54402c"), "MULTIPLY"))
    col = g.mix(g.math("MULTIPLY", cavity, 0.92), col, lin("#120d09"))
    col = g.mix(
        g.math(
            "MULTIPLY",
            g.math(
                "MULTIPLY", top, g.step(g.noise(3.6 * scale, 5, 0.7, 51.0), 0.40, 0.72)
            ),
            dust,
        ),
        col,
        lin("#9a8c6e"),
    )
    ro = g.fmix(mid, rough - 0.10, rough + 0.14)
    ro = g.fmix(g.math("MAXIMUM", chips, rub), ro, 0.36)
    ro = g.fmix(rm, ro, 0.88)
    ro = g.fmix(film, ro, 0.8)
    me = g.fmix(chips, float(metallic), bare_metal)
    me = g.fmix(rm, me, 0.05)
    me = g.fmix(cavity, me, 0.0)
    g.put(p.inputs["Base Color"], col)
    g.put(p.inputs["Metallic"], me)
    g.put(p.inputs["Roughness"], ro)
    hgt = g.math(
        "SUBTRACT",
        g.math(
            "ADD",
            g.math("MULTIPLY", mid, 1.1, False),
            g.math("MULTIPLY", fine, 0.55, False),
            False,
        ),
        g.math("MULTIPLY", chips, 0.25, False),
        False,
    )
    b1 = g.n("ShaderNodeBump")
    b1.inputs["Strength"].default_value = bump
    b1.inputs["Distance"].default_value = 0.030
    g.put(b1.inputs["Height"], hgt)
    b2 = g.n("ShaderNodeBevel", samples=4)
    b2.inputs["Radius"].default_value = 0.010
    g.link(b2.outputs[0], b1.inputs["Normal"])
    g.link(b1.outputs[0], p.inputs["Normal"])
    sh = p.outputs[0]
    if wet:
        f = g.step(ps.outputs[2], -0.58, -0.38)
        tr = g.n("ShaderNodeBsdfTransparent")
        ms = g.n("ShaderNodeMixShader")
        g.link(f, ms.inputs[0])
        g.link(tr.outputs[0], ms.inputs[1])
        g.link(sh, ms.inputs[2])
        sh = ms.outputs[0]
    g.link(sh, out.inputs[0])
    return g.m


def plain(name, c, rough=0.5, metallic=0.0):
    g = Graph(name)
    o = g.n("ShaderNodeOutputMaterial")
    p = g.n("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = lin(c)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metallic
    g.link(p.outputs[0], o.inputs[0])
    return g.m


def fluid_material():
    """Pale liquid whose streaks come from the mesh; the game tints it."""
    g = Graph("fluid")
    o = g.n("ShaderNodeOutputMaterial")
    p = g.n("ShaderNodeBsdfPrincipled")
    at = g.n("ShaderNodeVertexColor", layer_name="c")
    g.link(at.outputs[0], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.16
    p.inputs["Metallic"].default_value = 0.0
    g.link(p.outputs[0], o.inputs[0])
    return g.m


_tank = (
    (0.70 if A.icon else 0.61) * LF,
    (-0.62 if A.icon else -1.02 if _ns or A.angle is not None else -1.06) * FF,
)
_basin = (0.32 if _ns or A.angle is not None else 0.30) * FF
M = dict(
    pipe=worn(
        "pipe",
        "#8f8a76",
        "#6a6454",
        rust=("#4a2611", "#94531c"),
        rust_amt=0.6,
        chip=0.35,
        metallic=0.65,
        rough=0.40,
        grime=0.6,
        dust=0.05,
    ),
    tank=worn(
        "tank",
        "#aaae9c",
        "#7d8376",
        rust=("#6a340f", "#cc7d1c"),
        chip=0.46,
        rust_amt=0.7,
        streak=0.9,
        grime=0.55,
        dust=0.08,
        scratch=0.5,
        metallic=0.40,
        rough=0.42,
        runs_from=(*_tank, 0.13, 0.33, 0.56, 0.20),
    ),
    newer=worn(
        "newer",
        "#5b6a58",
        "#414d42",
        rust=("#5a2b0e", "#b0661b"),
        chip=0.40,
        rust_amt=0.5,
        streak=0.7,
        grime=0.6,
        dust=0.10,
        scratch=0.3,
        metallic=0.40,
        rough=0.40,
        runs_from=(*_tank, 0.13, 0.24, 0.54, 0.10),
    ),
    olive=worn(
        "olive",
        "#66705f",
        "#485045",
        rust=("#4a2611", "#b0661b"),
        chip=0.46,
        rust_amt=0.65,
        streak=0.9,
        grime=0.65,
        dust=0.12,
        metallic=0.40,
        rough=0.44,
        runs_from=(0, _basin, 0.70, 0.80, 0.44, 0.16),
    ),
    ochre=worn(
        "ochre",
        "#c08d25",
        "#956a1c",
        bare=("#8f8d86", "#55534d"),
        rust=("#3d2010", "#7d4418"),
        chip=0.66,
        rust_amt=0.6,
        streak=0.6,
        grime=0.7,
        dust=0.05,
        scratch=0.0,
        metallic=0.25,
        rough=0.44,
        edge=1.3,
    ),
    copper=worn(
        "copper",
        "#8a5038",
        "#5c3627",
        bare=("#c78e6a", "#80503a"),
        rust=("#2a1710", "#5b3a28"),
        chip=0.42,
        rust_amt=0.5,
        metallic=0.75,
        rough=0.38,
        grime=0.65,
        dust=0.05,
        streak=0.6,
    ),
    brass=worn(
        "brass",
        "#7d6a45",
        "#574930",
        bare=("#b39d6d", "#75633f"),
        rust=("#33200f", "#6a451d"),
        chip=0.40,
        rust_amt=0.5,
        metallic=0.7,
        rough=0.40,
        grime=0.6,
        dust=0.05,
        streak=0.5,
    ),
    iron=worn(
        "iron",
        *(("#c9bfa9", "#9c927f") if A.icon else ("#6c655b", "#47423b")),
        bare=("#c2bbae", "#8a8378"),
        rust=("#40241a", "#8a4c22"),
        chip=0.52,
        edge=1.35,
        rust_amt=0.75,
        metallic=0.70,
        rough=0.38,
        grime=0.6,
        dust=0.0,
        streak=0.3,
        sym=3,
    ),
    gear=worn(
        "gear",
        "#6c655b",
        "#47423b",
        bare=("#c2bbae", "#8a8378"),
        rust=("#40241a", "#8a4c22"),
        chip=0.52,
        edge=1.35,
        rust_amt=0.65,
        metallic=0.70,
        rough=0.38,
        grime=0.6,
        dust=0.0,
        streak=0.3,
    ),
    steel=worn(
        "steel",
        "#75766e",
        "#50524b",
        rust=("#4a2611", "#a05f1f"),
        chip=0.46,
        rust_amt=0.75,
        metallic=0.60,
        rough=0.42,
        grime=0.65,
        dust=0.12,
    ),
    deck=worn(
        "deck",
        "#5f6257",
        "#45483f",
        rust=("#4a270f", "#9c5a1c"),
        chip=0.40,
        rust_amt=0.85,
        metallic=0.45,
        rough=0.46,
        grime=0.6,
        dust=0.18,
        scratch=0.45,
    ),
    dark=worn(
        "dark",
        "#474741",
        "#2e2f2b",
        bare=("#8f887b", "#5b554a"),
        chip=0.42,
        rust_amt=0.65,
        metallic=0.55,
        rough=0.44,
        grime=0.5,
        dust=0.1,
    ),
    pile=worn(
        "pile",
        "#4d4538",
        "#332d25",
        chip=0.3,
        rust_amt=0.8,
        rough=0.7,
        grime=0.7,
        dust=0.0,
        wet=True,
    ),
    red=worn(
        "red",
        "#8a2f1f",
        "#5f2218",
        chip=0.60,
        rust_amt=0.5,
        rough=0.45,
        grime=0.6,
        dust=0.05,
        edge=1.2,
    ),
    basin=worn(
        "basin",
        "#4c473d",
        "#332f28",
        rust=("#3b2015", "#7d4320"),
        chip=0.3,
        rust_amt=0.8,
        metallic=0.3,
        rough=0.6,
        grime=0.7,
        dust=0.0,
    ),
    fluid=fluid_material(),
    gloss=plain("gloss", "#000000", 0.13),
    black=worn(
        "black",
        "#33312d",
        "#24221f",
        chip=0.2,
        rust_amt=0.12,
        rough=0.6,
        grime=0.4,
        dust=0.15,
    ),
    void=plain("void", "#050505", 0.9),
    dial=plain("dial", "#8f8769", 0.5),
    led=plain("led", "#24302a", 0.15),
    wire=plain("wire", "#2f8f45", 0.4),
)
# ------------------------------------------------------------------------------------------------- geometry
root = bpy.data.objects.new("root", None)
sc.collection.objects.link(root)
CUR = "inlet"
STRAIGHT = {"fluid", "inlet"}
dice = random.Random(11)


def part(n):
    global CUR
    CUR = n


def holder(loc):
    o = bpy.data.objects.new("h", None)
    o["g"] = CUR
    sc.collection.objects.link(o)
    o.parent = root
    o.location = loc
    return o


def add(bm, mat, parent=None, bevel=0.0, sharp=35):
    if (
        parent is None and CUR not in STRAIGHT
    ):  # dented and settled; the same everywhere, so joints stay closed
        for v in bm.verts:
            v.co += (
                noise.noise_vector(v.co * 1.7) * 0.011
                + noise.noise_vector(v.co * 5.3 + V((7, 3, 1))) * 0.005
            )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp):
            e.smooth = False
    me = bpy.data.meshes.new("m")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M[mat])
    o = bpy.data.objects.new("o", me)
    sc.collection.objects.link(o)
    o.parent = parent or root
    o["g"] = CUR
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width = bevel
        b.segments = 3
        b.limit_method = "ANGLE"
        b.angle_limit = math.radians(sharp)
        w = o.modifiers.new("w", "WEIGHTED_NORMAL")
        w.keep_sharp = False
    return o


def basis(d):
    d = V(d).normalized()
    u = V((1, 0, 0)) if abs(d.x) < 0.9 else V((0, 1, 0))
    u = (u - d * u.dot(d)).normalized()
    return d, u, d.cross(u)


def lathe(
    profile,
    mat,
    at=(0, 0, 0),
    axis=(0, 1, 0),
    seg=56,
    parent=None,
    bevel=0.0,
    closed=False,
):
    """Revolves (distance along axis, radius) pairs."""
    d, u, v = basis(axis)
    at = V(at)
    bm = bmesh.new()
    rings = []
    for t, r in profile:
        rings.append(
            [
                bm.verts.new(
                    at
                    + d * t
                    + (u * math.cos(2 * pi * i / seg) + v * math.sin(2 * pi * i / seg))
                    * r
                )
                for i in range(seg)
            ]
        )
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for a, b in pairs:
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return add(bm, mat, parent, bevel)


def sweep(points, radius, mat, seg=20, parent=None, caps=True, squash=1.0):
    """A tube along points; radius is a number or a function of 0..1."""
    pts = [V(p) for p in points]
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + (b - a).length)
    bm = bmesh.new()
    rings = []
    _, u, _ = basis(pts[1] - pts[0])
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        r = radius(L[i] / L[-1]) if callable(radius) else radius
        rings.append(
            [
                bm.verts.new(
                    p
                    + u * math.cos(2 * pi * k / seg) * r * squash
                    + w * math.sin(2 * pi * k / seg) * r
                )
                for k in range(seg)
            ]
        )
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    if caps:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return add(bm, mat, parent)


def curve(ctrl, n=14):
    """Catmull-Rom through control points, for cables and thin pipes."""
    P = [V(c) for c in ctrl]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    o = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(n):
            t = i / n
            o.append(
                0.5
                * (
                    (2 * b)
                    + (c - a) * t
                    + (2 * a - 5 * b + 4 * c - d) * t * t
                    + (3 * b - a - 3 * c + d) * t**3
                )
            )
    return o + [P[-2]]


def elbowed(ctrl, r, n=8):
    """Straight runs joined by tight bends of radius r."""
    P = [V(c) for c in ctrl]
    o = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        i = b + (a - b).normalized() * r
        j = b + (c - b).normalized() * r
        for k in range(n + 1):
            t = k / n
            o.append(i * (1 - t) ** 2 + b * 2 * t * (1 - t) + j * t * t)
    return o + [P[-1]]


def box(c, s, mat, rot=None, bevel=0.012, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bm.transform(Matrix.Diagonal((*s, 1)))
    if rot:
        bm.transform(rot.to_4x4())
    bm.transform(Matrix.Translation(c))
    return add(bm, mat, parent, bevel)


def beam(a, b, w, h, mat, parent=None, bevel=0.008, channel=False):
    a, b = V(a), V(b)
    d = b - a
    R = d.to_track_quat("Y", "Z").to_matrix()
    m = (a + b) / 2
    if not channel:
        return box(m, (w, d.length, h), mat, R, bevel, parent)
    t = h * 0.24  # I-section
    box(m + R @ V((0, 0, h / 2 - t / 2)), (w, d.length, t), mat, R, 0.005, parent)
    box(m - R @ V((0, 0, h / 2 - t / 2)), (w, d.length, t), mat, R, 0.005, parent)
    return box(m, (w * 0.34, d.length, h - t), mat, R, 0.003, parent)


def bolts(
    at, axis, r, n, mat="steel", size=0.02, h=0.022, phase=0.0, parent=None, arc=2 * pi
):
    d, u, v = basis(axis)
    for i in range(n):
        lost, tilt = dice.random() < 0.09, 1.0 if parent else dice.uniform(0.86, 1.14)
        if lost and n > 6 and parent is None:
            continue
        t = arc * (i + phase) / n
        p = V(at) + (u * math.cos(t) + v * math.sin(t)) * r
        lathe(
            [(-0.01, size * 1.25), (0.003, size * 1.25)],
            "iron" if parent else "dark",
            p,
            axis,
            12,
            parent,
        )
        lathe(
            [(0, size * tilt), (h * 0.7, size * tilt), (h, size * 0.7)],
            "iron" if parent else {"brass": "steel"}.get(mat, mat),
            p,
            axis,
            6,
            parent,
        )


def bolt(p, axis, mat="steel", size=0.018, h=0.022, parent=None):
    bolts(p, axis, 0, 1, mat, size, h, parent=parent)


def flange(y, r, w, mat, at, axis, n, parent=None, bmat="steel", inset=0.035):
    lathe([(y, r), (y + w, r)], mat, at, axis, 64, parent, bevel=0.009)
    d = V(axis).normalized()
    bolts(V(at) + d * (y + w), axis, r - inset, n, bmat, parent=parent, phase=0.5)
    bolts(V(at) + d * y, -d, r - inset, n, bmat, parent=parent, phase=0.5)


def gear(x, r, teeth, w, at, mat, parent, spokes=5, hub=0.05):
    bm = bmesh.new()
    o = []
    k = teeth * 4
    h = 0.15 * r + 0.012
    for i in range(k):
        a = 2 * pi * i / k
        rr = r if i % 4 in (1, 2) else r - h
        a += (-0.12 if i % 4 == 1 else 0.12 if i % 4 == 2 else 0) * 2 * pi / k * 2
        o.append((math.cos(a) * rr, math.sin(a) * rr))
    ri = r - h - 0.045
    f = []
    for s in (-1, 1):
        f.append(
            (
                [bm.verts.new((x + s * w / 2, c, z)) for c, z in o],
                [
                    bm.verts.new(
                        (
                            x + s * w / 2,
                            ri * math.cos(2 * pi * i / k),
                            ri * math.sin(2 * pi * i / k),
                        )
                    )
                    for i in range(k)
                ],
            )
        )
    for i in range(k):
        j = (i + 1) % k
        for oo, ii in f:
            bm.faces.new((oo[i], oo[j], ii[j], ii[i]))
        bm.faces.new((f[0][0][i], f[0][0][j], f[1][0][j], f[1][0][i]))
        bm.faces.new((f[0][1][i], f[0][1][j], f[1][1][j], f[1][1][i]))
    bm.transform(Matrix.Translation(at))
    add(bm, mat, parent, 0.004)
    for i in range(spokes):
        a = 2 * pi * i / spokes
        beam(
            V(at) + V((x, 0, 0)),
            V(at) + V((x, math.cos(a) * (ri + 0.01), math.sin(a) * (ri + 0.01))),
            0.045 if r > 0.15 else 0.03,
            w * 0.6,
            mat,
            parent,
            0.005,
        )
    lathe(
        [(x - w * 0.9, hub), (x + w * 0.9, hub)],
        mat,
        at,
        (1, 0, 0),
        24,
        parent,
        bevel=0.006,
    )
    lathe(
        [(x, hub * 0.5), (x + w * 1.5, hub * 0.5)],
        "brass",
        at,
        (1, 0, 0),
        16,
        parent,
        bevel=0.004,
    )


lat, fwd, up = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def loft(rings, mat, closed=False, bevel=0.0, caps=True):
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(vs[0])
    for p, q in list(zip(vs, vs[1:])) + ([(vs[-1], vs[0])] if closed else []):
        for i in range(n):
            bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
    if not closed and caps:
        bm.faces.new(vs[0][::-1])
        bm.faces.new(vs[-1])
    return add(bm, mat, None, bevel)


def arc(profile, mat, at, a0, a1, seg=72, bevel=0.0):
    """A ring about the vertical with a gap; profile is a closed loop of (height, radius)."""
    bm = bmesh.new()
    R = [
        [
            bm.verts.new(V(at) + V((math.sin(a) * r, math.cos(a) * r, z)))
            for z, r in profile
        ]
        for a in [a0 + (a1 - a0) * i / seg for i in range(seg + 1)]
    ]
    n = len(profile)
    for p, q in zip(R, R[1:]):
        for i in range(n):
            bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
    bm.faces.new(R[0])
    bm.faces.new(R[-1][::-1])
    return add(bm, mat, None, bevel)


def plate(outline, z0, z1, mat, parent=None, bevel=0.01):
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in outline]
    b = [bm.verts.new((x, y, z1)) for x, y in outline]
    n = len(a)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    return add(bm, mat, parent, bevel)


def leds(c, along, out, n=3, gap=0.085):
    """A lamp strip: dark bezel with n lenses."""
    c, a, o = V(c), V(along).normalized(), V(out).normalized()
    u = a.cross(o)
    R = Matrix((a, u, o)).transposed()
    box(c, (gap * n + 0.05, 0.10, 0.04), "dark", R, 0.012)
    for i in range(n):
        box(
            c + a * (i - (n - 1) / 2) * gap + o * 0.022,
            (0.058, 0.050, 0.022),
            "led",
            R,
            0.012,
        )


def patch(c, n, w, h, mat="steel", turn=0.0, t=0.018):
    """A plate bolted over a hole, not quite level."""
    n = V(n).normalized()
    u = V((1, 0, 0)) if abs(n.x) < 0.7 else V((0, 1, 0))
    u = (u - n * u.dot(n)).normalized()
    v = n.cross(u)
    a = math.radians(turn)
    u, v = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
    box(V(c) + n * t * 0.5, (w, h, t), mat, Matrix((u, v, n)).transposed(), 0.006)
    for i in (-1, 1):
        for j in (-1, 1):
            bolt(
                V(c) + n * t + u * i * (w / 2 - 0.03) + v * j * (h / 2 - 0.03),
                n,
                "dark",
                0.015,
                0.014,
            )


def weld(pts, r=0.013, mat="dark"):
    """A lumpy bead."""
    k = dice.random() * 9
    sweep(pts, lambda s: r * (1 + 0.45 * noise.noise(V((s * 46 + k, k, 0)))), mat, 7)


def ring(c, r, z, a0=0.0, a1=2 * pi, n=48):
    return [
        V(c)
        + V(
            (
                math.sin(a0 + (a1 - a0) * i / n) * r,
                math.cos(a0 + (a1 - a0) * i / n) * r,
                z,
            )
        )
        for i in range(n + 1)
    ]


def hoses(pts, r, mat, k):
    sweep(pts, lambda s: r * (1 + 0.13 * abs(math.sin(pi * k * s)) ** 0.6), mat, 20)


# ------------------------------------------------------------------------------------------------- camera, light
cam = bpy.data.cameras.new("c")
co = bpy.data.objects.new("c", cam)
sc.collection.objects.link(co)
sc.camera = co
T = 7
cam.type = "ORTHO"
cam.sensor_fit = "HORIZONTAL"
cam.ortho_scale = T
cam.clip_end = 100
r = sc.render
if A.pitch is None:
    co.rotation_euler = (pi / 4, 0, 0)
    co.location = (0, -20, 20)
    r.pixel_aspect_x = 1
else:
    q = math.radians(A.pitch)
    co.rotation_euler = (pi / 2 - q, 0, 0)
    co.location = V((0, -math.cos(q), math.sin(q))) * 28 + V((0, 0, 0.2))
r.engine = "CYCLES"
r.resolution_x = r.resolution_y = T * A.px
r.film_transparent = True
r.image_settings.color_mode = "RGBA"
r.image_settings.color_depth = "16"
r.threads_mode = "FIXED"
r.threads = A.threads
r.use_persistent_data = True
r.filter_size = 1.1
c = sc.cycles
c.samples = A.samples
c.use_denoising = True
c.max_bounces = 5
c.transparent_max_bounces = 6
c.use_adaptive_sampling = True
c.adaptive_threshold = 0.02
sc.view_settings.view_transform = "Standard"


def sun(d, e, ang, col=(1, 1, 1)):
    l = bpy.data.lights.new("s", "SUN")
    l.energy = e
    l.angle = math.radians(ang)
    l.color = col
    o = bpy.data.objects.new("s", l)
    sc.collection.objects.link(o)
    o.rotation_euler = V(d).to_track_quat("-Z", "Y").to_euler()
    return o


key = sun((0.55, -0.02, -1.0), 6.6, 6, (1, 0.96, 0.87))
rim = sun((-1.0, 0.55, -0.6), 0.8, 25, (1.0, 0.74, 0.5))
cast = sun((1.0, 0.12, -1.0), 4, 5)
cast.hide_render = True
# studio: dark warm room with a big softbox up left and a rusty glow from below, so metal has something to reflect
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
nt = w.node_tree
nt.nodes.clear()


def N(k, **kw):
    x = nt.nodes.new(k)
    for a, b in kw.items():
        setattr(x, a, b)
    return x


tc = N("ShaderNodeTexCoord")
acc = None


def lobe(direction, a, b, col, strength):
    global acc
    d = N("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    nt.links.new(tc.outputs["Generated"], d.inputs[0])
    d.inputs[1].default_value = V(direction).normalized()
    m = N("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    nt.links.new(d.outputs["Value"], m.inputs[0])
    m.inputs[1].default_value = a
    m.inputs[2].default_value = b
    m.inputs[4].default_value = strength
    e = N("ShaderNodeBackground")
    e.inputs[0].default_value = (*col, 1)
    nt.links.new(m.outputs[0], e.inputs[1])
    if acc:
        s = N("ShaderNodeAddShader")
        nt.links.new(acc, s.inputs[0])
        nt.links.new(e.outputs[0], s.inputs[1])
        acc = s.outputs[0]
    else:
        acc = e.outputs[0]


lobe((0, 0, 1), -1.0, 1.0, (0.50, 0.54, 0.55), 0.30)
lobe((-0.55, -0.35, 0.85), 0.80, 0.93, (1, 0.95, 0.84), 2.8)
lobe((0.75, 0.5, 0.55), 0.86, 0.97, (0.75, 0.82, 1.0), 0.7)
lobe((0.5, -0.8, -0.25), 0.55, 0.95, (1, 0.55, 0.28), 0.5)
lobe((-0.9, 0.2, -0.1), 0.7, 0.97, (1, 0.55, 0.25), 0.55)
wo = N("ShaderNodeOutputWorld")
nt.links.new(acc, wo.inputs[0])
black = N("ShaderNodeBackground")
black.inputs[1].default_value = 0
amb = N("ShaderNodeBackground")
amb.inputs[1].default_value = 1.0
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.30))
plane = bpy.context.object
plane.is_shadow_catcher = True
