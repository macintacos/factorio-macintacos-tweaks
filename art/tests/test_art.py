"""Tests of the scripts in art/. They build the models with Blender and render nothing."""

import math
from collections import Counter
from pathlib import Path
from types import ModuleType
from typing import Any

import bpy
import numpy as np
import pytest
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
from PIL import Image

from mac_tweaks_art import fluid, gauge, outfall
from mac_tweaks_art.gauge import Gauge
from mac_tweaks_art.layout import DIRECTIONS, TILES, View
from mac_tweaks_art.outfall import FALLS, Outfall
from mac_tweaks_art.sheets import SheetWriter
from mac_tweaks_art.studio import Studio, reset_blender


def shape(item: Any) -> tuple[str, bytes]:
    """The part that a mesh belongs to, and where its corners are."""
    corners = [item.matrix_world @ v.co for v in item.data.vertices]
    return item["part"], np.round(corners, 4).tobytes()


def set_up(options: str) -> tuple[Outfall, Studio]:
    """The outfall in front of the camera, for options of outfall.py."""
    words = ["--out", "unused", "--passes", "body", *options.split()]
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


def test_crop_fits_what_the_camera_sees() -> None:
    """The crop leaves a little room around the parts it is for, and no more."""
    icon = "--icon --angle 148 --pitch 50"
    for options in (icon, *(f"--direction {d}" for d in DIRECTIONS)):
        machine, studio = set_up(options)
        scene = bpy.context.scene
        for name, items in (("moving", machine.moving), ("fluid", machine.fluid.objects)):
            corners = [o.matrix_world @ Vector(k) for o in items for k in o.bound_box]
            seen = [world_to_camera_view(scene, scene.camera, k) for k in corners]
            across = [(p.x - 0.5) * TILES for p in seen]
            down = [(0.5 - p.y) * TILES for p in seen]

            left, top, right, bottom = studio.extent(items)
            room = (
                min(across) - left,
                min(down) - top,
                right - max(across),
                bottom - max(down),
            )
            for side, tiles in zip(("left", "top", "right", "bottom"), room, strict=True):
                assert 0.04 < tiles < 0.07, (
                    f"{options}: {tiles:.3f} tiles of room to the {side} of the {name}"
                )


def test_no_mesh_is_there_twice() -> None:
    """Equal meshes in one place shade each other and leave noise."""
    for direction in DIRECTIONS:
        for icon in (False, True):
            for model in (Outfall, Gauge):
                reset_blender()
                machine = model(View(direction, angled=icon), icon=icon)
                bpy.context.view_layer.update()
                shapes = Counter(shape(item) for item in machine.meshes)
                twice = [part for (part, _), count in shapes.items() if count > 1]
                assert not twice, f"{model.__name__}, {direction}: {twice} built twice"


def test_frames_of_a_wrong_size_are_refused(tmp_path: Path) -> None:
    """A quick look with a small --px must not end up in the sprites."""
    small = Image.new("RGBA", (TILES * 32, TILES * 32), "white")
    with pytest.raises(ValueError, match="--px 128"):
        SheetWriter(tmp_path).save("body", [small])
    assert not list(tmp_path.iterdir()), "a sheet was written"


@pytest.mark.parametrize("script", [gauge, outfall])
def test_unknown_pass_is_refused_before_any_work(
    script: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A typo in the last pass must not cost the renders of the ones before it."""
    options = f"--out {tmp_path} --px 8 --samples 1 --passes body,shadwo"
    monkeypatch.setattr("sys.argv", ["script", *options.split()])
    with pytest.raises(SystemExit):
        script.main()

    message = capsys.readouterr().err
    assert "'shadwo'" in message
    assert "contact" in message, "the message doesn't list the passes there are"
    assert not list(tmp_path.iterdir()), "a pass was rendered"


def test_fluid_makes_its_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A run by hand may name a folder that isn't there yet."""
    out = tmp_path / "new" / "folder"
    monkeypatch.setattr("sys.argv", ["fluid", "north", str(out), "--frames", "0"])
    fluid.main()
    assert {p.name for p in out.iterdir()} == {"north-jet-00.png", "north-foam-00.png"}
