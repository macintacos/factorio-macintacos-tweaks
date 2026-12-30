"""Models and renders the offshore outfall, pass by pass."""

import argparse
import math
from collections.abc import Sequence
from typing import Final

import bpy
from mathutils import Matrix, Vector

from mac_tweaks_art import outfall_parts as parts
from mac_tweaks_art.geometry import Model, Object
from mac_tweaks_art.layout import FRAMES, View, parse_frames
from mac_tweaks_art.materials import (
    Materials,
    RustSource,
    emission,
    holdout,
    painted,
    plain,
    shared_materials,
    worn,
)
from mac_tweaks_art.outfall_fluid import LAYER, Fluid
from mac_tweaks_art.outfall_parts import Plan, Rocker
from mac_tweaks_art.studio import (
    Lighting,
    RenderPass,
    Studio,
    argument_parser,
    reset_blender,
    turn,
    view_of,
)


# Everything but the machine itself gets a sheet of its own: the wheel goes on top of the
# fluid, and the game tints the fluid and switches the lamps.
class Pass(RenderPass):
    """What can be rendered of the outfall."""

    MAIN = "main", Lighting.STUDIO  # all of it, for the wreck
    BODY = "body", Lighting.STUDIO  # what stands still
    MOVING = "moving", Lighting.STUDIO
    FLUID = "fluid", Lighting.STUDIO
    GLOSS = "gloss", Lighting.STUDIO  # what the fluid reflects
    SHADOW = "shadow", Lighting.SHADOW
    CONTACT = "contact", Lighting.CONTACT
    LED = "led", Lighting.DARK  # the lamps
    LIT = "lit", Lighting.DARK  # what glowing fluid lights up


ANIMATED: Final = (Pass.MOVING, Pass.FLUID, Pass.GLOSS)

# How the parts come to lie in the wreck: a point, how far it moves, turns around it.
FALLS: Final = {
    "wheel": ((0, 0.45, 0.6), (0.40, 0.16, -0.20), (("Z", 20), ("X", -34), ("Y", 22))),
    "dome": ((0, -1.4, 0.4), (-0.03, -0.04, -0.12), (("Z", -10), ("Y", 13), ("X", -5))),
    "beam": ((0, -1.44, 1.1), (0.16, 0.34, -0.62), (("Z", 38), ("Y", -15))),
    "gate": ((0, 1.43, 0.5), (-0.26, -0.10, -0.36), (("Z", -19), ("X", 20), ("Y", -17))),
    "motor": ((0, -0.7, 0.3), (-0.08, -0.06, -0.16), (("Z", 20), ("X", 18))),
    "feed": ((0, -0.6, 0.3), (0.10, 0.02, -0.10), (("Z", 13),)),
    "mount": ((0, -1.55, 0.3), (0.06, -0.05, -0.16), (("Z", -15), ("X", 15))),
    "chute": ((0, 1.7, 0.2), (0.08, -0.05, -0.24), (("Z", 9), ("X", -9))),
    "basin": ((0, 0.45, 0.3), (0.02, 0, -0.06), (("Z", 5), ("X", -3))),
    "deck": ((0, -0.3, 0), (0, 0, -0.02), (("Z", -1.5),)),
    "inlet": ((0, -2.0, 0), (-0.03, -0.03, -0.03), (("Z", -4),)),
}


def materials(plan: Plan, view: View) -> Materials:
    """What the outfall is made of."""
    dome = (plan.dome_x * view.across, plan.dome_y * view.along)
    basin_y = plan.basin_y * view.along
    return shared_materials() | {
        "pipe": worn(
            "pipe",
            "#8f8a76",
            "#6a6454",
            rust=("#4a2611", "#94531c"),
            rust_amount=0.6,
            chip=0.35,
            metallic=0.65,
            rough=0.40,
            grime=0.6,
            dust=0.05,
        ),
        "tank": worn(
            "tank",
            "#aaae9c",
            "#7d8376",
            rust=("#6a340f", "#cc7d1c"),
            chip=0.46,
            rust_amount=0.7,
            streak=0.9,
            grime=0.55,
            dust=0.08,
            scratch=0.5,
            metallic=0.40,
            rough=0.42,
            rust_from=RustSource(*dome, 0.13, 0.33, 0.56, 0.20),
        ),
        "newer": worn(
            "newer",
            "#5b6a58",
            "#414d42",
            rust=("#5a2b0e", "#b0661b"),
            chip=0.40,
            rust_amount=0.5,
            streak=0.7,
            grime=0.6,
            dust=0.10,
            scratch=0.3,
            metallic=0.40,
            rough=0.40,
            rust_from=RustSource(*dome, 0.13, 0.24, 0.54, 0.10),
        ),
        "olive": worn(
            "olive",
            "#66705f",
            "#485045",
            rust=("#4a2611", "#b0661b"),
            chip=0.46,
            rust_amount=0.65,
            streak=0.9,
            grime=0.65,
            dust=0.12,
            metallic=0.40,
            rough=0.44,
            rust_from=RustSource(0, basin_y, 0.70, 0.80, 0.44, 0.16),
        ),
        "copper": worn(
            "copper",
            "#8a5038",
            "#5c3627",
            bare=("#c78e6a", "#80503a"),
            rust=("#2a1710", "#5b3a28"),
            chip=0.42,
            rust_amount=0.5,
            metallic=0.75,
            rough=0.38,
            grime=0.65,
            dust=0.05,
            streak=0.6,
        ),
        "iron": worn(
            "iron",
            *(("#c9bfa9", "#9c927f") if plan.icon else ("#6c655b", "#47423b")),
            bare=("#c2bbae", "#8a8378"),
            rust=("#40241a", "#8a4c22"),
            chip=0.52,
            edge=1.35,
            rust_amount=0.75,
            metallic=0.70,
            rough=0.38,
            grime=0.6,
            dust=0.0,
            streak=0.3,
            repeats=3,
        ),
        "deck": worn(
            "deck",
            "#5f6257",
            "#45483f",
            rust=("#4a270f", "#9c5a1c"),
            chip=0.40,
            rust_amount=0.85,
            metallic=0.45,
            rough=0.46,
            grime=0.6,
            dust=0.18,
            scratch=0.45,
        ),
        "pile": worn(
            "pile",
            "#4d4538",
            "#332d25",
            chip=0.3,
            rust_amount=0.8,
            rough=0.7,
            grime=0.7,
            dust=0.0,
            under_water=True,
        ),
        "red": worn(
            "red",
            "#8a2f1f",
            "#5f2218",
            chip=0.60,
            rust_amount=0.5,
            rough=0.45,
            grime=0.6,
            dust=0.05,
            edge=1.2,
        ),
        "basin": worn(
            "basin",
            "#4c473d",
            "#332f28",
            rust=("#3b2015", "#7d4320"),
            chip=0.3,
            rust_amount=0.8,
            metallic=0.3,
            rough=0.6,
            grime=0.7,
            dust=0.0,
        ),
        "fluid": painted("fluid", LAYER, 0.16),
        "gloss": plain("gloss", "#000000", 0.13),
        "dial": plain("dial", "#8f8769", 0.5),
        "led": plain("led", "#24302a", 0.15),
    }


class Outfall:
    """The whole machine.

    Attributes:
        root: The object that all others hang from.
        meshes: Everything that can be seen.
        moving: The meshes of the wheel, the pinion and the walking beam.
        fluid: The fluid in it.
    """

    def __init__(self, view: View, *, icon: bool) -> None:
        """Builds the machine."""
        plan = Plan.for_view(view, icon=icon)
        model = Model(view, materials(plan, view), pristine={"fluid", "inlet"})
        self.root = model.root
        self._lip = plan.chute(model, 1)[2]

        parts.deck(model, plan)
        if not icon:
            parts.repairs(model, plan)
        parts.pilings(model, plan)
        parts.inlets(model)
        dome_top = parts.domes(model, plan)
        self._rocker: Rocker | None = None
        if not icon:
            parts.relief_pipes(model, plan)
            self._rocker = parts.walking_beam(model, plan, dome_top)
        parts.feed_pipes(model, plan)
        parts.basin(model, plan)
        parts.chute(model, plan)
        parts.sluice_gate(model, plan)
        self._wheel = parts.wheel(model, plan)
        self._pinion = parts.motor(model, plan)
        parts.fittings(model, plan)
        if not icon:
            parts.connector_mount(model)
        self.fluid = Fluid(model, plan)

        self.meshes = model.meshes
        pivots = [self._wheel, self._pinion]
        if self._rocker:
            pivots += [self._rocker.beam, *self._rocker.rods]
        self.moving = [o for o in self.meshes if o.parent in pivots]
        self._collapsed = False

    def move_to(self, frame: int) -> None:
        """Poses the machine for a frame of the loop. A wreck stays as it fell."""
        if self._collapsed:
            return

        cycle_angle = 2 * math.pi * frame / FRAMES
        self._wheel.rotation_euler = (0, 0, cycle_angle / 3)
        self._pinion.rotation_euler = (0, 0, -cycle_angle)
        self.fluid.move_to(frame)
        if not self._rocker:
            return

        tilt = 0.17 * math.sin(cycle_angle)
        self._rocker.beam.rotation_euler = (0, -tilt, 0)
        for rod, side in zip(self._rocker.rods, (-1, 1), strict=True):
            # FIXME: the rods hang from the height of the chute's lip, not of the beam,
            # so the domes hide them.
            rod.location.z = self._lip + side * self._rocker.arm * math.sin(tilt)

    def collapse(self) -> None:
        """Knocks the parts over, each around a point of its own."""
        self._collapsed = True
        for part, (point, shift, turns) in FALLS.items():
            fall = Matrix.Translation(Vector(point) + Vector(shift))
            for axis, degrees in turns:
                fall = fall @ Matrix.Rotation(math.radians(degrees), 4, axis)
            fall = fall @ Matrix.Translation(-Vector(point))
            for item in self.root.children:
                if item["part"] == part:
                    item.matrix_basis = fall @ item.matrix_basis


class PassDresser:
    """Dresses the machine for a pass: what takes part in it, and in which material."""

    def __init__(self, outfall: Outfall, hidden: set[str]) -> None:
        """Remembers what the machine is made of.

        Args:
            outfall: The machine.
            hidden: Parts to leave out of every pass.
        """
        self._outfall = outfall
        self._hidden = hidden
        self._own = [o.data.materials[0] for o in outfall.meshes]
        self._gloss = bpy.data.materials["gloss"]
        self._cut_out = holdout("hold")
        self._lamp = emission("lamp")
        self._glow = emission("hot", 5.0)

    def dress(self, current: Pass) -> None:
        """Dresses it for a pass."""
        shadow = current.lighting in (Lighting.SHADOW, Lighting.CONTACT)
        for item, own in zip(self._outfall.meshes, self._own, strict=True):
            moving = item in self._outfall.moving
            fluid = item in self._outfall.fluid.objects
            # the wheel still shades the fluid that it is drawn on top of
            above = moving and current in (Pass.FLUID, Pass.GLOSS)
            item.hide_render = (
                item["part"] in self._hidden
                or (moving and current in (Pass.BODY, Pass.LED, Pass.LIT))
                or (fluid and current in (Pass.BODY, Pass.MOVING, Pass.LED))
                or (fluid and shadow)
            )
            item.visible_camera = not (shadow or above or (fluid and current is Pass.LIT))
            item.data.materials[0] = self._material(
                current, own, moving=moving, fluid=fluid
            )

    def _material(
        self, current: Pass, own: Object, *, moving: bool, fluid: bool
    ) -> Object:
        match current:
            case Pass.FLUID | Pass.GLOSS if not fluid:
                return own if moving else self._cut_out
            case Pass.GLOSS:
                return self._gloss
            case Pass.MOVING if not moving:
                return self._cut_out
            case Pass.LED:
                return self._lamp if own.name == "led" else self._cut_out
            case Pass.LIT if fluid:
                return self._glow
        return own


def parse_arguments(words: Sequence[str] | None = None) -> argparse.Namespace:
    """Reads the command line, or these words instead."""
    parser = argument_parser(__doc__, Pass)
    parser.add_argument(
        "--frames",
        type=parse_frames,
        default=[0],
        help="of the animated passes: all, or numbers with commas between them",
    )
    parser.add_argument("--hide", default="", help="parts to leave out")
    parser.add_argument("--border", help="left,top,right,bottom to render, in tiles")
    return parser.parse_args(words)


def set_up(args: argparse.Namespace) -> tuple[Outfall, Studio]:
    """Builds the machine that the options ask for, in front of the camera."""
    reset_blender()
    view = view_of(args)
    outfall = Outfall(view, icon=args.icon)
    studio = Studio(args)
    if args.wreck:
        outfall.collapse()

    # the basin stands over the middle of the tile, but for an icon
    facing = turn(args)
    outfall.root.rotation_euler = (0, 0, facing)
    if not args.icon:
        ahead = Vector((0, 0.5 * view.along, 0))
        outfall.root.location = Matrix.Rotation(facing, 3, "Z") @ ahead
    bpy.context.view_layer.update()
    return outfall, studio


def main() -> None:
    """Renders the passes that the command line asks for."""
    args = parse_arguments()
    outfall, studio = set_up(args)

    hidden = set(args.hide.split(","))
    if args.wreck:
        hidden |= {"trim", "fluid", "pile"}
    if args.icon:
        hidden |= {"trim", "pile", "gate", "motor", "feed"}
    dresser = PassDresser(outfall, hidden)

    border = tuple(float(v) for v in args.border.split(",")) if args.border else None
    for current in args.passes:
        studio.light(current.lighting)
        dresser.dress(current)
        if current in ANIMATED:  # only the part of the frame that changes
            changing = outfall.moving if current is Pass.MOVING else outfall.fluid.objects
            studio.crop(studio.extent(changing))
        else:
            studio.crop(border)
        for frame in args.frames if current in ANIMATED else [0]:
            outfall.move_to(frame)
            studio.render(args.out / f"{args.direction}-{current.value}-{frame:02d}.png")


if __name__ == "__main__":
    main()
