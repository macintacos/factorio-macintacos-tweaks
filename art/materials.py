"""Materials: worn metal and paint, plain surfaces and fluid, as Blender shader graphs."""

from dataclasses import dataclass
from typing import Any

import bpy

Socket = Any  # an output of a node
Value = Any  # a socket, or a constant to put in its place
Color = tuple[float, float, float, float]
Shades = tuple[str, str]


def linear(color: str) -> Color:
    """Converts `#rrggbb` to the linear color that shaders expect."""
    r, g, b = (int(color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return (_linear(r), _linear(g), _linear(b), 1)


def _linear(v: float) -> float:
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


class Graph:
    """A new material and short names for the nodes that make it up.

    Attributes:
        material: The material.
        coordinates: Where textures are looked up; the object's own space at first.
    """

    def __init__(self, name: str) -> None:
        """Creates a material without any nodes but its coordinates."""
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self._tree = self.material.node_tree
        self._tree.nodes.clear()
        self.coordinates: Socket = self.node("ShaderNodeTexCoord").outputs["Object"]

    def node(self, kind: str, **settings: object) -> Any:
        """Adds a node."""
        node = self._tree.nodes.new(kind)
        for name, value in settings.items():
            setattr(node, name, value)
        return node

    def link(self, output: Socket, target: Any) -> None:
        """Connects two sockets."""
        self._tree.links.new(output, target)

    def put(self, target: Any, value: Value) -> None:
        """Sets an input to a constant, or connects it to a socket."""
        if isinstance(value, (int, float, tuple)):
            target.default_value = value
        else:
            self.link(value, target)

    def finish(self, shader: Socket) -> Any:
        """Makes a shader the surface and returns the material."""
        self.link(shader, self.node("ShaderNodeOutputMaterial").inputs[0])
        return self.material

    def split(self, vector: Socket) -> Any:
        """The x, y and z of a vector."""
        node = self.node("ShaderNodeSeparateXYZ")
        self.link(vector, node.inputs[0])
        return node.outputs

    def join(self, x: Value, y: Value, z: Value) -> Socket:
        """A vector of x, y and z."""
        node = self.node("ShaderNodeCombineXYZ")
        for target, value in zip(node.inputs, (x, y, z), strict=True):
            self.put(target, value)
        return node.outputs[0]

    def noise(
        self,
        scale: float,
        detail: float,
        rough: float,
        offset: float = 0.0,
        stretch: tuple[float, float, float] = (1, 1, 1),
    ) -> Socket:
        """Noise between 0 and 1; another offset gives another pattern."""
        mapping = self.node("ShaderNodeMapping")
        mapping.inputs["Location"].default_value = (
            offset,
            offset * 0.7 + 3,
            offset * 1.3,
        )
        mapping.inputs["Scale"].default_value = stretch
        self.link(self.coordinates, mapping.inputs[0])
        return self.noise_at(mapping.outputs[0], scale, detail, rough)

    def noise_at(
        self, position: Socket, scale: float, detail: float, rough: float
    ) -> Socket:
        """Noise between 0 and 1 at a position of your own."""
        node = self.node("ShaderNodeTexNoise")
        self.link(position, node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = rough
        node.inputs["Distortion"].default_value = 0.0
        return node.outputs["Fac"]

    def step(self, value: Value, start: float, end: float) -> Socket:
        """Rises smoothly from 0 at `start` to 1 at `end`, which may be the lower one."""
        node = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.put(node.inputs[0], value)
        node.inputs[1].default_value = min(start, end)
        node.inputs[2].default_value = max(start, end)
        if start > end:
            node.inputs[3].default_value, node.inputs[4].default_value = 1, 0
        return node.outputs[0]

    def math(
        self, operation: str, a: Value, b: Value = 0.0, *, clamp: bool = False
    ) -> Socket:
        """Calculates with one or two values; clamped results stay within 0 and 1."""
        node = self.node("ShaderNodeMath", operation=operation, use_clamp=clamp)
        self.put(node.inputs[0], a)
        self.put(node.inputs[1], b)
        return node.outputs[0]

    def add(self, a: Value, b: Value) -> Socket:
        """The sum."""
        return self.math("ADD", a, b)

    def subtract(self, a: Value, b: Value) -> Socket:
        """The difference."""
        return self.math("SUBTRACT", a, b)

    def multiply(self, a: Value, b: Value) -> Socket:
        """The product."""
        return self.math("MULTIPLY", a, b)

    def divide(self, a: Value, b: Value) -> Socket:
        """The quotient."""
        return self.math("DIVIDE", a, b)

    def both(self, a: Value, b: Value) -> Socket:
        """Where two masks meet."""
        return self.math("MULTIPLY", a, b, clamp=True)

    def either(self, a: Value, b: Value) -> Socket:
        """Where at least one of two masks is."""
        return self.math("MAXIMUM", a, b, clamp=True)

    def grey(self, value: Value) -> Socket:
        """A grey of this brightness."""
        node = self.node("ShaderNodeCombineColor")
        for target in node.inputs:
            self.put(target, value)
        return node.outputs[0]

    def mix(self, mask: Value, a: Value, b: Value, mode: str = "MIX") -> Socket:
        """Color `a`, with `b` laid over it by the mask."""
        node = self.node("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        self.put(node.inputs[0], mask)
        self.put(node.inputs[6], a)
        self.put(node.inputs[7], b)
        return node.outputs[2]

    def blend(self, mask: Value, a: Value, b: Value) -> Socket:
        """Number `a` where the mask is 0, `b` where it is 1."""
        node = self.node("ShaderNodeMix", data_type="FLOAT")
        self.put(node.inputs[0], mask)
        self.put(node.inputs[2], a)
        self.put(node.inputs[3], b)
        return node.outputs[0]


@dataclass(frozen=True, slots=True)
class RustSource:
    """A round fitting whose rust spreads over the top it stands on and down the wall.

    Attributes:
        x: Distance from the middle; not zero stands for a pair, one on either side.
        y: Position along the model.
        inner: Radius where the rust starts.
        outer: Radius of the wall.
        top: Height where the wall starts.
        length: How far the rust runs down it.
    """

    x: float
    y: float
    inner: float
    outer: float
    top: float
    length: float


def _repeat_around(g: Graph, times: int) -> Socket:
    """Coordinates that repeat with every 1/times of a turn, so that a wheel loops."""
    x, y, z = g.split(g.coordinates)
    angle = g.multiply(g.math("ARCTAN2", y, x), float(times))
    square = g.add(g.math("POWER", x, 2.0), g.math("POWER", y, 2.0))
    return g.join(
        g.multiply(g.math("COSINE", angle), 0.27),
        g.multiply(g.math("SINE", angle), 0.27),
        g.add(g.math("SQRT", square), z),
    )


def _rust_around(g: Graph, source: RustSource) -> Socket:
    """A mask of the rust that comes from a fitting."""
    x, y, z = g.split(g.coordinates)
    dx = g.subtract(g.math("ABSOLUTE", x), source.x) if source.x else x
    dy = g.subtract(y, source.y)
    radius = g.math("SQRT", g.add(g.multiply(dx, dx), g.multiply(dy, dy)))
    other_side = g.multiply(g.math("SIGN", x), 5.0) if source.x else 0.0

    def streaks(scale: float, offset: float) -> Socket:
        """Noise that only changes with the angle, plus a little wobble."""
        position = g.join(
            g.add(g.multiply(g.divide(dx, radius), scale), other_side),
            g.multiply(g.divide(dy, radius), scale),
            g.add(g.multiply(z, 0.35), offset),
        )
        return g.noise_at(position, 1.0, 4, 0.65)

    outward = g.divide(g.subtract(radius, source.inner), source.outer - source.inner)
    ragged = g.multiply(g.subtract(streaks(6.5, 3.0), 0.40), 2.4)
    on_top = g.step(g.add(outward, ragged), 1.0, 0.05)

    downward = g.divide(g.subtract(source.top, z), source.length)
    ragged = g.multiply(g.subtract(streaks(10.0, 8.0), 0.41), 4.2)
    on_wall = g.both(
        g.step(g.add(downward, ragged), 1.0, 0.1),
        g.step(radius, source.outer, source.outer + 0.02),
    )
    return g.either(on_top, on_wall)


def _bumps(g: Graph, height: Socket, strength: float) -> Socket:
    """Normals with slightly rounded edges and the given relief."""
    rounded = g.node("ShaderNodeBevel", samples=4)
    rounded.inputs["Radius"].default_value = 0.010
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.030
    g.put(bump.inputs["Height"], height)
    g.link(rounded.outputs[0], bump.inputs["Normal"])
    return bump.outputs[0]


def _fade_under_water(g: Graph, height: Socket, shader: Socket) -> Socket:
    node = g.node("ShaderNodeMixShader")
    g.link(g.step(height, -0.58, -0.38), node.inputs[0])
    g.link(g.node("ShaderNodeBsdfTransparent").outputs[0], node.inputs[1])
    g.link(shader, node.inputs[2])
    return node.outputs[0]


def worn(
    name: str,
    light: str,
    dark: str,
    *,
    bare: Shades = ("#8d8578", "#5f584d"),
    rust: Shades = ("#3f2215", "#8a4a1f"),
    chip: float = 0.5,
    rust_amount: float = 0.6,
    streak: float = 0.7,
    grime: float = 0.55,
    dust: float = 0.35,
    rough: float = 0.62,
    metallic: float = 0.0,
    edge: float = 0.7,
    scratch: float = 0.35,
    under_water: bool = False,
    repeats: int = 0,
    rust_from: RustSource | None = None,
) -> Any:
    """Something that has stood outside for years.

    Uneven paint or oxide, chipped where it gets knocked, with rust around the chips and
    running down from every seam, soot low down and dust on top.

    Args:
        name: Name of the material.
        light: The paint where it is bleached.
        dark: The paint elsewhere.
        bare: Light and dark shade of the metal under the paint.
        rust: Dark and light shade of the rust.
        chip: How much paint has come off.
        rust_amount: How much rust there is on open surfaces.
        streak: How strongly rust runs down from seams.
        grime: How dirty it is, most of all low down.
        dust: How much dust lies on top.
        rough: Roughness of the paint.
        metallic: How much the paint shines like metal.
        edge: How much more the paint chips along edges.
        scratch: How visible scratches are.
        under_water: Whether it fades out below the surface of the water.
        repeats: How often it looks the same in a full turn; 0 for what doesn't turn.
        rust_from: A fitting that rust runs down from.
    """
    g = Graph(name)
    geometry = g.node("ShaderNodeNewGeometry").outputs
    if repeats:
        g.coordinates = _repeat_around(g, repeats)

    # where it gets knocked, where dirt collects, where dust settles
    bevel = g.node("ShaderNodeBevel", samples=6)
    bevel.inputs["Radius"].default_value = 0.016
    dot = g.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    g.link(bevel.outputs[0], dot.inputs[0])
    g.link(geometry["Normal"], dot.inputs[1])
    flatness = dot.outputs["Value"]
    occlusion = g.node("ShaderNodeAmbientOcclusion", samples=8)
    occlusion.inputs["Distance"].default_value = 0.20
    cavity = g.step(occlusion.outputs["AO"], 0.74, 0.22)
    seam = g.step(occlusion.outputs["AO"], 0.97, 0.50)
    top = g.step(g.split(geometry["Normal"])[2], 0.45, 0.92)
    height = g.split(geometry["Position"])[2]
    low = g.step(height, 0.30, -0.30)

    broad = g.noise(1.5, 3, 0.55, 2.0)
    mid = g.noise(4.6, 6, 0.68, 7.0)
    fine = g.noise(13, 5, 0.7, 4.0)
    grain = g.noise(30, 3, 0.7, 11.0)

    # paint: blotchy, scratched and bleached
    color = g.mix(g.step(broad, 0.32, 0.68), linear(light), linear(dark))
    tone = g.blend(g.step(mid, 0.30, 0.70), 0.58, 1.30)
    tone = g.multiply(tone, g.blend(grain, 0.80, 1.20))
    color = g.mix(1.0, color, g.grey(tone), "MULTIPLY")
    scratches = g.step(g.noise(9, 3, 0.6, 17.0, (0.35, 3.2, 1.6)), 0.56, 0.66)
    scratched = g.mix(0.5, linear(bare[0]), linear(light))
    color = g.mix(g.both(scratches, scratch), color, scratched)

    # chips down to the metal
    knocked = g.multiply(g.step(flatness, 0.992, 0.90), 0.26 * edge)
    damage = g.add(g.add(mid, g.multiply(g.subtract(fine, 0.5), 0.16)), knocked)
    limit = 0.80 - 0.27 * chip
    halo = g.step(damage, limit - 0.050, limit - 0.005)
    chips = g.step(damage, limit, limit + 0.02)

    # rust: blooms, halos around the chips, runs below the seams
    bloom = g.add(g.noise(3.0, 6, 0.70, 21.0), g.multiply(seam, 0.34))
    runs = g.both(
        g.step(g.noise(8.5, 4, 0.62, 9.0, (1.4, 1.4, 0.13)), 0.43, 0.60),
        g.step(seam, 0.02, 0.42),
    )
    rusty = g.either(
        g.both(g.step(bloom, 0.66, 0.80), rust_amount),
        g.either(g.both(halo, min(1.0, 0.35 + rust_amount)), g.both(runs, streak)),
    )
    if rust_from:
        patchy = g.blend(g.step(mid, 0.30, 0.62), 0.25, 0.92)
        rusty = g.either(rusty, g.both(_rust_around(g, rust_from), patchy))
    rust_tone = g.step(g.add(g.multiply(fine, 0.5), g.multiply(mid, 0.5)), 0.40, 0.60)
    metal_tone = g.step(fine, 0.3, 0.7)
    color = g.mix(rusty, color, g.mix(rust_tone, linear(rust[0]), linear(rust[1])))
    color = g.mix(chips, color, g.mix(metal_tone, linear(bare[1]), linear(bare[0])))

    # edges rubbed blank
    rubbed = g.both(
        g.step(flatness, 0.985, 0.86), g.blend(g.step(fine, 0.30, 0.60), 0.30, 0.85)
    )
    color = g.mix(rubbed, color, g.mix(0.45, linear(bare[0]), linear("#d8cdb4")))

    # grime in the creases and low down, dust on top
    film = g.either(
        g.both(g.step(g.noise(2.3, 5, 0.65, 41.0), 0.42, 0.72), grime * 0.75),
        g.both(low, g.blend(mid, grime * 0.35, grime)),
    )
    color = g.mix(film, color, g.mix(1.0, color, linear("#54402c"), "MULTIPLY"))
    color = g.mix(g.both(cavity, 0.92), color, linear("#120d09"))
    dusty = g.both(top, g.step(g.noise(3.6, 5, 0.7, 51.0), 0.40, 0.72))
    color = g.mix(g.both(dusty, dust), color, linear("#9a8c6e"))

    roughness = g.blend(mid, rough - 0.10, rough + 0.14)
    roughness = g.blend(g.either(chips, rubbed), roughness, 0.36)
    roughness = g.blend(rusty, roughness, 0.88)
    roughness = g.blend(film, roughness, 0.8)
    metal = g.blend(chips, float(metallic), 0.75)
    metal = g.blend(rusty, metal, 0.05)
    metal = g.blend(cavity, metal, 0.0)
    relief = g.add(g.multiply(mid, 1.1), g.multiply(fine, 0.55))
    relief = g.subtract(relief, g.multiply(chips, 0.25))

    surface = g.node("ShaderNodeBsdfPrincipled")
    g.put(surface.inputs["Base Color"], color)
    g.put(surface.inputs["Metallic"], metal)
    g.put(surface.inputs["Roughness"], roughness)
    g.link(_bumps(g, relief, 0.35), surface.inputs["Normal"])
    shader = surface.outputs[0]
    return g.finish(_fade_under_water(g, height, shader) if under_water else shader)


def plain(
    name: str,
    color: str,
    rough: float,
    *,
    metallic: float = 0.0,
    specular: float | None = None,
) -> Any:
    """A clean, even surface."""
    g = Graph(name)
    surface = g.node("ShaderNodeBsdfPrincipled")
    surface.inputs["Base Color"].default_value = linear(color)
    surface.inputs["Roughness"].default_value = rough
    surface.inputs["Metallic"].default_value = metallic
    if specular is not None:
        surface.inputs["Specular IOR Level"].default_value = specular
    return g.finish(surface.outputs[0])


def painted(name: str, layer: str, rough: float) -> Any:
    """A smooth surface that takes its color from a layer of the mesh."""
    g = Graph(name)
    surface = g.node("ShaderNodeBsdfPrincipled")
    colors = g.node("ShaderNodeVertexColor", layer_name=layer)
    g.link(colors.outputs[0], surface.inputs["Base Color"])
    surface.inputs["Roughness"].default_value = rough
    surface.inputs["Metallic"].default_value = 0.0
    return g.finish(surface.outputs[0])


def emission(name: str, strength: float = 1.0) -> Any:
    """Something that glows white."""
    g = Graph(name)
    node = g.node("ShaderNodeEmission")
    node.inputs[1].default_value = strength
    return g.finish(node.outputs[0])


def holdout(name: str) -> Any:
    """Cuts whatever wears it out of the picture."""
    g = Graph(name)
    return g.finish(g.node("ShaderNodeHoldout").outputs[0])


Materials = dict[str, Any]


def shared_materials() -> Materials:
    """The materials that both models are made of, by name."""
    return {
        "ocher": worn(
            "ocher",
            "#c08d25",
            "#956a1c",
            bare=("#8f8d86", "#55534d"),
            rust=("#3d2010", "#7d4418"),
            chip=0.66,
            rust_amount=0.6,
            streak=0.6,
            grime=0.7,
            dust=0.05,
            scratch=0.0,
            metallic=0.25,
            rough=0.44,
            edge=1.3,
        ),
        "brass": worn(
            "brass",
            "#7d6a45",
            "#574930",
            bare=("#b39d6d", "#75633f"),
            rust=("#33200f", "#6a451d"),
            chip=0.40,
            rust_amount=0.5,
            metallic=0.7,
            rough=0.40,
            grime=0.6,
            dust=0.05,
            streak=0.5,
        ),
        "gear": worn(
            "gear",
            "#6c655b",
            "#47423b",
            bare=("#c2bbae", "#8a8378"),
            rust=("#40241a", "#8a4c22"),
            chip=0.52,
            edge=1.35,
            rust_amount=0.65,
            metallic=0.70,
            rough=0.38,
            grime=0.6,
            dust=0.0,
            streak=0.3,
        ),
        "steel": worn(
            "steel",
            "#75766e",
            "#50524b",
            rust=("#4a2611", "#a05f1f"),
            chip=0.46,
            rust_amount=0.75,
            metallic=0.60,
            rough=0.42,
            grime=0.65,
            dust=0.12,
        ),
        "dark": worn(
            "dark",
            "#474741",
            "#2e2f2b",
            bare=("#8f887b", "#5b554a"),
            chip=0.42,
            rust_amount=0.65,
            metallic=0.55,
            rough=0.44,
            grime=0.5,
            dust=0.1,
        ),
        "black": worn(
            "black",
            "#33312d",
            "#24221f",
            chip=0.2,
            rust_amount=0.12,
            rough=0.6,
            grime=0.4,
            dust=0.15,
        ),
        "void": plain("void", "#050505", 0.9),
    }
