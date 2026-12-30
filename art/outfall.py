"""Models and renders the offshore outfall: a geared turbine basin that spills over the shore.
See studio.py for units, camera and materials."""

from studio import *

# ------------------------------------------------------------------------------------------------- the machine
# Two inlets rise into copper surge domes and feed an open basin. A toothed turbine wheel, driven by an electric pinion,
# pushes the fluid under a sluice gate and down an open chute.
NS = FF > 1.2 or A.angle is not None
IC = A.icon
ZT = 0.14
HK = 1.18
RW = 0.85
YB = 0.32 if NS else 0.30
YF = 0.92 if NS else 1.10
YG = YB + (RW + 0.135) / FF
YL = 1.47 if NS else 1.68
HC = 0.50
HL = 0.66
YP = -1.5
Y0 = -1.40
DX, DY, DR = 0.61, (-1.02 if NS else -1.06), 0.335
DH = 0.40
SC = -1 if A.dirs == "west" else 1  # SC: the side that faces the viewer, east and west
if IC:
    YL, HL, DX, DY, DR = 1.42, 0.70, 0.70, -0.62, 0.38
ZF = ZT + 0.27 * HK
ZR = ZT + 0.40 * HK
ZL = ZT + 0.12 * HK
# deck: a chamfered plate-steel plinth
part("deck")


def octo(x, y0, y1, c, z):
    X = x * LF
    a, b = y0 * FF, y1 * FF
    return [
        V(q)
        for q in (
            (-X + c, a, z),
            (X - c, a, z),
            (X, a + c, z),
            (X, b - c, z),
            (X - c, b, z),
            (-X + c, b, z),
            (-X, b - c, z),
            (-X, a + c, z),
        )
    ]


loft(
    [
        octo(0.985, Y0 - 0.015, YF + 0.03, 0.20, -0.29),
        octo(0.985, Y0 - 0.015, YF + 0.03, 0.20, -0.22),
        octo(0.965, Y0, YF + 0.01, 0.19, -0.20),
        octo(0.915, Y0 + 0.04, YF - 0.03, 0.17, ZT - 0.06),
        octo(0.915, Y0 + 0.04, YF - 0.03, 0.17, ZT - 0.05),
    ],
    "deck",
    bevel=0.012,
)
loft(
    [
        octo(0.945, Y0 + 0.02, YF - 0.008, 0.18, ZT - 0.055),
        octo(0.945, Y0 + 0.02, YF - 0.008, 0.18, ZT),
    ],
    "dark",
    bevel=0.014,
)
loft(
    [
        octo(0.90, Y0 + 0.05, YF - 0.04, 0.17, ZT - 0.01),
        octo(0.90, Y0 + 0.05, YF - 0.04, 0.17, ZT + 0.012),
    ],
    "deck",
    bevel=0.008,
)
O = octo(0.945, Y0 + 0.02, YF - 0.008, 0.18, ZT - 0.028)
lo = octo(0.972, Y0 - 0.005, YF + 0.015, 0.19, -0.20)
hi = octo(0.92, Y0 + 0.036, YF - 0.026, 0.172, ZT - 0.065)
for i in range(8):
    a, b = O[i], O[(i + 1) % 8]
    e = b - a
    nrm = V((e.y, -e.x, 0)).normalized()
    k = max(2, int(e.length / 0.19))
    for j in range(k):
        bolt(a + e * ((j + 0.5) / k) + nrm * 0.0, nrm, "brass", 0.020, 0.018)
    p, q, r_, s_ = lo[i], lo[(i + 1) % 8], hi[(i + 1) % 8], hi[i]
    w = (q - p).length
    face = lambda u, v: (p * (1 - u) + q * u) * (1 - v) + (s_ * (1 - u) + r_ * u) * v
    fn = ((q - p).cross(s_ - p)).normalized()
    for u in (
        [0.0, 1.0]
        if w < 0.5
        else [0.0, 0.27, 0.73, 1.0]
        if w < 2.2
        else [0.0, 0.18, 0.36, 0.64, 0.82, 1.0]
    ):
        beam(
            face(u, 0.02) + fn * 0.004,
            face(u, 0.98) + fn * 0.004,
            0.045,
            0.03,
            "deck",
            bevel=0.008,
        )
    if w > 0.5:
        m = face(0.5, 0.52) + fn * 0.012
        leds(m, q - p, fn)
        hw_ = 0.085 if w < 2.2 else 0.062
        for u in (0.135, 0.865) if w < 2.2 else (0.09, 0.91):
            for v in (0.28, 0.44, 0.60, 0.76):
                beam(
                    face(u - hw_, v) + fn * 0.002,
                    face(u + hw_, v) + fn * 0.002,
                    0.022,
                    0.035,
                    "black",
                    bevel=0.004,
                )
        for u in () if w < 2.2 else (0.27, 0.73):
            lathe(
                [(0, 0.105), (0.022, 0.105)], "dark", face(u, 0.52), fn, 28, bevel=0.008
            )
            lathe(
                [(0.015, 0.075), (0.04, 0.075), (0.05, 0.05)],
                "steel",
                face(u, 0.52),
                fn,
                24,
                bevel=0.008,
            )
            bolts(face(u, 0.52) + fn * 0.022, fn, 0.09, 8, "brass", 0.012, 0.012)
# years of repairs: odd plates, a grating, cables and thin pipes that were added when they were needed
if not IC:
    for x, y, w_, h_, m, t in (
        ((-0.62, 0.98, 0.34, 0.26, "steel", 4), (0.70, -1.26, 0.30, 0.20, "olive", -3))
        if NS
        else (
            (-0.66, -0.78, 0.34, 0.28, "steel", 5),
            (0.62, 0.86, 0.30, 0.24, "olive", -4),
            (-0.80, 0.86, 0.22, 0.26, "steel", 3),
        )
    ):
        c_ = P(x, min(y, YF - 0.16), ZT + 0.012)
        patch(c_, up, w_, h_, m, t)
    for i, s_ in enumerate((-1, 1)):
        u = 0.50 if NS else 0.43
        a, b = (O[3 + i * 4], O[4 + i * 4]) if False else (None, None)
    for s_ in (-1, 1):
        x = s_ * 0.955
        o_ = x + s_ * 0.050
        pipe_ = [
            P(x, Y0 + 0.30, -0.16),
            P(o_, Y0 + 0.36, -0.155),
            P(o_, 0.22, -0.155),
            P(o_, 0.28, 0.0),
            P(o_, YF - 0.42, 0.0),
            P(x - s_ * 0.02, YF - 0.36, 0.0),
        ]
        sweep(
            elbowed(pipe_, 0.05), 0.028, "copper" if s_ < 0 else "steel", 12
        )  # passes under the lamps
        for y in (-0.85, -0.05, 0.42):
            box(
                P(o_, y, -0.155 if y < 0.25 else 0.0),
                (0.085, 0.05, 0.085),
                "dark",
                None,
                0.01,
            )
# pilings carry the part that hangs over the water
part("pile")
for x in (-0.80, 0.80):
    c_ = P(x, YF - 0.14, 0)
    lathe([(-0.95, 0.085), (-0.27, 0.085)], "pile", c_, up, 20)
    lathe([(-0.36, 0.125), (-0.28, 0.125)], "dark", c_, up, 20, bevel=0.012)
beam(P(-0.80, YF - 0.14, -0.40), P(0.80, YF - 0.14, -0.40), 0.05, 0.07, "pile")
# inlets, sized to the game's pipe
part("inlet")
for x in (-0.5, 0.5):
    a_ = P(x, YP, 0)
    lathe(
        [(0, 0.33), (0.06, 0.33), (0.06, 0.25), (0, 0.25)],
        "pipe",
        a_,
        fwd,
        closed=True,
        bevel=0.012,
    )
    lathe([(0.01, 0.255), (0.03, 0.255)], "void", a_, fwd)
    lathe([(0.04, 0.262), (0.42 * FF, 0.262)], "pipe", a_, fwd)
    bolts(a_ + V((0, 0.06, 0)), fwd, 0.297, 12, "dark", 0.018, 0.02)
    c_ = P(x, Y0 + 0.02, 0)
    lathe([(-0.02, 0.325), (0.05, 0.325)], "steel", c_, fwd, bevel=0.014)
    bolts(c_ + V((0, -0.02, 0)), (0, -1, 0), 0.295, 12, "dark", 0.018, 0.018)
# surge domes
part("dome")


def dome(c, r, h, s_):
    """A pressure tank: rolled sheet with a weld seam, a bolted girth flange, a pressed lid and whatever was fitted since."""
    skin = "tank" if s_ < 0 else "newer"
    c = V(c)
    lathe([(0, r + 0.07), (0.05, r + 0.07)], "dark", c, up, 48, bevel=0.012)
    bolts(c + V((0, 0, 0.05)), up, r + 0.042, 12, "steel", 0.019, 0.020)
    lid = [
        (h + 0.03 + math.sin(t) * r * 0.62, math.cos(t) * (r - 0.01))
        for t in [pi / 2 * i / 12 for i in range(1, 12)]
    ]
    lathe(
        [(0.04, r - 0.005), (h, r - 0.005), (h + 0.03, r - 0.01)]
        + lid
        + [(h + 0.03 + r * 0.62, 0.03)],
        skin,
        c,
        up,
        56,
    )
    lathe([(h - 0.045, r + 0.038), (h - 0.004, r + 0.038)], skin, c, up, 48, bevel=0.008)
    lathe(
        [(h + 0.004, r + 0.038), (h + 0.040, r + 0.038)], "steel", c, up, 48, bevel=0.008
    )
    bolts(c + V((0, 0, h + 0.040)), up, r + 0.012, 18, "dark", 0.015, 0.016)
    weld(ring(c, r - 0.002, 0.13))
    a = -0.9 * s_
    weld(
        [
            c
            + V(
                (
                    math.sin(a) * (r - 0.002),
                    math.cos(a) * (r - 0.002),
                    0.05 + 0.30 * i / 8,
                )
            )
            for i in range(9)
        ]
    )
    for a0, a1, z0, z1, m in (
        ((2.55, 3.25, 0.17, 0.31, "steel"),)
        if s_ < 0
        else ((3.35, 3.95, 0.15, 0.33, "olive"),)
    ):  # riveted patch on the side one sees
        for turn in (0.0, pi / 2, pi, -pi / 2) if not NS else (0.0, pi):
            arc(
                [(z0, r - 0.01), (z0, r + 0.016), (z1, r + 0.016), (z1, r - 0.01)],
                m,
                c,
                a0 + turn,
                a1 + turn,
                10,
                0.004,
            )
            [
                bolt(
                    c + V((math.sin(q) * (r + 0.016), math.cos(q) * (r + 0.016), z)),
                    (math.sin(q), math.cos(q), 0),
                    "dark",
                    0.013,
                    0.012,
                )
                for q in (a0 + turn + 0.08, a1 + turn - 0.08)
                for z in (z0 + 0.03, z1 - 0.03)
            ]
    z = h + 0.03 + r * 0.62
    lathe(
        [(z - 0.07, 0.155), (z - 0.005, 0.155), (z + 0.01, 0.135)],
        "steel",
        c,
        up,
        28,
        bevel=0.010,
    )
    bolts(c + V((0, 0, z - 0.002)), up, 0.125, 8, "dark", 0.016, 0.018)
    lathe(
        [(z, 0.078), (z + 0.09, 0.078), (z + 0.105, 0.06)], "iron", c, up, 18, bevel=0.010
    )
    for q in (1.1, 1.1 + pi):
        b_ = c + V((math.sin(q) * r * 0.70, math.cos(q) * r * 0.70, h + 0.03 + r * 0.42))
        box(
            b_, (0.03, 0.075, 0.085), "steel", Matrix.Rotation(-q, 3, "Z"), 0.008
        )  # lifting lugs
    return c + V((0, 0, z + 0.10))


def bolts_ring(c, r, n):
    for i in range(n):
        a = 2 * pi * i / n
        bolt(
            c + V((math.cos(a) * r, math.sin(a) * r, 0)),
            (math.cos(a), math.sin(a), 0),
            "dark",
            0.015,
            0.012,
        )


tops = [dome(P(s_ * DX, DY, ZT + 0.01), DR, DH, s_) for s_ in (-1, 1)]
if not IC:  # a relief pipe on one tank, a sight glass and a bypass on the other
    k = -1 if A.dirs != "south" else 1
    a_ = P(DX, DY, ZT + 0.01) + V((0.13, 0.12 * k, DH + 0.20))
    sweep(
        elbowed(
            [
                a_,
                a_ + V((0, 0, 0.20)),
                a_ + V((0.17, 0.05 * k, 0.20)),
                a_ + V((0.17, 0.05 * k, -0.34)),
            ],
            0.05,
        ),
        0.034,
        "pipe",
        12,
    )
    lathe(
        [(-0.02, 0.055), (0.025, 0.055)],
        "dark",
        a_ + V((0, 0, 0.05)),
        up,
        16,
        bevel=0.006,
    )
    b_ = P(-DX, DY, ZT + 0.01) + V((-0.14, 0.10 * k, DH + 0.18))
    sweep(
        elbowed(
            [
                b_,
                b_ + V((0, 0, 0.13)),
                b_ + V((-0.18, 0, 0.13)),
                b_ + V((-0.18, 0, -0.45)),
            ],
            0.045,
        ),
        0.032,
        "pipe",
        12,
    )
    lathe(
        [(-0.02, 0.05), (0.02, 0.05)],
        "steel",
        b_ + V((-0.18, 0, -0.12)),
        up,
        14,
        bevel=0.006,
    )
    lathe(
        [(-0.02, 0.05), (0.02, 0.05)],
        "steel",
        b_ + V((-0.18, 0, -0.36)),
        up,
        14,
        bevel=0.006,
    )
# walking beam: rocks over the domes and works a piston in each
part("beam")
zb = tops[0].z + 0.20
pv = V((0, tops[0].y, zb))
arm = DX * LF
if not IC:
    rock = holder(pv)
    o_ = [
        (-arm - 0.10, 0.035),
        (-arm * 0.5, 0.075),
        (0, 0.105),
        (arm * 0.5, 0.075),
        (arm + 0.10, 0.035),
        (arm + 0.10, -0.035),
        (arm * 0.5, -0.075),
        (0, -0.105),
        (-arm * 0.5, -0.075),
        (-arm - 0.10, -0.035),
    ]
    for y_ in (-0.048, 0.048):
        bm = bmesh.new()
        a_ = [bm.verts.new((x, y_ - 0.030, z)) for x, z in o_]
        b_ = [bm.verts.new((x, y_ + 0.030, z)) for x, z in o_]
        n = len(o_)
        for i in range(n):
            bm.faces.new((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i]))
        bm.faces.new(a_[::-1])
        bm.faces.new(b_)
        add(bm, "ochre", rock, 0.008)
    for k in (-1, -0.5, 0, 0.5, 1):
        lathe(
            [(-0.085, 0.030 if k else 0.055), (0.085, 0.030 if k else 0.055)],
            "gear",
            (k * arm, 0, 0),
            fwd,
            20,
            rock,
            bevel=0.008,
        )
    for k in (-0.75, -0.5, -0.25, 0.25, 0.5, 0.75):
        box((k * arm, 0, 0.0), (0.035, 0.10, 0.045), "gear", None, 0.006, rock)
    rods = [holder(V((s_ * arm, pv.y, zb))) for s_ in (-1, 1)]
    for r_ in rods:
        lathe([(-0.40, 0.032), (0.0, 0.032)], "steel", (0, 0, 0), up, 14, r_)
        lathe(
            [(-0.12, 0.055), (-0.06, 0.055)], "gear", (0, 0, 0), up, 18, r_, bevel=0.008
        )
    yc = P(0, (-1.10 if NS else -1.285), 0).y
    for y_ in (-0.115, 0.115):
        beam(
            (0, yc if not NS else pv.y + y_, ZT + 0.40),
            (0, pv.y + y_, zb + 0.03),
            0.075,
            0.045,
            "pipe",
        )
        lathe(
            [(-0.03, 0.062), (0.03, 0.062)],
            "steel",
            (0, pv.y + y_, zb),
            fwd,
            20,
            bevel=0.008,
        )
# feed pipes sweep from the domes into the side of the basin
part("feed")
cb = P(0, YB, 0)
for s_ in (-1, 1):
    a_ = P(s_ * DX, DY, ZT + 0.21)
    ang = math.radians(126 if NS else 128)
    hit = cb + V(
        (s_ * math.sin(ang) * (RW - 0.02), math.cos(ang) * (RW - 0.02), ZT + 0.21)
    )
    dirn = V((s_ * math.sin(ang), math.cos(ang), 0))
    pts = (
        curve(
            [
                a_ + V((0, DR - 0.05, 0)),
                a_ + V((s_ * 0.03, DR + 0.12, 0)),
                hit + dirn * 0.17 + V((0, -0.08, 0)),
                hit + dirn * 0.02,
            ],
            10,
        )
        if NS
        else curve(
            [
                a_ + V((-s_ * 0.04, DR - 0.05, 0)),
                a_ + V((-s_ * 0.05, DR + 0.10, 0)),
                hit + dirn * 0.16 + V((0, -0.06, 0)),
                hit + dirn * 0.02,
            ],
            10,
        )
    )
    if s_ < 0:
        sweep(pts, 0.115, "pipe", 24)
    else:
        hoses(pts, 0.112, "copper", 9)
    for i in (4, len(pts) - 4) if s_ > 0 else (5, len(pts) // 2 + 1, len(pts) - 4):
        d = pts[min(i + 1, len(pts) - 1)] - pts[i - 1]
        lathe([(-0.034, 0.152), (-0.004, 0.152)], "dark", pts[i], d, 26, bevel=0.007)
        lathe([(0.004, 0.152), (0.034, 0.152)], "steel", pts[i], d, 26, bevel=0.007)
# basin
part("basin")
gap = math.asin(HC / (RW - 0.05))
g2 = 2 * pi - gap
lathe([(ZT, RW + 0.10), (ZT + HK * 0.05, RW + 0.10)], "dark", cb, up, 80, bevel=0.014)
bolts(cb + V((0, 0, ZT + HK * 0.05)), up, RW + 0.065, 30, "brass", 0.018, 0.018)
arc(
    [
        (ZT + HK * 0.04, RW - 0.10),
        (ZT + HK * 0.04, RW - 0.01),
        (ZT + HK * 0.10, RW + 0.035),
        (ZT + HK * 0.17, RW + 0.05),
        (ZT + HK * 0.25, RW + 0.035),
        (ZT + HK * 0.31, RW - 0.01),
        (ZT + HK * 0.31, RW - 0.10),
    ],
    "olive",
    cb,
    gap,
    g2,
)
arc(
    [
        (ZT + HK * 0.295, RW - 0.115),
        (ZT + HK * 0.295, RW + 0.035),
        (ZT + HK * 0.345, RW + 0.035),
        (ZT + HK * 0.345, RW - 0.115),
    ],
    "ochre",
    cb,
    gap,
    g2,
    bevel=0.012,
)
weld(ring(cb, RW + 0.020, ZT + HK * 0.285, gap + 0.05, g2 - 0.05, 70), 0.012)
for i, a in enumerate(
    (0.86, 1.32, 1.95, 2.62, 3.36, 4.02, 4.60, 5.10, 5.52)
):  # seams, with a gusset at every other one
    q = lambda r, z: cb + V((math.sin(a) * r, math.cos(a) * r, z))
    path = [
        q(RW + 0.012, ZT + HK * 0.07),
        q(RW + 0.042, ZT + HK * 0.11),
        q(RW + 0.056, ZT + HK * 0.17),
        q(RW + 0.042, ZT + HK * 0.24),
        q(RW + 0.010, ZT + HK * 0.29),
    ]
    if i % 2:
        weld(path)
    else:
        box(
            q(RW + 0.055, ZT + HK * 0.15),
            (0.045, 0.10, HK * 0.23),
            "steel",
            Matrix.Rotation(-a, 3, "Z"),
            0.008,
        )
for a0, a1, m in (
    (2.08, 2.50, "steel"),
    (3.55, 3.88, "ochre"),
    (1.45, 1.80, "tank"),
    (4.70, 5.00, "steel"),
):
    arc(
        [
            (ZT + HK * 0.09, RW + 0.02),
            (ZT + HK * 0.11, RW + 0.062),
            (ZT + HK * 0.17, RW + 0.074),
            (ZT + HK * 0.23, RW + 0.062),
            (ZT + HK * 0.25, RW + 0.02),
        ],
        m,
        cb,
        a0,
        a1,
        12,
        0.004,
    )
lathe([(ZT + HK * 0.01, RW - 0.09), (ZT + HK * 0.03, RW - 0.09)], "basin", cb, up, 60)
# chute: floor, flared walls with rolled brass lips
part("chute")


def cp(t):
    y = (cb.y + math.cos(gap) * (RW - 0.10)) * (1 - t) + YL * FF * t
    return (
        y,
        HC + (HL * (1 if NS else 1.12) - HC) * t**1.5,
        ZT + HK * 0.10 - 0.10 * t**1.4,
    )


K = 10
for s_ in (-1, 1):
    rings = []
    for i in range(K + 1):
        y, hw, zb = cp(i / K)
        zt = ZT + HK * 0.345 - 0.13 * (i / K) ** 1.6
        rings.append(
            [
                V((s_ * (hw + dx), y, z))
                for dx, z in (
                    (-0.01, zb - 0.06),
                    (0.05, zb - 0.06),
                    (0.065, zt),
                    (0.005, zt),
                )
            ]
        )
    loft(rings, "olive", bevel=0.008)
    top = [
        V(
            (
                s_ * (cp(i / K)[1] + 0.035),
                cp(i / K)[0],
                ZT + HK * 0.355 - 0.13 * (i / K) ** 1.6,
            )
        )
        for i in range(K + 1)
    ]
    sweep(top, 0.034, "steel", 10)
    lathe([(-0.02, 0.045), (0.03, 0.045)], "dark", top[-1], fwd, 16, bevel=0.01)
    for i in (4, 7):
        y, hw, zb = cp(i / K)
        beam(
            (s_ * (hw + 0.07), y, zb - 0.07),
            (s_ * (hw + 0.085), y, ZT + HK * 0.31 - 0.13 * (i / K) ** 1.6),
            0.05,
            0.045,
            "steel",
            bevel=0.01,
        )
loft(
    [
        [
            V((-cp(i / K)[1], cp(i / K)[0], cp(i / K)[2] - 0.05)),
            V((cp(i / K)[1], cp(i / K)[0], cp(i / K)[2] - 0.05)),
            V((cp(i / K)[1], cp(i / K)[0], cp(i / K)[2])),
            V((-cp(i / K)[1], cp(i / K)[0], cp(i / K)[2])),
        ]
        for i in range(K + 1)
    ],
    "basin",
    bevel=0.006,
)
y, hw, zb = cp(1)
beam(
    (-hw - 0.05, y, zb + 0.045),
    (hw + 0.05, y, zb + 0.045),
    0.06,
    0.21,
    "ochre",
    bevel=0.014,
)
for i in range(7):
    bolt((-hw + 2 * hw * (i + 0.5) / 7, y + 0.03, zb - 0.035), fwd, "dark", 0.017, 0.014)
for s_ in (-1, 1):
    beam(
        P(0, YF - 0.05, -0.12) + V((s_ * hw * 0.7, 0, 0)),
        V((s_ * hw * 0.8, y - 0.10, zb - 0.08)),
        0.07,
        0.07,
        "dark",
    )
# sluice gate
part("gate")
yg = YG * FF
pw = HC + 0.13
zc = ZT + HK * 0.60
for s_ in (-1, 1):
    box((s_ * pw, yg, (ZT + zc) / 2 - 0.02), (0.11, 0.12, zc - ZT), "steel", bevel=0.016)
    box((s_ * pw, yg, ZT + HK * 0.03), (0.19, 0.20, 0.06), "dark", bevel=0.014)
    bolt((s_ * pw, yg + 0.06, ZT + HK * 0.40), fwd, "brass", 0.022, 0.02)
    bolt((s_ * pw, yg - 0.06, ZT + HK * 0.40), (0, -1, 0), "brass", 0.022, 0.02)
box((0, yg, zc - 0.012), (2 * pw + 0.15, 0.10, 0.105), "ochre", bevel=0.010)
for s_ in (-1, 1):
    box((0, yg + s_ * 0.068, zc), (2 * pw + 0.17, 0.034, 0.135), "ochre", bevel=0.010)
for x in (-0.44, -0.27, 0.27, 0.44):
    lathe([(0.030, 0.036), (0.0425, 0.036)], "void", (x, yg, zc), up, 16)
for s_ in (-1, 1):
    box((s_ * (pw + 0.03), yg, zc + 0.05), (0.15, 0.12, 0.04), "steel", None, 0.008)
    box((0, yg, ZT + HK * 0.49), (2 * HC + 0.10, 0.05, 0.13), "steel", bevel=0.012)
for i in range(4):
    box(
        ((i - 1.5) * 0.21, yg, ZT + HK * 0.49), (0.035, 0.075, 0.115), "dark", bevel=0.008
    )
for s_ in (-1, 1):
    leds((0, yg + s_ * 0.085, zc), (1, 0, 0), (0, s_, 0))
for s_ in (-1, 1):
    lathe(
        [(0, 0.045), (0.035, 0.045)],
        "brass",
        (s_ * pw * 0.86, yg, zc + 0.06),
        up,
        20,
        bevel=0.008,
    )
lathe([(0.05, 0.060), (0.11, 0.060)], "brass", (0, yg, zc), up, 20, bevel=0.010)
lathe([(0.10, 0.026), (0.21, 0.026)], "steel", (0, yg, zc), up, 12)
wz = zc + 0.165
sweep(
    [
        V((math.cos(2 * pi * i / 40) * 0.145, yg + math.sin(2 * pi * i / 40) * 0.145, wz))
        for i in range(41)
    ],
    0.030,
    "red",
    12,
    caps=False,
)
for i in range(3):
    a = pi * i / 3 + 0.4
    beam(
        (-math.cos(a) * 0.14, yg - math.sin(a) * 0.14, wz),
        (math.cos(a) * 0.14, yg + math.sin(a) * 0.14, wz),
        0.034,
        0.03,
        "red",
        bevel=0.006,
    )
lathe([(-0.02, 0.050), (0.035, 0.050)], "brass", (0, yg, wz), up, 20, bevel=0.008)
# turbine wheel: toothed ring, six swept blades, hub
part("wheel")


def cog(R_, n, h, z0, z1, ri, mat, parent, phase=0.0):
    o = []
    for i in range(n):
        for k, r_ in ((-0.30, R_), (-0.17, R_ + h), (0.17, R_ + h), (0.30, R_)):
            a = 2 * pi * (i + phase + k) / n
            o.append((math.cos(a) * r_, math.sin(a) * r_))
    m = len(o)
    inn = [
        (math.cos(math.atan2(y, x)) * ri, math.sin(math.atan2(y, x)) * ri) for x, y in o
    ]
    bm = bmesh.new()
    L = [
        [bm.verts.new((x, y, z)) for x, y in ps]
        for ps, z in ((o, z0), (o, z1), (inn, z1), (inn, z0))
    ]
    for p, q in zip(L, L[1:] + L[:1]):
        for i in range(m):
            bm.faces.new((p[i], p[(i + 1) % m], q[(i + 1) % m], q[i]))
    return add(bm, mat, parent, 0.008, 30)


wheel = holder(cb + V((0, 0, ZR)))
BL, BT = (5, 2.1) if IC else (6, 1.35)
cog(
    RW - 0.015,
    *(
        (14, 0.13, -0.06, 0.06, RW - 0.20)
        if IC
        else (24, 0.085, -0.042, 0.042, RW - 0.155)
    ),
    "iron",
    wheel,
)
for i in range(24):
    a = 2 * pi * (i + 0.5) / 24
    bolt(
        (math.cos(a) * (RW - 0.085), math.sin(a) * (RW - 0.085), 0.042),
        up,
        "dark",
        0.019,
        0.016,
        wheel,
    )
for i in range(BL):
    a0 = 2 * pi * i / BL
    pts = []
    for k in range(9):
        u = k / 8
        r_ = 0.12 + (RW - 0.24) * u
        a = a0 + 0.62 * u**1.3
        pts.append(
            (
                V((math.cos(a) * r_, math.sin(a) * r_, 0)),
                V((-math.sin(a - 0.3), math.cos(a - 0.3), 0)),
            )
        )
    loft(
        [
            [
                p + n * 0.020 * BT + V((0, 0, -0.15)),
                p - n * 0.020 * BT + V((0, 0, -0.15)),
                p - n * 0.026 * BT + V((0, 0, 0.020)),
                p + n * 0.026 * BT + V((0, 0, 0.020)),
            ]
            for p, n in pts
        ],
        "iron",
        bevel=0.006,
    ).parent = wheel
lathe(
    [(-0.16, 0.21), (0.03, 0.21), (0.075, 0.175), (0.10, 0.13)],
    "iron",
    (0, 0, 0),
    up,
    40,
    wheel,
    bevel=0.014,
)
lathe(
    [(0.09, 0.075), (0.17, 0.068), (0.19, 0.04)],
    "iron",
    (0, 0, 0),
    up,
    6,
    wheel,
    bevel=0.008,
)
bolts((0, 0, 0.066), up, 0.165, 6, "dark", 0.015, 0.016, parent=wheel)
# electric pinion
part("motor")
RP = 0.28
ph = 0.0
pc = cb + V((-math.sin(ph) * (RW + RP + 0.02), -math.cos(ph) * (RW + RP + 0.02), 0))
lathe([(ZT, 0.285), (ZT + HK * 0.045, 0.285)], "dark", pc, up, 32, bevel=0.012)
lathe([(ZT + HK * 0.04, 0.205), (ZT + HK * 0.33, 0.205)], "steel", pc, up, 36)
for i in range(16):
    a = 2 * pi * i / 16
    box(
        pc + V((math.cos(a) * 0.218, math.sin(a) * 0.218, ZT + HK * 0.175)),
        (0.045, 0.022, 0.22),
        "dark",
        Matrix.Rotation(a, 3, "Z"),
        0.005,
    )
for z in (ZT + HK * 0.065, ZT + HK * 0.305):
    lathe([(z - 0.03, 0.248), (z + 0.03, 0.248)], "steel", pc, up, 36, bevel=0.010)
pinion = holder(pc + V((0, 0, ZR)))
cog(RP - 0.055, 8, 0.095, -0.040, 0.048, 0.07, "gear", pinion, 0.5)
lathe(
    [(-0.06, 0.11), (0.065, 0.11), (0.085, 0.08)],
    "gear",
    (0, 0, 0),
    up,
    24,
    pinion,
    bevel=0.008,
)
lathe([(0.06, 0.032), (0.10, 0.032)], "dark", (0, 0, 0), up, 6, pinion, bevel=0.004)
# small fittings: gauge, conduit, wire
part("trim")


def gauge(c, n):
    n = V(n).normalized()
    lathe([(0, 0.082), (0.05, 0.082)], "brass", c, n, 28, bevel=0.012)
    lathe([(0.045, 0.062), (0.054, 0.062)], "dial", c, n, 24)
    u = n.cross(V((1, 0, 0)) if abs(n.x) < 0.7 else V((0, 1, 0))).normalized()
    beam(
        V(c) + n * 0.058 - u * 0.01,
        V(c) + n * 0.058 + (u * 0.7 + n.cross(u) * 0.7) * 0.05,
        0.014,
        0.008,
        "red",
        bevel=0,
    )


if not NS:
    for s_ in (-1, 1):  # transformer blocks beside the basin
        b_ = P(s_ * 0.845, 0.42, ZT)
        box(b_ + V((0, 0, 0.05)), (0.25, 0.50, 0.10), "dark", bevel=0.016)
        for i in range(6):
            box(
                b_ + V((0, -0.19 + 0.076 * i, 0.15)),
                (0.22, 0.034, 0.14),
                "steel",
                bevel=0.008,
            )
        for k in (-1, 1):
            sweep(
                [b_ + V((k * 0.06, -0.23, 0.17)), b_ + V((k * 0.06, 0.23, 0.17))],
                0.028,
                "copper",
                12,
            )
for s_ in (-1, 1):
    g_ = P(s_ * 0.83, YF - 0.17, ZT) if NS else P(s_ * 0.80, YF - 0.20, ZT)
    lathe([(0, 0.030), (0.17, 0.030)], "brass", g_, up, 12)
    gauge(
        g_ + V((0, 0, 0.20)),
        (0, -0.55 if s_ > 0 else 0.55, 0.8) if NS else (s_ * 0.55, 0, 0.8),
    )
if NS:
    hose = curve(
        [
            pc + V((0.20, -0.02, ZT + 0.16)),
            pc + V((0.34, 0.02, ZT + 0.12)),
            pc + V((0.42, -0.18, ZT + 0.10)),
            P(DX, DY, 0) + V((-DR - 0.06, 0.10, ZT + 0.09)),
        ],
        8,
    )
    sweep(hose, lambda s: 0.042 + 0.010 * math.cos(2 * pi * s * 8), "black", 14)
# home of the circuit connector, which the game draws on top: a control cabinet between the domes when the machine runs up
# the screen, a bolted plate on the near side of the deck when it runs across
part("mount")
if NS and not IC:
    q = P(0, -1.10, 0)
    f_ = -1 if A.dirs == "north" else 1
    box(q + V((0, 0, ZT + 0.33)), (0.51, 0.30, 0.66), "steel", bevel=0.022)
    box(q + V((0, 0, ZT + 0.03)), (0.50, 0.36, 0.06), "dark", bevel=0.014)
    box(q + V((0, 0, ZT + 0.665)), (0.55, 0.35, 0.05), "dark", bevel=0.014)
    box(q + V((0, f_ * 0.155, ZT + 0.34)), (0.485, 0.03, 0.56), "dark", bevel=0.012)
    for x in (-0.218, 0.218):
        for z in (0.09, 0.59):
            bolt(q + V((x, f_ * 0.17, ZT + z)), (0, f_, 0), "brass", 0.018, 0.014)
    for x in (-0.12, 0.12):
        sweep(
            curve(
                [
                    q + V((x, -f_ * 0.10, ZT + 0.64)),
                    q + V((x * 1.1, -f_ * 0.17, ZT + 0.74)),
                    q + V((x * 1.3, -f_ * 0.24, ZT + 0.40)),
                    q + V((x * 1.3, -f_ * 0.26, ZT + 0.06)),
                ],
                6,
            ),
            0.024,
            "black",
            10,
        )
if not NS and not IC:
    for s_ in (-1, 1):
        q = P(s_ * 0.79, -0.33, ZT)
        box(q + V((0, 0, 0.02)), (0.48, 0.66, 0.04), "dark", bevel=0.012)
        for x in (-0.20, 0.20):
            for y in (-0.29, 0.29):
                bolt(q + V((x, y, 0.04)), up, "brass", 0.020, 0.018)
        if s_ == SC:
            box(q + V((-s_ * 0.10, 0, 0.24)), (0.14, 0.54, 0.44), "steel", bevel=0.020)
            box(q + V((-s_ * 0.02, 0, 0.25)), (0.04, 0.50, 0.39), "dark", bevel=0.010)
            for y in (-0.10, 0.10):
                sweep(
                    curve(
                        [
                            q + V((-s_ * 0.12, y, 0.44)),
                            q + V((-s_ * 0.16, y * 1.05, 0.54)),
                            q + V((-s_ * 0.27, y * 1.15, 0.42)),
                            q + V((-s_ * 0.34, y * 1.2, 0.16)),
                        ],
                        6,
                    ),
                    0.024,
                    "black",
                    10,
                )
        else:
            box(q + V((0, 0, 0.055)), (0.34, 0.42, 0.05), "steel", bevel=0.014)
            lathe([(0.07, 0.10), (0.10, 0.10)], "brass", q, up, 24, bevel=0.010)
    box(P(0, -1.285, ZT + 0.21), (0.34, 0.13, 0.42), "steel", bevel=0.018)
# ------------------------------------------------------------------------------------------------- fluid surface
part("fluid")
rng = np.random.default_rng(4)
NR, NA = 54, 224
rr = np.linspace(0.10, RW - 0.085, NR)
aa = np.arange(NA) * 2 * pi / NA
RR, AA = np.meshgrid(rr, aa, indexing="ij")
modes = []
for i in range(110):
    r0 = 0.14 + 0.66 * rng.random()
    m = int(rng.integers(1, 7))
    w = 0.75 - 0.55 * (r0 - 0.14) / 0.66
    n = max(1, round(m * w * (0.8 + 0.4 * rng.random())))
    modes.append(
        (
            r0,
            0.022 + 0.05 * rng.random(),
            m,
            n,
            rng.random() * 2 * pi,
            3.2 + 2.0 * rng.random(),
            1 / (m**0.3),
        )
    )


def mesh(nv, faces):
    me = bpy.data.meshes.new("f")
    me.from_pydata([(0, 0, 0)] * nv, [], faces)
    me.color_attributes.new("c", "FLOAT_COLOR", "POINT")
    me.materials.append(M["fluid"])
    o = bpy.data.objects.new("f", me)
    sc.collection.objects.link(o)
    o.parent = root
    o["g"] = "fluid"
    for p in me.polygons:
        p.use_smooth = True
    return o


pool = mesh(
    NR * NA,
    [
        (i * NA + j, (i + 1) * NA + j, (i + 1) * NA + (j + 1) % NA, i * NA + (j + 1) % NA)
        for i in range(NR - 1)
        for j in range(NA)
    ],
)
NX, NY = 56, 60
stream = mesh(
    NX * NY,
    [
        (i * NX + j, i * NX + j + 1, (i + 1) * NX + j + 1, (i + 1) * NX + j)
        for i in range(NY - 1)
        for j in range(NX - 1)
    ],
)
sm = [
    (
        int(rng.integers(1, 4)),
        rng.random() * 2 * pi,
        (rng.random() * 2 - 1) * 46,
        0.4 + 0.6 * rng.random(),
    )
    for _ in range(60)
]


def put(o, xyz, c):
    me = o.data
    me.vertices.foreach_set("co", xyz.astype("f4").ravel())
    q = np.repeat(np.clip(c, 0, 1).ravel()[:, None], 4, 1)
    q[:, 3] = 1
    me.color_attributes["c"].data.foreach_set("color", q.astype("f4").ravel())
    me.update()


def shade(h, g):
    h = (h - h.mean()) / h.std()
    g = (g - g.mean()) / g.std()
    return (
        0.34
        + 0.09 * h
        + 0.50 * np.exp(-((g / 0.20) ** 2)) * np.clip(0.35 + 0.55 * h, 0, 1)
        + 0.16 * np.clip(h - 1.1, 0, 1)
    )


def flow(f):
    t = f / NF
    h = np.zeros_like(RR)
    g = np.zeros_like(RR)
    for i, (r0, w, m, n, ph_, k, a) in enumerate(modes):
        q = (
            a
            * np.exp(-(((RR - r0) / w) ** 2))
            * np.cos(m * AA + k * m * 0.35 * np.log(RR) - 2 * pi * n * t + ph_)
        )
        h += q
        g += q * (1 if i % 2 else -1) * (1.3 if i % 3 else 0.4)
    put(
        pool,
        np.stack(
            [
                cb.x + RR * np.cos(AA),
                cb.y + RR * np.sin(AA),
                ZF - 0.05 * np.exp(-((RR / 0.27) ** 2)) + 0.0035 * h,
            ],
            -1,
        ),
        shade(h, g),
    )
    s = np.linspace(0, 1, NY)[:, None]
    q = np.linspace(-1, 1, NX)[None, :]
    y0 = cb.y + math.cos(gap) * (RW - 0.10) - 0.06
    yy = y0 + (YL * FF + 0.015 - y0) * s
    hw = HC + (HL * (1 if NS else 1.12) - HC) * s**1.5
    h = np.zeros((NY, NX))
    g = np.zeros((NY, NX))
    for i, (n, p_, kx, a) in enumerate(sm):
        w = (
            a
            * np.cos(kx * q * 0.55 + p_ + 0.8 * np.sin(2 * q + p_))
            * np.cos(2 * pi * n * ((yy - y0) / 1.7 - t) + p_ * 3)
        )
        h += w
        g += w * (1 if i % 2 else -1)
    zz = (
        ZF
        - 0.02
        - (ZF - 0.02 - ZL - 0.03) * s**1.3
        - 0.012 * np.clip((s - 0.8) / 0.2, 0, 1) ** 2
    )
    put(
        stream,
        np.stack(
            [
                q * hw,
                np.broadcast_to(yy, h.shape),
                zz + 0.0035 * h * (1 - 0.8 * np.clip((s - 0.75) / 0.25, 0, 1)),
            ],
            -1,
        ),
        shade(h, g) * (1 - 0.35 * np.clip((s - 0.7) / 0.3, 0, 1))
        + 0.17 * np.clip((s - 0.35) / 0.65, 0, 1) ** 1.5,
    )


# ------------------------------------------------------------------------------------------------- passes
flow(0)
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o is not plane]
moving = {
    o
    for o in meshes
    if o.parent in ([wheel, pinion] if IC else [wheel, pinion, rock, *rods])
}
liquid = {pool, stream}
lamps = {o for o in meshes if o.data.materials[0].name == "led"}


def simple(name, kind):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    n.clear()
    a = n.new("ShaderNodeOutputMaterial")
    b = n.new(kind)
    m.node_tree.links.new(b.outputs[0], a.inputs[0])
    return m


hold = simple("hold", "ShaderNodeHoldout")
lamp = simple("lamp", "ShaderNodeEmission")
hot = simple("hot", "ShaderNodeEmission")
hot.node_tree.nodes["Emission"].inputs[1].default_value = 5.0


def border(l, t, rr, b):
    r.use_border = True
    r.border_min_x = 0.5 + l / T
    r.border_max_x = 0.5 + rr / T
    r.border_min_y = 0.5 - b / T
    r.border_max_y = 0.5 - t / T


ANG = {"north": 0, "west": 90, "south": 180, "east": 270}


def pose(f):
    q = 2 * pi * f / NF
    wheel.rotation_euler = (0, 0, q / 3)
    pinion.rotation_euler = (0, 0, -q)
    flow(f)
    if not IC:
        rock.rotation_euler = (0, -0.17 * math.sin(q), 0)
        for r_, s_ in zip(rods, (-1, 1)):
            r_.location.z = zb + s_ * arm * math.sin(0.17 * math.sin(q))


for o in meshes:
    o["m"] = o.data.materials[0].name
hidden = set(A.hide.split(","))
RX = lambda a: Matrix.Rotation(math.radians(a), 4, "X")
RY = lambda a: Matrix.Rotation(math.radians(a), 4, "Y")
RZ = lambda a: Matrix.Rotation(math.radians(a), 4, "Z")


def scatter(W):
    for o in list(bpy.data.objects):
        if o.get("g") in W and o.parent is root:
            c_, t_, R_ = W[o["g"]]
            o.matrix_basis = (
                Matrix.Translation(V(c_) + V(t_))
                @ R_
                @ Matrix.Translation(-V(c_))
                @ o.matrix_basis
            )


if A.wreck:
    hidden |= {"trim", "fluid", "pile"}
    scatter(
        {
            "wheel": ((0, 0.45, 0.6), (0.40, 0.16, -0.20), RZ(20) @ RX(-34) @ RY(22)),
            "dome": ((0, -1.4, 0.4), (-0.03, -0.04, -0.12), RZ(-10) @ RY(13) @ RX(-5)),
            "beam": ((0, -1.44, 1.1), (0.16, 0.34, -0.62), RZ(38) @ RY(-15)),
            "gate": ((0, 1.43, 0.5), (-0.26, -0.10, -0.36), RZ(-19) @ RX(20) @ RY(-17)),
            "motor": ((0, -0.7, 0.3), (-0.08, -0.06, -0.16), RZ(20) @ RX(18)),
            "feed": ((0, -0.6, 0.3), (0.10, 0.02, -0.10), RZ(13)),
            "mount": ((0, -1.55, 0.3), (0.06, -0.05, -0.16), RZ(-15) @ RX(15)),
            "chute": ((0, 1.7, 0.2), (0.08, -0.05, -0.24), RZ(9) @ RX(-9)),
            "basin": ((0, 0.45, 0.3), (0.02, 0, -0.06), RZ(5) @ RX(-3)),
            "deck": ((0, -0.3, 0), (0, 0, -0.02), RZ(-1.5)),
            "inlet": ((0, -2.0, 0), (-0.03, -0.03, -0.03), RZ(-4)),
        }
    )
if A.icon:
    hidden |= {"trim", "pile", "gate", "motor", "feed", "beam", "mount"}
for d_ in A.dirs.split(","):
    th = math.radians(A.angle if A.angle is not None else ANG[d_])
    root.rotation_euler = (0, 0, th)
    root.location = (0, 0, 0) if IC else Matrix.Rotation(th, 3, "Z") @ V((0, 0.5 * FF, 0))
    bpy.context.view_layer.update()
    for ps in A.passes.split(","):
        shadow = ps in ("shadow", "contact")
        plane.hide_render = not shadow
        r.use_border = False
        key.hide_render = rim.hide_render = shadow
        cast.hide_render = ps != "shadow"
        nt.links.new(
            {"shadow": black.outputs[0], "contact": amb.outputs[0]}.get(ps, acc),
            wo.inputs[0],
        )
        key.hide_render = rim.hide_render = shadow or ps in ("led", "lit")
        if ps in ("led", "lit"):
            nt.links.new(black.outputs[0], wo.inputs[0])
        for o in meshes:
            # fluid and wheel are sheets of their own; the wheel goes on top of the fluid
            gone = (
                o["g"] in hidden
                or (o in moving and ps in ("body", "led", "lit"))
                or (o in liquid and ps in ("body", "moving", "led", "shadow", "contact"))
            )
            under = o in moving and ps in ("fluid", "gloss")
            o.visible_camera = (
                not shadow and not under and not (ps == "lit" and o in liquid)
            )
            o.hide_render = gone
            m = bpy.data.materials[o["m"]]
            if ps in ("fluid", "gloss") and o not in liquid and not under:
                m = hold
            if ps == "gloss" and o in liquid:
                m = M["gloss"]
            if ps == "moving" and o not in moving:
                m = hold
            if ps == "led":
                m = lamp if o in lamps else hold
            if ps == "lit" and o in liquid:
                m = hot
            o.data.materials[0] = m
        if ps in ("moving", "fluid", "gloss"):  # only the part of the frame that changes
            Q = []
            for o in moving if ps == "moving" else liquid:
                for k in o.bound_box:
                    q = o.matrix_world @ V(k)
                    Q.append((q.x, -(q.y + q.z) / RT))
            b = (
                min(p[0] for p in Q) - 0.05,
                min(p[1] for p in Q) - 0.06,
                max(p[0] for p in Q) + 0.05,
                max(p[1] for p in Q) + 0.06,
            )
            border(*b)
            open(os.path.join(A.out, f"{d_}-{ps}.txt"), "w").write(
                " ".join(f"{v:.4f}" for v in b)
            )
        elif A.border and not shadow:
            border(*[float(v) for v in A.border.split(",")])
        fs = (
            [0]
            if ps not in ("moving", "fluid", "gloss")
            else (
                range(NF) if A.frames == "all" else [int(v) for v in A.frames.split(",")]
            )
        )
        for f in fs:
            pose(f)
            r.filepath = os.path.join(A.out, f"{d_}-{ps}-{f:02d}.png")
            bpy.ops.render.render(write_still=True)
