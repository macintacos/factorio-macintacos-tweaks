"""Tests of the scripts in art/. They build the models with Blender and render nothing."""

import math
from pathlib import Path

import bpy
from mathutils import Matrix

import outfall
from outfall import FALLS, Outfall
from studio import Studio


def set_up(options: str) -> tuple[Outfall, Studio]:
    """The outfall in front of the camera, for options of outfall.py."""
    words = ["--out", "unused", "--passes", "unused", *options.split()]
    return outfall.set_up(outfall.parse_arguments(words))


def test_wreck_stays_tilted() -> None:
    """Posing a wreck for a frame leaves its moving parts as they fell."""
    machine, _ = set_up("--wreck")
    machine.move_to(0)

    pivots = [
        o for o in bpy.data.objects if o.type == "EMPTY" and o.parent == machine.root
    ]
    assert {o["part"] for o in pivots} == {"wheel", "motor", "beam"}
    for pivot in pivots:
        fallen = Matrix.Identity(3)
        for axis, degrees in FALLS[pivot["part"]][2]:
            fallen = fallen @ Matrix.Rotation(math.radians(degrees), 3, axis)
        off = pivot.matrix_basis.to_3x3().inverted() @ fallen
        angle = math.degrees(off.to_quaternion().angle)
        assert angle < 0.1, f"the {pivot['part']} is {angle:.0f} degrees off its fall"


def main() -> None:
    """Runs every test."""
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print(f"{Path(__file__).name}: {name} passed")


if __name__ == "__main__":
    main()
