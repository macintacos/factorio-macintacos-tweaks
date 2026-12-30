"""The parts of the offshore outfall, a geared turbine basin that spills over the shore.

Two inlets rise into copper surge domes and feed an open basin. A toothed turbine wheel,
driven by an electric pinion, pushes the fluid under a sluice gate and down an open chute.
"""

import math
from dataclasses import dataclass
from typing import Final

from mathutils import Matrix, Vector

from mac_tweaks_art.geometry import (
    BACK,
    FORWARD,
    UP,
    Model,
    Object,
    Point,
    curve,
    elbowed,
    ring,
)
from mac_tweaks_art.layout import View

DECK: Final = 0.14  # height of the deck
TALL: Final = 1.18  # what heights in the basin are a fraction of, see `level`
RADIUS: Final = 0.85  # of the basin
CHUTE_HALF: Final = 0.50  # half the width of the chute where it leaves the basin
CHUTE_START: Final = math.asin(CHUTE_HALF / (RADIUS - 0.05))  # the gap in the basin
CHUTE_END: Final = 2 * math.pi - CHUTE_START
INLET_Y: Final = -1.5
BACK_Y: Final = -1.40  # the landward end of the deck
DOME_HEIGHT: Final = 0.40


def level(fraction: float) -> float:
    """A height in the basin, from 0 at the deck."""
    return DECK + TALL * fraction


WHEEL_Z: Final = level(0.40)


def around(angle: float, radius: float, z: float) -> Vector:
    """A place around the vertical, clockwise from +Y."""
    return Vector((math.sin(angle) * radius, math.cos(angle) * radius, z))


@dataclass(frozen=True, slots=True)
class Plan:
    """Where things stand on the deck, in tiles before stretching.

    Attributes:
        icon: Whether the machine is simplified for an icon.
        basin_y: The middle of the basin.
        front_y: The seaward end of the deck.
        gate_y: The sluice gate.
        lip_y: The end of the chute.
        lip_half: Half the width of the chute at its end.
        dome_x: The surge domes, either side of the middle.
        dome_y: The surge domes.
        dome_radius: The size of the surge domes.
    """

    icon: bool
    basin_y: float
    front_y: float
    gate_y: float
    lip_y: float
    lip_half: float
    dome_x: float
    dome_y: float
    dome_radius: float

    @classmethod
    def for_view(cls, view: View, *, icon: bool) -> "Plan":
        """Fits the machine to the way it is seen."""
        basin_y = 0.30 if view.lying else 0.32
        # fluid.py repeats the numbers of the lip, here and for the icon: it can't import
        # them, as it runs without Blender. Change both, or the jet misses the chute.
        lip_y, lip_half = 1.68 if view.lying else 1.47, 0.66
        dome_x, dome_y, dome_radius = 0.61, -1.06 if view.lying else -1.02, 0.335
        if icon:
            lip_y, lip_half = 1.42, 0.70
            dome_x, dome_y, dome_radius = 0.70, -0.62, 0.38
        return cls(
            icon=icon,
            basin_y=basin_y,
            front_y=1.10 if view.lying else 0.92,
            gate_y=basin_y + (RADIUS + 0.135) / view.along,
            lip_y=lip_y,
            lip_half=lip_half * (1.12 if view.lying else 1),
            dome_x=dome_x,
            dome_y=dome_y,
            dome_radius=dome_radius,
        )

    def basin(self, model: Model) -> Vector:
        """The middle of the basin, on the ground."""
        return model.place(0, self.basin_y, 0)

    def chute(self, model: Model, t: float) -> tuple[float, float, float]:
        """Position, half the width and height of the chute's floor, for t from 0 to 1."""
        start = self.basin(model).y + math.cos(CHUTE_START) * (RADIUS - 0.10)
        return (
            start * (1 - t) + self.lip_y * model.view.along * t,
            CHUTE_HALF + (self.lip_half - CHUTE_HALF) * t**1.5,
            level(0.10) - 0.10 * t**1.4,
        )


@dataclass(frozen=True, slots=True)
class Rocker:
    """The walking beam, the piston rods that hang from it and half its length."""

    beam: Object
    rods: list[Object]
    arm: float


def deck(model: Model, plan: Plan) -> None:
    """The deck: a chamfered plate-steel plinth."""
    model.begin("deck")

    def octo(half: float, back: float, front: float, c: float, z: float) -> list[Vector]:
        """An outline with its corners cut off by c."""
        x = half * model.view.across
        a = (BACK_Y + back) * model.view.along
        b = (plan.front_y + front) * model.view.along
        return [
            Vector((-x + c, a, z)),
            Vector((x - c, a, z)),
            Vector((x, a + c, z)),
            Vector((x, b - c, z)),
            Vector((x - c, b, z)),
            Vector((-x + c, b, z)),
            Vector((-x, b - c, z)),
            Vector((-x, a + c, z)),
        ]

    model.loft(
        [
            octo(0.985, -0.015, 0.03, 0.20, -0.29),
            octo(0.985, -0.015, 0.03, 0.20, -0.22),
            octo(0.965, 0.0, 0.01, 0.19, -0.20),
            octo(0.915, 0.04, -0.03, 0.17, DECK - 0.06),
            octo(0.915, 0.04, -0.03, 0.17, DECK - 0.05),
        ],
        "deck",
        bevel=0.012,
    )
    model.loft(
        [
            octo(0.945, 0.02, -0.008, 0.18, DECK - 0.055),
            octo(0.945, 0.02, -0.008, 0.18, DECK),
        ],
        "dark",
        bevel=0.014,
    )
    model.loft(
        [
            octo(0.90, 0.05, -0.04, 0.17, DECK - 0.01),
            octo(0.90, 0.05, -0.04, 0.17, DECK + 0.012),
        ],
        "deck",
        bevel=0.008,
    )
    edge = octo(0.945, 0.02, -0.008, 0.18, DECK - 0.028)
    low = octo(0.972, -0.005, 0.015, 0.19, -0.20)
    high = octo(0.92, 0.036, -0.026, 0.172, DECK - 0.065)
    for i in range(8):
        j = (i + 1) % 8
        _edge_bolts(model, edge[i], edge[j])
        _deck_side(model, (low[i], low[j], high[j], high[i]))


def _edge_bolts(model: Model, start: Vector, end: Vector) -> None:
    along = end - start
    out = Vector((along.y, -along.x, 0)).normalized()
    count = max(2, int(along.length / 0.19))
    for i in range(count):
        model.bolt(start + along * ((i + 0.5) / count), out, "steel", 0.020, 0.018)


def _deck_side(model: Model, corners: tuple[Vector, Vector, Vector, Vector]) -> None:
    """Ribs on a sloping side, and on all but the cut corners lamps, vents and hatches."""
    p, q, r, s = corners
    width = (q - p).length
    out = ((q - p).cross(s - p)).normalized()

    def face(u: float, v: float) -> Vector:
        return (p * (1 - u) + q * u) * (1 - v) + (s * (1 - u) + r * u) * v

    if width < 0.5:
        ribs = [0.0, 1.0]
    elif width < 2.2:
        ribs = [0.0, 0.27, 0.73, 1.0]
    else:
        ribs = [0.0, 0.18, 0.36, 0.64, 0.82, 1.0]
    for u in ribs:
        model.beam(
            face(u, 0.02) + out * 0.004,
            face(u, 0.98) + out * 0.004,
            0.045,
            0.03,
            "deck",
        )
    if width <= 0.5:
        return

    model.leds(face(0.5, 0.52) + out * 0.012, q - p, out)
    vents, half, hatches = (
        ((0.135, 0.865), 0.085, ())
        if width < 2.2
        else ((0.09, 0.91), 0.062, (0.27, 0.73))
    )
    for u in vents:
        for v in (0.28, 0.44, 0.60, 0.76):
            model.beam(
                face(u - half, v) + out * 0.002,
                face(u + half, v) + out * 0.002,
                0.022,
                0.035,
                "black",
                bevel=0.004,
            )
    for u in hatches:
        at = face(u, 0.52)
        model.lathe([(0, 0.105), (0.022, 0.105)], "dark", at, out, 28, bevel=0.008)
        model.lathe(
            [(0.015, 0.075), (0.04, 0.075), (0.05, 0.05)],
            "steel",
            at,
            out,
            24,
            bevel=0.008,
        )
        model.bolts(at + out * 0.022, out, 0.09, 8, "steel", 0.012, 0.012)


def repairs(model: Model, plan: Plan) -> None:
    """Years of repairs: odd plates and thin pipes, added when they were needed."""
    view, place = model.view, model.place
    patches = (
        [
            (-0.66, -0.78, (0.34, 0.28), "steel", 5),
            (0.62, 0.86, (0.30, 0.24), "olive", -4),
            (-0.80, 0.86, (0.22, 0.26), "steel", 3),
        ]
        if view.lying
        else [
            (-0.62, 0.98, (0.34, 0.26), "steel", 4),
            (0.70, -1.26, (0.30, 0.20), "olive", -3),
        ]
    )
    for x, y, size, material, turn in patches:
        at = place(x, min(y, plan.front_y - 0.16), DECK + 0.012)
        model.patch(at, size, material, turn)

    # pipes along the sides pass under the lamps
    for side in (-1, 1):
        x = side * 0.955
        o = x + side * 0.050
        pipe = [
            place(x, BACK_Y + 0.30, -0.16),
            place(o, BACK_Y + 0.36, -0.155),
            place(o, 0.22, -0.155),
            place(o, 0.28, 0.0),
            place(o, plan.front_y - 0.42, 0.0),
            place(x - side * 0.02, plan.front_y - 0.36, 0.0),
        ]
        model.sweep(elbowed(pipe, 0.05), 0.028, "copper" if side < 0 else "steel", 12)
        for y in (-0.85, -0.05, 0.42):
            model.box(
                place(o, y, -0.155 if y < 0.25 else 0.0),
                (0.085, 0.05, 0.085),
                "dark",
                bevel=0.01,
            )


def pilings(model: Model, plan: Plan) -> None:
    """Pilings carry the part that hangs over the water."""
    place = model.place
    model.begin("pile")
    for x in (-0.80, 0.80):
        c = place(x, plan.front_y - 0.14, 0)
        model.lathe([(-0.95, 0.085), (-0.27, 0.085)], "pile", c, UP, 20)
        model.lathe([(-0.36, 0.125), (-0.28, 0.125)], "dark", c, UP, 20, bevel=0.012)
    model.beam(
        place(-0.80, plan.front_y - 0.14, -0.40),
        place(0.80, plan.front_y - 0.14, -0.40),
        0.05,
        0.07,
        "pile",
    )


def inlets(model: Model) -> None:
    """Inlets, sized to the game's pipe."""
    view, place = model.view, model.place
    model.begin("inlet")
    for x in (-0.5, 0.5):
        mouth = place(x, INLET_Y, 0)
        model.lathe(
            [(0, 0.33), (0.06, 0.33), (0.06, 0.25), (0, 0.25)],
            "pipe",
            mouth,
            FORWARD,
            closed=True,
            bevel=0.012,
        )
        model.lathe([(0.01, 0.255), (0.03, 0.255)], "void", mouth, FORWARD)
        model.lathe([(0.04, 0.262), (0.42 * view.along, 0.262)], "pipe", mouth, FORWARD)
        model.bolts(mouth + Vector((0, 0.06, 0)), FORWARD, 0.297, 12, "dark", 0.018, 0.02)
        deck_edge = place(x, BACK_Y + 0.02, 0)
        model.lathe(
            [(-0.02, 0.325), (0.05, 0.325)], "steel", deck_edge, FORWARD, bevel=0.014
        )
        model.bolts(
            deck_edge + Vector((0, -0.02, 0)), BACK, 0.295, 12, "dark", 0.018, 0.018
        )


def domes(model: Model, plan: Plan) -> float:
    """Surge domes that the inlets rise into.

    Returns:
        The height of their tops.
    """
    model.begin("dome")
    return min(_dome(model, plan, side) for side in (-1, 1))


def _dome(model: Model, plan: Plan, side: int) -> float:
    """A pressure tank: rolled sheet with a weld seam, a bolted flange and a pressed lid.

    Returns:
        The height of its top.
    """
    c = model.place(side * plan.dome_x, plan.dome_y, DECK + 0.01)
    r, h = plan.dome_radius, DOME_HEIGHT
    skin = "tank" if side < 0 else "newer"
    model.lathe([(0, r + 0.07), (0.05, r + 0.07)], "dark", c, UP, 48, bevel=0.012)
    model.bolts(c + Vector((0, 0, 0.05)), UP, r + 0.042, 12, "steel", 0.019, 0.020)
    lid = [
        (h + 0.03 + math.sin(t) * r * 0.62, math.cos(t) * (r - 0.01))
        for t in [math.pi / 2 * i / 12 for i in range(1, 12)]
    ]
    model.lathe(
        [(0.04, r - 0.005), (h, r - 0.005), (h + 0.03, r - 0.01)]
        + lid
        + [(h + 0.03 + r * 0.62, 0.03)],
        skin,
        c,
        UP,
        56,
    )
    model.lathe(
        [(h - 0.045, r + 0.038), (h - 0.004, r + 0.038)], skin, c, UP, 48, bevel=0.008
    )
    model.lathe(
        [(h + 0.004, r + 0.038), (h + 0.040, r + 0.038)],
        "steel",
        c,
        UP,
        48,
        bevel=0.008,
    )
    model.bolts(c + Vector((0, 0, h + 0.040)), UP, r + 0.012, 18, "dark", 0.015, 0.016)
    model.weld(ring(c, r - 0.002, 0.13))
    seam_angle = -0.9 * side
    model.weld([c + around(seam_angle, r - 0.002, 0.05 + 0.30 * i / 8) for i in range(9)])
    _riveted_patches(model, c, r, side)
    z = h + 0.03 + r * 0.62
    model.lathe(
        [(z - 0.07, 0.155), (z - 0.005, 0.155), (z + 0.01, 0.135)],
        "steel",
        c,
        UP,
        28,
        bevel=0.010,
    )
    model.bolts(c + Vector((0, 0, z - 0.002)), UP, 0.125, 8, "dark", 0.016, 0.018)
    model.lathe(
        [(z, 0.078), (z + 0.09, 0.078), (z + 0.105, 0.06)],
        "iron",
        c,
        UP,
        18,
        bevel=0.010,
    )
    # lifting lugs
    for q in (1.1, 1.1 + math.pi):
        lug = c + Vector(
            (math.sin(q) * r * 0.70, math.cos(q) * r * 0.70, h + 0.03 + r * 0.42)
        )
        model.box(lug, (0.03, 0.075, 0.085), "steel", Matrix.Rotation(-q, 3, "Z"), 0.008)
    return (c + Vector((0, 0, z + 0.10))).z


def _riveted_patches(model: Model, center: Vector, r: float, side: int) -> None:
    """The same patch on every side that one gets to see."""
    start, end, low, high, material = (
        (2.55, 3.25, 0.17, 0.31, "steel")
        if side < 0
        else (3.35, 3.95, 0.15, 0.33, "olive")
    )
    outer = r + 0.016
    turns = (
        (0.0, math.pi / 2, math.pi, -math.pi / 2) if model.view.lying else (0.0, math.pi)
    )
    for turn in turns:
        profile = [(low, r - 0.01), (low, outer), (high, outer), (high, r - 0.01)]
        model.arc(profile, material, center, start + turn, end + turn, 10, 0.004)
        for q in (start + turn + 0.08, end + turn - 0.08):
            out = (math.sin(q), math.cos(q), 0)
            for z in (low + 0.03, high - 0.03):
                model.bolt(center + around(q, outer, z), out, "dark", 0.013, 0.012)


def relief_pipes(model: Model, plan: Plan) -> None:
    """A relief pipe on one dome, a bypass on the other."""
    view, place = model.view, model.place
    toward_viewer = 1 if view.direction == "south" else -1  # to the side one sees
    relief_foot = place(plan.dome_x, plan.dome_y, DECK + 0.01) + Vector(
        (0.13, 0.12 * toward_viewer, DOME_HEIGHT + 0.20)
    )
    model.sweep(
        elbowed(
            [
                relief_foot,
                relief_foot + Vector((0, 0, 0.20)),
                relief_foot + Vector((0.17, 0.05 * toward_viewer, 0.20)),
                relief_foot + Vector((0.17, 0.05 * toward_viewer, -0.34)),
            ],
            0.05,
        ),
        0.034,
        "pipe",
        12,
    )
    model.lathe(
        [(-0.02, 0.055), (0.025, 0.055)],
        "dark",
        relief_foot + Vector((0, 0, 0.05)),
        UP,
        16,
        bevel=0.006,
    )
    bypass_foot = place(-plan.dome_x, plan.dome_y, DECK + 0.01) + Vector(
        (-0.14, 0.10 * toward_viewer, DOME_HEIGHT + 0.18)
    )
    model.sweep(
        elbowed(
            [
                bypass_foot,
                bypass_foot + Vector((0, 0, 0.13)),
                bypass_foot + Vector((-0.18, 0, 0.13)),
                bypass_foot + Vector((-0.18, 0, -0.45)),
            ],
            0.045,
        ),
        0.032,
        "pipe",
        12,
    )
    for z in (-0.12, -0.36):
        model.lathe(
            [(-0.02, 0.05), (0.02, 0.05)],
            "steel",
            bypass_foot + Vector((-0.18, 0, z)),
            UP,
            14,
            bevel=0.006,
        )


def walking_beam(model: Model, plan: Plan, dome_top: float) -> Rocker:
    """A walking beam that rocks over the domes and works a piston in each."""
    model.begin("beam")
    axle = model.place(0, plan.dome_y, dome_top + 0.20)
    arm = plan.dome_x * model.view.across

    beam = model.pivot(axle)
    _beam_plates(model, beam, arm)

    rods = [model.pivot(Vector((side * arm, axle.y, axle.z))) for side in (-1, 1)]
    for rod in rods:
        _piston_rod(model, rod)

    _beam_stand(model, axle)
    return Rocker(beam, rods, arm)


def _beam_plates(model: Model, beam: Object, arm: float) -> None:
    """Two plates that taper to both ends, with pins and spacers between them."""
    outline = [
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
    for y in (-0.048, 0.048):
        rings = [[(x, y + d, z) for x, z in outline] for d in (-0.030, 0.030)]
        model.loft(rings, "ocher", bevel=0.008, parent=beam)

    for t in (-1, -0.5, 0, 0.5, 1):
        radius = 0.030 if t else 0.055
        pin = [(-0.085, radius), (0.085, radius)]
        model.lathe(pin, "gear", (t * arm, 0, 0), FORWARD, 20, beam, bevel=0.008)

    for t in (-0.75, -0.5, -0.25, 0.25, 0.5, 0.75):
        size = (0.035, 0.10, 0.045)
        model.box((t * arm, 0, 0.0), size, "gear", bevel=0.006, parent=beam)


def _piston_rod(model: Model, rod: Object) -> None:
    model.lathe([(-0.40, 0.032), (0.0, 0.032)], "steel", (0, 0, 0), UP, 14, rod)
    collar = [(-0.12, 0.055), (-0.06, 0.055)]
    model.lathe(collar, "gear", (0, 0, 0), UP, 18, rod, bevel=0.008)


def _beam_stand(model: Model, axle: Vector) -> None:
    """Two legs that carry the axle, each with a bearing."""
    for side in (-0.115, 0.115):
        y = axle.y + side
        foot_y = model.place(0, -1.285, 0).y if model.view.lying else y
        model.beam((0, foot_y, DECK + 0.40), (0, y, axle.z + 0.03), 0.075, 0.045, "pipe")
        bearing = [(-0.03, 0.062), (0.03, 0.062)]
        model.lathe(bearing, "steel", (0, y, axle.z), FORWARD, 20, bevel=0.008)


def feed_pipes(model: Model, plan: Plan) -> None:
    """Feed pipes sweep from the domes into the side of the basin."""
    view, place = model.view, model.place
    model.begin("feed")
    middle = plan.basin(model)
    for side in (-1, 1):
        dome_outlet = place(side * plan.dome_x, plan.dome_y, DECK + 0.21)
        entry_angle = math.radians(126 if not view.lying else 128)
        basin_inlet = middle + Vector(
            (
                side * math.sin(entry_angle) * (RADIUS - 0.02),
                math.cos(entry_angle) * (RADIUS - 0.02),
                DECK + 0.21,
            )
        )
        away_from_basin = Vector((side * math.sin(entry_angle), math.cos(entry_angle), 0))
        pipe_path = (
            curve(
                [
                    dome_outlet + Vector((0, plan.dome_radius - 0.05, 0)),
                    dome_outlet + Vector((side * 0.03, plan.dome_radius + 0.12, 0)),
                    basin_inlet + away_from_basin * 0.17 + Vector((0, -0.08, 0)),
                    basin_inlet + away_from_basin * 0.02,
                ],
                10,
            )
            if not view.lying
            else curve(
                [
                    dome_outlet + Vector((-side * 0.04, plan.dome_radius - 0.05, 0)),
                    dome_outlet + Vector((-side * 0.05, plan.dome_radius + 0.10, 0)),
                    basin_inlet + away_from_basin * 0.16 + Vector((0, -0.06, 0)),
                    basin_inlet + away_from_basin * 0.02,
                ],
                10,
            )
        )
        if side < 0:
            model.sweep(pipe_path, 0.115, "pipe", 24)
        else:
            model.hose(pipe_path, 0.112, "copper", 9)
        for i in (
            (4, len(pipe_path) - 4)
            if side > 0
            else (5, len(pipe_path) // 2 + 1, len(pipe_path) - 4)
        ):
            d = pipe_path[min(i + 1, len(pipe_path) - 1)] - pipe_path[i - 1]
            model.lathe(
                [(-0.034, 0.152), (-0.004, 0.152)],
                "dark",
                pipe_path[i],
                d,
                26,
                bevel=0.007,
            )
            model.lathe(
                [(0.004, 0.152), (0.034, 0.152)],
                "steel",
                pipe_path[i],
                d,
                26,
                bevel=0.007,
            )


def basin(model: Model, plan: Plan) -> None:
    """The basin that the wheel turns in."""
    model.begin("basin")
    middle = plan.basin(model)
    foot = [(DECK, RADIUS + 0.10), (level(0.05), RADIUS + 0.10)]
    model.lathe(foot, "dark", middle, UP, 80, bevel=0.014)
    on_foot = middle + Vector((0, 0, level(0.05)))
    model.bolts(on_foot, UP, RADIUS + 0.065, 30, "steel", 0.018, 0.018)

    wall = [
        (level(0.04), RADIUS - 0.10),
        (level(0.04), RADIUS - 0.01),
        (level(0.10), RADIUS + 0.035),
        (level(0.17), RADIUS + 0.05),
        (level(0.25), RADIUS + 0.035),
        (level(0.31), RADIUS - 0.01),
        (level(0.31), RADIUS - 0.10),
    ]
    model.arc(wall, "olive", middle, CHUTE_START, CHUTE_END)

    rim = [
        (level(0.295), RADIUS - 0.115),
        (level(0.295), RADIUS + 0.035),
        (level(0.345), RADIUS + 0.035),
        (level(0.345), RADIUS - 0.115),
    ]
    model.arc(rim, "ocher", middle, CHUTE_START, CHUTE_END, bevel=0.012)
    start, end = CHUTE_START + 0.05, CHUTE_END - 0.05
    model.weld(ring(middle, RADIUS + 0.020, level(0.285), start, end, 70), 0.012)

    _basin_seams(model, middle)
    _basin_patches(model, middle)

    floor = [(level(0.01), RADIUS - 0.09), (level(0.03), RADIUS - 0.09)]
    model.lathe(floor, "basin", middle, UP, 60)


def _basin_seams(model: Model, middle: Vector) -> None:
    """Weld seams up the wall, with a gusset in place of every other one."""
    seam = ((0.012, 0.07), (0.042, 0.11), (0.056, 0.17), (0.042, 0.24), (0.010, 0.29))
    angles = (0.86, 1.32, 1.95, 2.62, 3.36, 4.02, 4.60, 5.10, 5.52)
    for i, angle in enumerate(angles):
        if i % 2:
            model.weld([middle + around(angle, RADIUS + d, level(z)) for d, z in seam])
            continue
        model.box(
            middle + around(angle, RADIUS + 0.055, level(0.15)),
            (0.045, 0.10, TALL * 0.23),
            "steel",
            Matrix.Rotation(-angle, 3, "Z"),
            0.008,
        )


def _basin_patches(model: Model, middle: Vector) -> None:
    """Odd plates that follow the bulge of the wall."""
    profile = [
        (level(0.09), RADIUS + 0.02),
        (level(0.11), RADIUS + 0.062),
        (level(0.17), RADIUS + 0.074),
        (level(0.23), RADIUS + 0.062),
        (level(0.25), RADIUS + 0.02),
    ]
    for start, end, material in (
        (2.08, 2.50, "steel"),
        (3.55, 3.88, "ocher"),
        (1.45, 1.80, "tank"),
        (4.70, 5.00, "steel"),
    ):
        model.arc(profile, material, middle, start, end, 12, 0.004)


def chute(model: Model, plan: Plan) -> None:
    """The chute: floor, flared walls with rolled brass lips."""
    model.begin("chute")
    steps = 10
    floor = [plan.chute(model, i / steps) for i in range(steps + 1)]
    for side in (-1, 1):
        _chute_wall(model, floor, side)

    rings = [
        [(-half, y, z - 0.05), (half, y, z - 0.05), (half, y, z), (-half, y, z)]
        for y, half, z in floor
    ]
    model.loft(rings, "basin", bevel=0.006)

    _chute_sill(model, floor[-1])
    y, half, z = floor[-1]
    for side in (-1, 1):
        on_deck = model.place(0, plan.front_y - 0.05, -0.12)
        model.beam(
            on_deck + Vector((side * half * 0.7, 0, 0)),
            Vector((side * half * 0.8, y - 0.10, z - 0.08)),
            0.07,
            0.07,
            "dark",
        )


def _chute_wall(model: Model, floor: list[tuple[float, float, float]], side: int) -> None:
    """A wall with its lip and two stays, along a floor as `Plan.chute` gives it."""
    drops = [0.13 * (i / (len(floor) - 1)) ** 1.6 for i in range(len(floor))]
    rings = []
    for (y, half, bottom), drop in zip(floor, drops, strict=True):
        top = level(0.345) - drop
        outline = (
            (-0.01, bottom - 0.06),
            (0.05, bottom - 0.06),
            (0.065, top),
            (0.005, top),
        )
        rings.append([Vector((side * (half + out), y, z)) for out, z in outline])
    model.loft(rings, "olive", bevel=0.008)

    lip = [
        Vector((side * (half + 0.035), y, level(0.355) - drop))
        for (y, half, _), drop in zip(floor, drops, strict=True)
    ]
    model.sweep(lip, 0.034, "steel", 10)
    cap = [(-0.02, 0.045), (0.03, 0.045)]
    model.lathe(cap, "dark", lip[-1], FORWARD, 16, bevel=0.01)

    for i in (4, 7):
        y, half, bottom = floor[i]
        model.beam(
            (side * (half + 0.07), y, bottom - 0.07),
            (side * (half + 0.085), y, level(0.31) - drops[i]),
            0.05,
            0.045,
            "steel",
            bevel=0.01,
        )


def _chute_sill(model: Model, end: tuple[float, float, float]) -> None:
    """A bolted bar across the end of the floor."""
    y, half, z = end
    model.beam(
        (-half - 0.05, y, z + 0.045),
        (half + 0.05, y, z + 0.045),
        0.06,
        0.21,
        "ocher",
        bevel=0.014,
    )
    for i in range(7):
        x = -half + 2 * half * (i + 0.5) / 7
        model.bolt((x, y + 0.03, z - 0.035), FORWARD, "dark", 0.017, 0.014)


def sluice_gate(model: Model, plan: Plan) -> None:
    """A sluice gate between basin and chute."""
    model.begin("gate")
    y = plan.gate_y * model.view.along
    post_x = CHUTE_HALF + 0.13
    top = level(0.60)
    for side in (-1, 1):
        _gate_post(model, side * post_x, y, top)
    _gate_crossbar(model, post_x, y, top)
    _gate_leaf(model, y)

    for side in (-1, 1):
        model.leds((0, y + side * 0.085, top), (1, 0, 0), (0, side, 0))
    for side in (-1, 1):
        at = (side * post_x * 0.86, y, top + 0.06)
        model.lathe([(0, 0.045), (0.035, 0.045)], "brass", at, UP, 20, bevel=0.008)

    nut = [(0.05, 0.060), (0.11, 0.060)]
    model.lathe(nut, "brass", (0, y, top), UP, 20, bevel=0.010)
    model.lathe([(0.10, 0.026), (0.21, 0.026)], "steel", (0, y, top), UP, 12)
    _hand_wheel(model, y, top + 0.165)


def _gate_post(model: Model, x: float, y: float, top: float) -> None:
    size = (0.11, 0.12, top - DECK)
    model.box((x, y, (DECK + top) / 2 - 0.02), size, "steel", bevel=0.016)
    model.box((x, y, level(0.03)), (0.19, 0.20, 0.06), "dark", bevel=0.014)
    model.bolt((x, y + 0.06, level(0.40)), FORWARD, "steel", 0.022, 0.02)
    model.bolt((x, y - 0.06, level(0.40)), BACK, "steel", 0.022, 0.02)


def _gate_crossbar(model: Model, post_x: float, y: float, top: float) -> None:
    """A bar with a flange on both sides and holes in its top, capped at the posts."""
    size = (2 * post_x + 0.15, 0.10, 0.105)
    model.box((0, y, top - 0.012), size, "ocher", bevel=0.010)
    for side in (-1, 1):
        flange = (2 * post_x + 0.17, 0.034, 0.135)
        model.box((0, y + side * 0.068, top), flange, "ocher", bevel=0.010)

    for x in (-0.44, -0.27, 0.27, 0.44):
        model.lathe([(0.030, 0.036), (0.0425, 0.036)], "void", (x, y, top), UP, 16)
    for side in (-1, 1):
        at = (side * (post_x + 0.03), y, top + 0.05)
        model.box(at, (0.15, 0.12, 0.04), "steel", bevel=0.008)


def _gate_leaf(model: Model, y: float) -> None:
    """The plate that closes the chute, with ribs."""
    size = (2 * CHUTE_HALF + 0.10, 0.05, 0.13)
    model.box((0, y, level(0.49)), size, "steel", bevel=0.012)
    for i in range(4):
        at = ((i - 1.5) * 0.21, y, level(0.49))
        model.box(at, (0.035, 0.075, 0.115), "dark", bevel=0.008)


def _hand_wheel(model: Model, y: float, z: float) -> None:
    """The wheel that raises the gate: a rim, three bars across it and a hub."""
    angles = [2 * math.pi * i / 40 for i in range(41)]
    rim = [Vector((math.cos(a) * 0.145, y + math.sin(a) * 0.145, z)) for a in angles]
    model.sweep(rim, 0.030, "red", 12, caps=False)

    for i in range(3):
        angle = math.pi * i / 3 + 0.4
        across, along = math.cos(angle) * 0.14, math.sin(angle) * 0.14
        start, end = (-across, y - along, z), (across, y + along, z)
        model.beam(start, end, 0.034, 0.03, "red", bevel=0.006)
    hub = [(-0.02, 0.050), (0.035, 0.050)]
    model.lathe(hub, "brass", (0, y, z), UP, 20, bevel=0.008)


def _cog(
    model: Model,
    radius: float,
    inner: float,
    teeth: int,
    tooth: float,
    heights: tuple[float, float],
    material: str,
    parent: Object,
    phase: float = 0.0,
) -> None:
    """A flat ring with teeth on the outside."""
    outer = []
    for i in range(teeth):
        for k, r in (
            (-0.30, radius),
            (-0.17, radius + tooth),
            (0.17, radius + tooth),
            (0.30, radius),
        ):
            a = 2 * math.pi * (i + phase + k) / teeth
            outer.append((math.cos(a) * r, math.sin(a) * r))
    turns = [math.atan2(y, x) for x, y in outer]
    hole = [(math.cos(a) * inner, math.sin(a) * inner) for a in turns]

    low, high = heights
    levels = ((outer, low), (outer, high), (hole, high), (hole, low))
    rings = [[(x, y, z) for x, y in outline] for outline, z in levels]
    model.loft(rings, material, closed=True, bevel=0.008, parent=parent, sharp=30)


def wheel(model: Model, plan: Plan) -> Object:
    """The turbine wheel: a toothed ring, swept blades and a hub.

    Returns:
        What to turn to spin it.
    """
    model.begin("wheel")
    axle = model.pivot(plan.basin(model) + Vector((0, 0, WHEEL_Z)))
    outer = RADIUS - 0.015
    if plan.icon:
        blades, thickness = 5, 2.1
        _cog(model, outer, RADIUS - 0.20, 14, 0.13, (-0.06, 0.06), "iron", axle)
    else:
        blades, thickness = 6, 1.35
        _cog(model, outer, RADIUS - 0.155, 24, 0.085, (-0.042, 0.042), "iron", axle)

    for i in range(24):
        angle = 2 * math.pi * (i + 0.5) / 24
        radius = RADIUS - 0.085
        at = (math.cos(angle) * radius, math.sin(angle) * radius, 0.042)
        model.bolt(at, UP, "iron", 0.019, 0.016, parent=axle)

    for i in range(blades):
        blade = _blade(model, 2 * math.pi * i / blades, thickness)
        blade.parent = axle  # only now, so that the blades get their dents

    hub = [(-0.16, 0.21), (0.03, 0.21), (0.075, 0.175), (0.10, 0.13)]
    model.lathe(hub, "iron", (0, 0, 0), UP, 40, axle, bevel=0.014)
    nut = [(0.09, 0.075), (0.17, 0.068), (0.19, 0.04)]
    model.lathe(nut, "iron", (0, 0, 0), UP, 6, axle, bevel=0.008)
    model.bolts((0, 0, 0.066), UP, 0.165, 6, "iron", 0.015, 0.016, parent=axle)
    return axle


def _blade(model: Model, start: float, thickness: float) -> Object:
    """A blade that sweeps from the hub, at the angle where it starts, to the ring."""
    low, high = Vector((0, 0, -0.15)), Vector((0, 0, 0.020))
    rings = []
    for i in range(9):
        t = i / 8
        radius = 0.12 + (RADIUS - 0.24) * t
        angle = start + 0.62 * t**1.3
        middle = Vector((math.cos(angle) * radius, math.sin(angle) * radius, 0))
        side = Vector((-math.sin(angle - 0.3), math.cos(angle - 0.3), 0))
        rings.append(
            [
                middle + side * 0.020 * thickness + low,
                middle - side * 0.020 * thickness + low,
                middle - side * 0.026 * thickness + high,
                middle + side * 0.026 * thickness + high,
            ]
        )
    return model.loft(rings, "iron", bevel=0.006)


def _motor_place(model: Model, plan: Plan) -> Vector:
    return plan.basin(model) + Vector((0, -(RADIUS + 0.28 + 0.02), 0))


def motor(model: Model, plan: Plan) -> Object:
    """The electric motor that drives the wheel.

    Returns:
        What to turn to spin its pinion.
    """
    model.begin("motor")
    at = _motor_place(model, plan)
    model.lathe([(DECK, 0.285), (level(0.045), 0.285)], "dark", at, UP, 32, bevel=0.012)
    model.lathe([(level(0.04), 0.205), (level(0.33), 0.205)], "steel", at, UP, 36)
    for i in range(16):
        a = 2 * math.pi * i / 16
        model.box(
            at + Vector((math.cos(a) * 0.218, math.sin(a) * 0.218, level(0.175))),
            (0.045, 0.022, 0.22),
            "dark",
            Matrix.Rotation(a, 3, "Z"),
            0.005,
        )
    for z in (level(0.065), level(0.305)):
        model.lathe(
            [(z - 0.03, 0.248), (z + 0.03, 0.248)], "steel", at, UP, 36, bevel=0.010
        )
    pinion = model.pivot(at + Vector((0, 0, WHEEL_Z)))
    _cog(model, 0.28 - 0.055, 0.07, 8, 0.095, (-0.040, 0.048), "gear", pinion, 0.5)
    model.lathe(
        [(-0.06, 0.11), (0.065, 0.11), (0.085, 0.08)],
        "gear",
        (0, 0, 0),
        UP,
        24,
        pinion,
        bevel=0.008,
    )
    model.lathe(
        [(0.06, 0.032), (0.10, 0.032)], "dark", (0, 0, 0), UP, 6, pinion, bevel=0.004
    )
    return pinion


def fittings(model: Model, plan: Plan) -> None:
    """Small things on the deck: gauges, and what feeds the motor."""
    view, place = model.view, model.place
    model.begin("trim")
    if view.lying:
        _transformers(model)
    for side in (-1, 1):
        stand = (
            place(side * 0.83, plan.front_y - 0.17, DECK)
            if not view.lying
            else place(side * 0.80, plan.front_y - 0.20, DECK)
        )
        model.lathe([(0, 0.030), (0.17, 0.030)], "brass", stand, UP, 12)
        _pressure_gauge(
            model,
            stand + Vector((0, 0, 0.20)),
            (0, -0.55 if side > 0 else 0.55, 0.8)
            if not view.lying
            else (side * 0.55, 0, 0.8),
        )
    if not view.lying:
        motor_at = _motor_place(model, plan)
        cable = curve(
            [
                motor_at + Vector((0.20, -0.02, DECK + 0.16)),
                motor_at + Vector((0.34, 0.02, DECK + 0.12)),
                motor_at + Vector((0.42, -0.18, DECK + 0.10)),
                place(plan.dome_x, plan.dome_y, 0)
                + Vector((-plan.dome_radius - 0.06, 0.10, DECK + 0.09)),
            ],
            8,
        )
        model.sweep(
            cable, lambda s: 0.042 + 0.010 * math.cos(2 * math.pi * s * 8), "black", 14
        )


def _transformers(model: Model) -> None:
    """Transformer blocks beside the basin."""
    for side in (-1, 1):
        block = model.place(side * 0.845, 0.42, DECK)
        model.box(block + Vector((0, 0, 0.05)), (0.25, 0.50, 0.10), "dark", bevel=0.016)
        for i in range(6):
            model.box(
                block + Vector((0, -0.19 + 0.076 * i, 0.15)),
                (0.22, 0.034, 0.14),
                "steel",
                bevel=0.008,
            )
        for k in (-1, 1):
            model.sweep(
                [
                    block + Vector((k * 0.06, -0.23, 0.17)),
                    block + Vector((k * 0.06, 0.23, 0.17)),
                ],
                0.028,
                "copper",
                12,
            )


def _pressure_gauge(model: Model, dial_center: Vector, facing: Point) -> None:
    dial_normal = Vector(facing).normalized()
    model.lathe(
        [(0, 0.082), (0.05, 0.082)], "brass", dial_center, dial_normal, 28, bevel=0.012
    )
    model.lathe([(0.045, 0.062), (0.054, 0.062)], "dial", dial_center, dial_normal, 24)
    u = dial_normal.cross(
        Vector((1, 0, 0)) if abs(dial_normal.x) < 0.7 else Vector((0, 1, 0))
    ).normalized()
    model.beam(
        dial_center + dial_normal * 0.058 - u * 0.01,
        dial_center + dial_normal * 0.058 + (u * 0.7 + dial_normal.cross(u) * 0.7) * 0.05,
        0.014,
        0.008,
        "red",
        bevel=0,
    )


def connector_mount(model: Model) -> None:
    """The home of the circuit connector, which the game draws on top."""
    model.begin("mount")
    if model.view.lying:
        _connector_plates(model)
    else:
        _control_cabinet(model)


def _control_cabinet(model: Model) -> None:
    """A cabinet between the domes, for when the machine runs up the screen."""
    cabinet = model.place(0, -1.10, 0)
    front = -1 if model.view.direction == "north" else 1
    model.box(
        cabinet + Vector((0, 0, DECK + 0.33)), (0.51, 0.30, 0.66), "steel", bevel=0.022
    )
    model.box(
        cabinet + Vector((0, 0, DECK + 0.03)), (0.50, 0.36, 0.06), "dark", bevel=0.014
    )
    model.box(
        cabinet + Vector((0, 0, DECK + 0.665)), (0.55, 0.35, 0.05), "dark", bevel=0.014
    )
    model.box(
        cabinet + Vector((0, front * 0.155, DECK + 0.34)),
        (0.485, 0.03, 0.56),
        "dark",
        bevel=0.012,
    )
    for x in (-0.218, 0.218):
        for z in (0.09, 0.59):
            model.bolt(
                cabinet + Vector((x, front * 0.17, DECK + z)),
                (0, front, 0),
                "steel",
                0.018,
                0.014,
            )
    for x in (-0.12, 0.12):
        model.sweep(
            curve(
                [
                    cabinet + Vector((x, -front * 0.10, DECK + 0.64)),
                    cabinet + Vector((x * 1.1, -front * 0.17, DECK + 0.74)),
                    cabinet + Vector((x * 1.3, -front * 0.24, DECK + 0.40)),
                    cabinet + Vector((x * 1.3, -front * 0.26, DECK + 0.06)),
                ],
                6,
            ),
            0.024,
            "black",
            10,
        )


def _connector_plates(model: Model) -> None:
    """A cabinet and a bolted plate on the deck, for when the machine runs across."""
    near = -1 if model.view.direction == "west" else 1  # the side that faces the viewer
    for side in (-1, 1):
        plate_center = model.place(side * 0.79, -0.33, DECK)
        model.box(
            plate_center + Vector((0, 0, 0.02)), (0.48, 0.66, 0.04), "dark", bevel=0.012
        )
        for x in (-0.20, 0.20):
            for y in (-0.29, 0.29):
                model.bolt(plate_center + Vector((x, y, 0.04)), UP, "steel", 0.020, 0.018)
        if side == near:
            model.box(
                plate_center + Vector((-side * 0.10, 0, 0.24)),
                (0.14, 0.54, 0.44),
                "steel",
                bevel=0.020,
            )
            model.box(
                plate_center + Vector((-side * 0.02, 0, 0.25)),
                (0.04, 0.50, 0.39),
                "dark",
                bevel=0.010,
            )
            for y in (-0.10, 0.10):
                model.sweep(
                    curve(
                        [
                            plate_center + Vector((-side * 0.12, y, 0.44)),
                            plate_center + Vector((-side * 0.16, y * 1.05, 0.54)),
                            plate_center + Vector((-side * 0.27, y * 1.15, 0.42)),
                            plate_center + Vector((-side * 0.34, y * 1.2, 0.16)),
                        ],
                        6,
                    ),
                    0.024,
                    "black",
                    10,
                )
        else:
            model.box(
                plate_center + Vector((0, 0, 0.055)),
                (0.34, 0.42, 0.05),
                "steel",
                bevel=0.014,
            )
            model.lathe(
                [(0.07, 0.10), (0.10, 0.10)], "brass", plate_center, UP, 24, bevel=0.010
            )
    model.box(
        model.place(0, -1.285, DECK + 0.21), (0.34, 0.13, 0.42), "steel", bevel=0.018
    )
