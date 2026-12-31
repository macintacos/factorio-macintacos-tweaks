"""Models and renders the level gauge, pass by pass.

It is a display of square lights in a rack, with a slider that rides along it and a
warning lamp at one end, which +Y points to. Facing east or west the rack lies on its
side.
"""

import math
import random
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

import bpy
from mathutils import Matrix, Vector

from mac_tweaks_art.geometry import BACK, UP, Model, Object, Point, curve
from mac_tweaks_art.layout import ROOT2, SPRITE_PIXELS, View
from mac_tweaks_art.materials import Graph, Materials, plain, shared_materials, worn
from mac_tweaks_art.studio import (
    Lighting,
    RenderPass,
    Studio,
    argument_parser,
    reset_blender,
    turn,
    view_of,
)


class Pass(RenderPass):
    """What can be rendered of the gauge."""

    MAIN = "main", Lighting.STUDIO  # all of it, for the wreck
    BODY = "body", Lighting.STUDIO  # what stands still
    SLIDER = "slider", Lighting.STUDIO
    TAG = "tag", Lighting.STUDIO
    ICONLIT = "iconlit", Lighting.STUDIO
    SHADOW = "shadow", Lighting.SHADOW
    CONTACT = "contact", Lighting.CONTACT
    ROWLIT = "rowlit", Lighting.DARK  # the glow of one row of lights
    BULBLIT = "bulblit", Lighting.DARK  # the glow of the warning lamp


GROUND: Final = -0.27
RAIL_TOP: Final = 0.06
FOOT_TOP: Final = RAIL_TOP + 0.045
HEAD_TOP: Final = RAIL_TOP + 0.03
# The tops of the lights lie two sprite pixels above the ground plane.
LIGHT_TOP: Final = 2 / SPRITE_PIXELS * ROOT2
RAIL_X: Final = 0.375
LAMP_Y: Final = 1.555


@dataclass(frozen=True, slots=True)
class Plan:
    """The proportions of the gauge.

    Attributes:
        rows: Rows of lights.
        columns: Lights in a row.
        marks: Steps on the scale.
        cut: What is missing from either half of the full length, in tiles.
    """

    rows: int = 20
    columns: int = 5
    marks: int = 10
    cut: float = 0.0

    @property
    def full(self) -> float:
        """The end of the scale by the lamp; the other end is as far from the middle."""
        return 1.25 - self.cut

    @property
    def south(self) -> float:
        """The end of the foot."""
        return -1.80 + self.cut

    @property
    def north(self) -> float:
        """The end of the head."""
        return 1.93 - self.cut

    @property
    def pitch(self) -> float:
        """From one light to the next.

        In the game that is eight pixels of the sprite, so all come out equally sharp.
        """
        return 2 * self.full / self.rows


FULL_SIZE: Final = Plan()
ICON: Final = Plan(rows=6, columns=3, marks=6, cut=0.635)  # short, with large lights


def materials() -> Materials:
    """What the gauge is made of."""
    return shared_materials() | {
        "shell": worn(
            "shell",
            "#7d7f66",
            "#565a48",
            rust=("#4a2611", "#a05f1f"),
            chip=0.44,
            rust_amount=0.55,
            streak=0.7,
            grime=0.6,
            dust=0.08,
            scratch=0.4,
            metallic=0.35,
            rough=0.44,
        ),
        "hose": worn(
            "hose",
            "#8a6a32",
            "#5f4520",
            bare=("#b08d4c", "#7a5c2c"),
            rust=("#33200f", "#5a3a18"),
            chip=0.2,
            rust_amount=0.3,
            rough=0.6,
            grime=0.7,
            dust=0.0,
            streak=0.2,
        ),
        "board": plain("board", "#030303", 0.60, specular=0.0),
        "pixel": plain("pixel", "#181b1e", 0.40, specular=0.25),
        "bulb": plain("bulb", "#4a514b", 0.08),
        "ivory": plain("ivory", "#d9d2bd", 0.35),
        "tag": plain("tag", "#e8e8e8", 0.45),
        "ceramic": plain("ceramic", "#cfcdc4", 0.25),
        "redtip": plain("redtip", "#c4201a", 0.3),
        "greentip": plain("greentip", "#1f9a3a", 0.3),
        "redwire": plain("redwire", "#a81d17", 0.4),
        "wire": plain("wire", "#2f8f45", 0.4),
    }


def _glow() -> Object:
    """Light that is brightest where it comes straight at the camera."""
    g = Graph("hot")
    facing = g.node("ShaderNodeLayerWeight")
    facing.inputs[0].default_value = 0.5
    straight = g.math("SUBTRACT", 1.0, facing.outputs[1], clamp=True)
    straight = g.math("POWER", straight, 1.6, clamp=True)
    light = g.node("ShaderNodeEmission")
    g.put(light.inputs[1], g.add(g.multiply(straight, 0.95), 0.16))
    return g.finish(light.outputs[0])


class Gauge:
    """The whole gauge.

    Attributes:
        root: The object that all others hang from.
        meshes: Everything that can be seen.
        rows: The lights, row by row from the foot.
        bulb: The warning lamp.
    """

    def __init__(self, view: View, *, icon: bool) -> None:
        """Builds the gauge."""
        self._view = view
        self._icon = icon
        self._plan = ICON if icon else FULL_SIZE
        pristine = {"panel", "pixel", "slider", "tag", "bulb"}
        self._model = Model(view, materials(), pristine=pristine)
        self.root = self._model.root
        self.meshes = self._model.meshes

        self._build_rack()
        self._build_scale()
        self.rows = self._build_display()
        self._build_foot()
        self.bulb = self._build_lamp()
        self._build_wiring()
        self._build_slider()
        self._build_tag()

    def _size(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        return x * self._view.across, y * self._view.along, z

    def _foot(self, x: float, y: float, z: float) -> Vector:
        """A place on the foot, which stays with the end of a shorter gauge."""
        return self._model.place(x, y + self._plan.cut, z)

    def _head(self, x: float, y: float, z: float) -> Vector:
        """A place on the head, which stays with the end of a shorter gauge."""
        return self._model.place(x, y - self._plan.cut, z)

    def _slab(
        self, x0: float, y0: float, x1: float, y1: float, c: float
    ) -> Callable[[float], list[Vector]]:
        """A rectangle with its corners cut off by c, for any height."""
        outline = (
            (x0 + c, y0),
            (x1 - c, y0),
            (x1, y0 + c),
            (x1, y1 - c),
            (x1 - c, y1),
            (x0 + c, y1),
            (x0, y1 - c),
            (x0, y0 + c),
        )
        return lambda z: [self._model.place(x, y, z) for x, y in outline]

    def _housing(self, y0: float, y1: float, top: float, lean: float) -> None:
        """A block whose sides lean in, like the game's combinators."""
        x = 0.44
        low = self._slab(-x, y0, x, y1, 0.05)
        high = self._slab(-x + lean, y0 + lean * 1.1, x - lean, y1 - lean * 0.6, 0.05)
        self._model.loft([low(GROUND + 0.09), high(top)], "shell", bevel=0.012)

    def _build_rack(self) -> None:
        """Sled, housings at both ends and the two rails between them."""
        model, plan, place = self._model, self._plan, self._model.place
        full, south, north = plan.full, plan.south, plan.north
        model.begin("frame")
        sled = self._slab(-0.465, south - 0.02, 0.465, north, 0.07)
        rim = self._slab(-0.44, south + 0.01, 0.44, north - 0.02, 0.07)
        model.loft(
            [sled(GROUND), sled(GROUND + 0.07), rim(GROUND + 0.10)], "dark", bevel=0.010
        )
        self._housing(south + 0.01, -full - 0.035, FOOT_TOP, 0.05)
        self._housing(full - 0.01, north - 0.02, HEAD_TOP, 0.04)
        length = 2 * full
        model.box(
            place(0, 0, GROUND + 0.13),
            self._size(0.80, length + 0.10, 0.10),
            "void",
            bevel=0.0,
        )
        for s in (-1, 1):
            model.box(
                place(s * RAIL_X, -0.02, (GROUND + 0.09 + RAIL_TOP) / 2),
                self._size(0.115, length + 0.06, RAIL_TOP - GROUND - 0.09),
                "steel",
                bevel=0.010,
            )
            for y in (-full + 0.02, -full / 3, full / 3, full - 0.02):
                at = place(s * (RAIL_X + 0.052), y, -0.06)
                model.bolt(at, (s, 0, 0), "dark", 0.022, 0.016)
            for y in (south + 0.20, -full / 2, 0.0, full / 2, north - 0.31):
                model.box(
                    place(s * 0.462, y, GROUND + 0.05),
                    self._size(0.05, 0.13, 0.09),
                    "dark",
                    bevel=0.010,
                )
                model.bolt(place(s * 0.475, y, GROUND + 0.095), UP, "steel", 0.018, 0.014)

    def _build_scale(self) -> None:
        """The scale on the left rail and a rack for the slider on the right one."""
        model, plan, full = self._model, self._plan, self._plan.full
        for i in range(plan.marks + 1):
            long = i % 5 == 0
            y = -full + 0.012 + (2 * full - 0.024) * i / plan.marks
            model.box(
                # high enough to stay clear of the dents in the rail
                model.place(-RAIL_X + (0.0 if long else 0.018), y, RAIL_TOP + 0.008),
                self._size(0.095 if long else 0.055, 0.018, 0.036),
                "ivory",
                bevel=0.0,
            )
        for i in range(40):
            y = -full + 0.03 + (2 * full - 0.06) * i / 39
            model.box(
                model.place(RAIL_X + 0.012, y, RAIL_TOP + 0.010),
                self._size(0.060, 0.030, 0.024),
                "gear",
                bevel=0.004,
            )

    def _build_display(self) -> list[list[Object]]:
        """A black board with square lights."""
        model, plan = self._model, self._plan
        model.begin("panel")
        model.box(
            model.place(0, 0, LIGHT_TOP - 0.050),
            self._size(0.633, 2 * plan.full + 0.05, 0.080),
            "board",
            bevel=0.004,
        )

        model.begin("pixel")
        half = plan.pitch * 0.375
        rows = []
        for i in range(plan.rows):
            y = -plan.full + plan.pitch * (i + 0.5)
            row = []
            for j in range(plan.columns):
                x = (j - (plan.columns - 1) / 2) * plan.pitch
                light = self._slab(x - half, y - half, x + half, y + half, half * 0.36)
                row.append(
                    model.loft([light(LIGHT_TOP - 0.03), light(LIGHT_TOP)], "pixel")
                )
            rows.append(row)
        return rows

    def _build_foot(self) -> None:
        """A plate for the label, and louvers at the end, or on one side when lying."""
        model, foot = self._model, self._foot
        model.begin("frame")
        model.box(
            foot(-0.02, -1.50, FOOT_TOP + 0.006),
            self._size(0.37, 0.30, 0.02),
            "dark",
            bevel=0.010,
        )
        model.box(
            foot(-0.02, -1.50, FOOT_TOP + 0.014),
            self._size(0.29, 0.225, 0.018),
            "black",
            bevel=0.004,
        )
        for x in (-0.17, 0.13):
            for y in (-1.625, -1.375):
                model.bolt(foot(x, y, FOOT_TOP + 0.016), UP, "steel", 0.016, 0.012)

        low, high = GROUND + 0.15, RAIL_TOP - 0.02
        if self._view.lying:
            for i in range(5):
                y = -1.68 + 0.085 * i
                start, end = foot(-0.425, y, low), foot(-0.402, y, high)
                model.beam(start, end, 0.035, 0.03, "black", bevel=0.004)
            return
        for i in range(6):
            x = -0.22 + 0.075 * i
            start, end = foot(x, -1.788, low), foot(x, -1.760, high)
            model.beam(start, end, 0.030, 0.03, "black", bevel=0.004)
        for y, z in ((-1.796, GROUND + 0.135), (-1.760, RAIL_TOP + 0.002)):
            size = (0.50 * self._view.across, 0.02, 0.022)
            model.box(foot(-0.033, y, z), size, "steel", bevel=0.004)

    def _build_lamp(self) -> Object:
        """The warning lamp in its cage."""
        model = self._model
        at = self._head(0, LAMP_Y, HEAD_TOP)
        model.lathe([(0, 0.245), (0.045, 0.245)], "dark", at, UP, 40, bevel=0.008)
        on_ring = self._head(0, LAMP_Y, HEAD_TOP + 0.045)
        model.bolts(on_ring, UP, 0.215, 8, "steel", 0.017, 0.014)
        socket = [(0.04, 0.185), (0.085, 0.185), (0.10, 0.165)]
        model.lathe(socket, "brass", at, UP, 36, bevel=0.006)

        model.begin("bulb")
        dome = [
            (0.13 + math.sin(t) * 0.135, math.cos(t) * 0.155)
            for t in [math.pi / 2 * i / 9 for i in range(1, 9)]
        ]
        profile = [(0.08, 0.155), (0.13, 0.155), *dome, (0.265, 0.012)]
        bulb = model.lathe(profile, "bulb", at, UP, 32)

        model.begin("frame")
        if self._icon:
            return bulb
        middle = self._head(0, LAMP_Y, HEAD_TOP + 0.09)
        for t in (math.pi / 4, -math.pi / 4):
            hoop = [
                Vector(
                    (
                        math.cos(q) * math.cos(t) * 0.180,
                        math.cos(q) * math.sin(t) * 0.180,
                        math.sin(q) * 0.195,
                    )
                )
                for q in [math.pi * i / 16 for i in range(17)]
            ]
            model.sweep([middle + p for p in hoop], 0.011, "steel", 8)
        return bulb

    def _build_wiring(self) -> None:
        """Wire terminals and a relief valve with a ribbed hose, at opposite ends.

        Upright, the terminals are at the foot; lying down, they are at the head.
        """
        model, foot, head = self._model, self._foot, self._head
        if self._view.upright:
            self._terminals(
                lambda s: foot(-s * 0.345, -1.715, RAIL_TOP + 0.02),
                [
                    (0, -0.03, 0.045),
                    (0.03, -0.10, 0.05),
                    (0.055, -0.13, -0.03),
                    (0.05, -0.10, -0.12),
                ],
                ((0.05, -0.085, -0.12), BACK),
                0.075,
            )
            valve_at = head(0.330, 1.785, HEAD_TOP)
            self._valve(valve_at)
            hose = [
                valve_at + Vector((-0.02, 0.03, 0.03)),
                valve_at + Vector((-0.10, 0.12, 0.10)),
                head(0.0, 1.90, HEAD_TOP + 0.12),
                head(-0.24, 1.875, HEAD_TOP + 0.10),
                head(-0.375, 1.78, HEAD_TOP + 0.05),
                head(-0.43, 1.66, HEAD_TOP - 0.05),
                head(-0.455, 1.60, GROUND + 0.12),
            ]
            model.hose(curve(hose, 14), 0.040, "hose", 19)
        else:
            self._terminals(
                lambda s: head(s * 0.345, 1.80, RAIL_TOP),
                [
                    (0, -0.03, 0.045),
                    (0.02, -0.13, 0.07),
                    (-0.01, -0.24, 0.03),
                    (-0.05, -0.30, -0.02),
                ],
                ((-0.05, -0.30, -0.045), UP),
                0.085,
            )
            self._valve(foot(0.315, -1.40, FOOT_TOP))
            hose = [
                foot(0.31, -1.52, FOOT_TOP - 0.02),
                foot(0.315, -1.56, FOOT_TOP + 0.09),
                foot(0.33, -1.66, FOOT_TOP + 0.10),
                foot(0.38, -1.75, FOOT_TOP - 0.02),
                foot(0.44, -1.76, GROUND + 0.12),
            ]
            model.hose(curve(hose, 40), 0.044, "hose", 13)

    def _valve(self, at: Vector) -> None:
        model = self._model
        model.lathe([(0, 0.055), (0.05, 0.055)], "brass", at, UP, 16, bevel=0.006)
        handle = [(0.05, 0.032), (0.12, 0.032), (0.13, 0.045), (0.155, 0.045)]
        model.lathe(handle, "brass", at, UP, 14, bevel=0.004)

    def _terminals(
        self,
        place: Callable[[int], Vector],
        cable: list[Point],
        entry: tuple[Point, Point],
        bar: float,
    ) -> None:
        """Red and green insulators on one bracket, with cables into the housing.

        Args:
            place: Where the red (-1) and the green (1) one stand.
            cable: The way of the green cable from its insulator; the red one mirrors it.
            entry: Where the cable goes in, and the direction that hole faces.
            bar: Height of the bracket.
        """
        model = self._model
        insulator = [
            (0.10, 0.036),
            (0.12, 0.054),
            (0.145, 0.054),
            (0.158, 0.036),
            (0.166, 0.036),
            (0.18, 0.054),
            (0.205, 0.054),
            (0.215, 0.036),
        ]
        for s, tip, wire in ((-1, "redtip", "redwire"), (1, "greentip", "wire")):
            c = place(s)
            mirror = -s if self._view.upright else s
            way = [c + Vector((mirror * x, y, z)) for x, y, z in (*cable, entry[0])]
            model.lathe([(-0.02, 0.045), (0.06, 0.045)], "dark", c, UP, 16, bevel=0.006)
            model.lathe(insulator, "ceramic", c, UP, 18)
            model.lathe([(0.215, 0.058), (0.25, 0.058), (0.262, 0.044)], tip, c, UP, 18)
            stud = [(0.262, 0.034), (0.288, 0.038), (0.312, 0.022)]
            model.lathe(stud, "ceramic", c, UP, 14)
            model.sweep(curve(way[:-1], 8), 0.020, wire, 10)
            gland = [(0, 0.046), (0.030, 0.046), (0.042, 0.030)]
            model.lathe(gland, "dark", way[-1], entry[1], 16, bevel=0.005)
            model.lathe([(0.050, 0.056), (0.115, 0.056)], "dark", c, UP, 18, bevel=0.008)

        a, b = place(-1), place(1)
        rise = Vector((0, 0, bar))
        model.beam(a + rise, b + rise, 0.050, 0.042, "steel")
        for t in (0.25, 0.75):
            on_bar = a.lerp(b, t) + Vector((0, 0, bar + 0.019))
            model.bolt(on_bar, UP, "dark", 0.020, 0.014)

    def _build_slider(self) -> None:
        """A carriage on the two rails with a needle across the display.

        It is drawn at the middle of the scale; the game moves it.
        """
        model, place = self._model, self._model.place
        model.begin("slider")
        for s in (-1, 1):
            model.box(
                place(s * RAIL_X, 0, RAIL_TOP + 0.045),
                self._size(0.145, 0.185, 0.060),
                "ocher",
            )
            model.box(
                place(s * (RAIL_X + 0.055), 0, RAIL_TOP - 0.01),
                self._size(0.035, 0.13, 0.10),
                "ocher",
                bevel=0.008,
            )
            model.bolt(place(s * RAIL_X, 0, RAIL_TOP + 0.075), UP, "steel", 0.030, 0.016)
            wide, narrow = s * (RAIL_X - 0.06), s * (RAIL_X - 0.105)
            pointer = [
                [place(wide, -0.045, z), place(wide, 0.045, z), place(narrow, 0, z)]
                for z in (RAIL_TOP + 0.045, RAIL_TOP + 0.075)
            ]
            model.loft(pointer, "ocher", bevel=0.004)
        needle = self._size(0.56, 0.030, 0.028)
        model.box(place(0, 0, RAIL_TOP + 0.062), needle, "ivory", bevel=0.006)

    def _build_tag(self) -> None:
        """The threshold tag, which the game tints and moves."""
        self._model.begin("tag")
        outline = (
            (-RAIL_X - 0.095, -0.040),
            (-RAIL_X + 0.012, -0.040),
            (-RAIL_X + 0.062, 0),
            (-RAIL_X + 0.012, 0.040),
            (-RAIL_X - 0.095, 0.040),
        )
        rings = [
            [self._model.place(x, y, z) for x, y in outline]
            for z in (RAIL_TOP + 0.012, RAIL_TOP + 0.036)
        ]
        self._model.loft(rings, "tag", bevel=0.006)

    def collapse(self) -> list[Object]:
        """Knocks the gauge over.

        Returns:
            What got lost.
        """
        place = self._model.place
        bpy.context.view_layer.update()
        luck = random.Random(4)
        lost = []
        for item in self.meshes:
            part = item["part"]
            if (
                part == "tag"
                or (part == "pixel" and luck.random() < 0.38)
                or item is self.bulb
            ):
                lost.append(item)
                continue

            center = _center(item)
            if part == "slider":
                fall = Matrix.Translation(place(0.10, -0.55, -0.10))
                fall = fall @ Matrix.Rotation(0.5, 4, "Z")
            elif part in ("panel", "pixel"):
                # the board has come loose, and the lights that are left sit askew
                fall = Matrix.Translation(place(0.05, -0.03, 0.02))
                fall = fall @ Matrix.Rotation(-0.055, 4, "Z")
                fall = fall @ Matrix.Rotation(0.10, 4, "Y")
                if part == "pixel":
                    dx, dy = luck.uniform(-0.01, 0.01), luck.uniform(-0.01, 0.01)
                    item.matrix_basis = (
                        Matrix.Translation(center + Vector((dx, dy, 0)))
                        @ Matrix.Rotation(luck.uniform(-0.3, 0.3), 4, "Z")
                        @ Matrix.Translation(-center)
                        @ item.matrix_basis
                    )
            elif center.y > self._plan.full * self._view.along:
                neck = place(0, 1.6, 0)
                fall = Matrix.Translation(neck + place(0.06, 0.02, -0.06))
                fall = fall @ Matrix.Rotation(-0.20, 4, "Z")
                fall = fall @ Matrix.Rotation(0.12, 4, "Y")
                fall = fall @ Matrix.Translation(-neck)
            else:
                continue
            item.matrix_basis = fall @ item.matrix_basis
        return lost


def _center(item: Object) -> Vector:
    corners = (item.matrix_world @ Vector(k) for k in item.bound_box)
    return sum(corners, Vector()) / 8


def main() -> None:
    """Renders the passes that the command line asks for."""
    args = argument_parser(__doc__, Pass).parse_args()
    reset_blender()
    gauge = Gauge(view_of(args), icon=args.icon)
    studio = Studio(args)
    lost = gauge.collapse() if args.wreck else []
    gauge.root.rotation_euler = (0, 0, turn(args))

    glow = _glow()
    glowing = {
        Pass.ROWLIT: gauge.rows[len(gauge.rows) // 2],
        Pass.BULBLIT: [gauge.bulb],
        Pass.ICONLIT: [gauge.bulb, *sum(gauge.rows[:4], [])],
    }
    own = [item.data.materials[0] for item in gauge.meshes]
    loose = {"slider", "tag"}  # they move, so they get sprites of their own
    if args.icon:
        loose = set()
    elif args.wreck:
        loose = {"tag"}

    for current in args.passes:
        studio.light(current.lighting)
        shadow = current.lighting in (Lighting.SHADOW, Lighting.CONTACT)
        for item, material in zip(gauge.meshes, own, strict=True):
            part = item["part"]
            alone = current in (Pass.SLIDER, Pass.TAG)
            item.hide_render = item in lost or (
                part != current.value if alone else part in loose
            )
            item.visible_camera = not shadow
            lit = item in glowing.get(current, [])
            item.data.materials[0] = glow if lit else material
        studio.render(args.out / f"{args.direction}-{current.value}.png")


if __name__ == "__main__":
    main()
