"""The studio that models are rendered in: options, camera and lights."""

import argparse
import math
from enum import Enum, auto
from functools import partial
from pathlib import Path
from typing import Any, Final, Self

import bpy
from mathutils import Vector

from mac_tweaks_art.layout import DIRECTIONS, TILES, View, turn_of

RGB = tuple[float, float, float]
Object = Any


class Lighting(Enum):
    """What a pass is lit by."""

    STUDIO = auto()  # everything, for the machine itself
    SHADOW = auto()  # one sun, of which only the shadow is kept
    CONTACT = auto()  # an even sky, of which only the shade under the machine is kept
    DARK = auto()  # nothing, for what glows


class RenderPass(Enum):
    """A picture that a model script can take, by its name on the command line.

    Each script lists its own as members: `BODY = "body", Lighting.STUDIO`.

    Attributes:
        lighting: What it is lit by.
    """

    lighting: Lighting

    def __new__(cls, name: str, lighting: Lighting) -> Self:
        """Makes the name the value, so that a pass can be looked up by it."""
        member = object.__new__(cls)
        member._value_ = name
        member.lighting = lighting
        return member


def _parse_passes(text: str, passes: type[RenderPass]) -> list[RenderPass]:
    """Reads a `--passes` argument: names with commas between them."""
    names = [item.value for item in passes]
    for name in text.split(","):
        if name not in names:
            raise argparse.ArgumentTypeError(
                f"no pass is called {name!r}, only {', '.join(names)}"
            )
    return [passes(name) for name in text.split(",")]


def argument_parser(
    description: str | None, passes: type[RenderPass]
) -> argparse.ArgumentParser:
    """The options that every model script takes, for one that has these passes."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--out", type=Path, required=True, help="folder for the frames")
    parser.add_argument("--direction", choices=DIRECTIONS, default="north")
    parser.add_argument(
        "--passes",
        type=partial(_parse_passes, passes=passes),
        required=True,
        help="with commas between them",
    )
    parser.add_argument("--px", type=int, default=128, help="pixels per tile")
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--threads", type=int, default=3)
    parser.add_argument("--angle", type=float, help="turn it to this angle instead")
    parser.add_argument("--pitch", type=float, help="look down at this angle, not 45")
    parser.add_argument("--wreck", action="store_true", help="what is left when it dies")
    parser.add_argument("--icon", action="store_true", help="simplify it for an icon")
    return parser


def view_of(args: argparse.Namespace) -> View:
    """How the options ask for the model to be stretched."""
    return View(args.direction, angled=args.angle is not None)


def turn(args: argparse.Namespace) -> float:
    """The angle that the options ask for, in radians."""
    return math.radians(turn_of(args.direction) if args.angle is None else args.angle)


# A dark warm room with a big softbox up left and a rusty glow from below, so that metal
# has something to reflect: direction, start and end of the falloff, color, strength.
_ROOM: Final = (
    ((0, 0, 1), -1.0, 1.0, (0.50, 0.54, 0.55), 0.30),
    ((-0.55, -0.35, 0.85), 0.80, 0.93, (1, 0.95, 0.84), 2.8),
    ((0.75, 0.5, 0.55), 0.86, 0.97, (0.75, 0.82, 1.0), 0.7),
    ((0.5, -0.8, -0.25), 0.55, 0.95, (1, 0.55, 0.28), 0.5),
    ((-0.9, 0.2, -0.1), 0.7, 0.97, (1, 0.55, 0.25), 0.55),
)


def reset_blender() -> None:
    """Empties the scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


class Studio:
    """Camera, lights and floor around the origin of the scene."""

    def __init__(self, args: argparse.Namespace) -> None:
        """Sets up the scene as the options ask."""
        self._scene = bpy.context.scene
        self._set_quality(args)
        self._place_camera(args.pitch)

        self._key = self._sun((0.55, -0.02, -1.0), 6.6, 6, (1, 0.96, 0.87))
        self._rim = self._sun((-1.0, 0.55, -0.6), 0.8, 25, (1.0, 0.74, 0.5))
        self._cast = self._sun((1.0, 0.12, -1.0), 4, 5)
        self._build_world()

        bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.30))
        self._floor = bpy.context.object
        self._floor.is_shadow_catcher = True

    def _set_quality(self, args: argparse.Namespace) -> None:
        render = self._scene.render
        render.engine = "CYCLES"
        render.resolution_x = render.resolution_y = TILES * args.px
        render.film_transparent = True
        render.image_settings.color_mode = "RGBA"
        render.image_settings.color_depth = "16"
        render.threads_mode = "FIXED"
        render.threads = args.threads
        render.use_persistent_data = True
        render.filter_size = 1.1
        self._scene.view_settings.view_transform = "Standard"

        cycles = self._scene.cycles
        cycles.samples = args.samples
        cycles.use_denoising = True
        cycles.max_bounces = 5
        cycles.transparent_max_bounces = 6
        cycles.use_adaptive_sampling = True
        cycles.adaptive_threshold = 0.02

    def _place_camera(self, pitch: float | None) -> None:
        """Looks down at 45 degrees, as the game does, or at a pitch of your own."""
        lens = bpy.data.cameras.new("camera")
        lens.type = "ORTHO"
        lens.sensor_fit = "HORIZONTAL"
        lens.ortho_scale = TILES
        lens.clip_end = 100

        camera = bpy.data.objects.new("camera", lens)
        if pitch is None:
            camera.rotation_euler = (math.pi / 4, 0, 0)
            camera.location = (0, -20, 20)
        else:
            q = math.radians(pitch)
            camera.rotation_euler = (math.pi / 2 - q, 0, 0)
            camera.location = Vector((0, -math.cos(q), math.sin(q))) * 28 + Vector(
                (0, 0, 0.2)
            )
        self._scene.collection.objects.link(camera)
        self._scene.camera = camera

    def _sun(
        self, direction: RGB, energy: float, angle: float, color: RGB = (1, 1, 1)
    ) -> Object:
        """A light from far away; the angle, in degrees, makes its shadows soft."""
        light = bpy.data.lights.new("sun", "SUN")
        light.energy = energy
        light.angle = math.radians(angle)
        light.color = color
        sun = bpy.data.objects.new("sun", light)
        sun.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
        self._scene.collection.objects.link(sun)
        return sun

    def _build_world(self) -> None:
        """What surrounds the machine under each lighting."""
        world = bpy.data.worlds.new("world")
        self._scene.world = world
        world.use_nodes = True
        self._tree = world.node_tree
        self._tree.nodes.clear()
        nodes, links = self._tree.nodes, self._tree.links

        def even(strength: float) -> Any:
            node = nodes.new("ShaderNodeBackground")
            node.inputs[1].default_value = strength
            return node.outputs[0]

        around = nodes.new("ShaderNodeTexCoord").outputs["Generated"]
        room = None
        for direction, start, end, color, strength in _ROOM:
            facing = nodes.new("ShaderNodeVectorMath")
            facing.operation = "DOT_PRODUCT"
            links.new(around, facing.inputs[0])
            facing.inputs[1].default_value = Vector(direction).normalized()

            falloff = nodes.new("ShaderNodeMapRange")
            falloff.interpolation_type = "SMOOTHSTEP"
            links.new(facing.outputs["Value"], falloff.inputs[0])
            falloff.inputs[1].default_value = start
            falloff.inputs[2].default_value = end
            falloff.inputs[4].default_value = strength

            glow = nodes.new("ShaderNodeBackground")
            glow.inputs[0].default_value = (*color, 1)
            links.new(falloff.outputs[0], glow.inputs[1])
            if room is None:
                room = glow.outputs[0]
                continue
            both = nodes.new("ShaderNodeAddShader")
            links.new(room, both.inputs[0])
            links.new(glow.outputs[0], both.inputs[1])
            room = both.outputs[0]

        black = even(0)
        self._surroundings = {
            Lighting.STUDIO: room,
            Lighting.SHADOW: black,
            Lighting.CONTACT: even(1),
            Lighting.DARK: black,
        }
        self._world_surface = nodes.new("ShaderNodeOutputWorld").inputs[0]

    def light(self, lighting: Lighting) -> None:
        """Lights the scene, with a floor only where a shadow is to fall on it."""
        self._key.hide_render = self._rim.hide_render = lighting is not Lighting.STUDIO
        self._cast.hide_render = lighting is not Lighting.SHADOW
        self._floor.hide_render = lighting not in (Lighting.SHADOW, Lighting.CONTACT)
        self._tree.links.new(self._surroundings[lighting], self._world_surface)

    def crop(self, border: tuple[float, ...] | None) -> None:
        """Renders only (left, top, right, bottom), in tiles from the center."""
        render = self._scene.render
        render.use_border = border is not None
        if border:
            left, top, right, bottom = border
            render.border_min_x = 0.5 + left / TILES
            render.border_max_x = 0.5 + right / TILES
            render.border_min_y = 0.5 - bottom / TILES
            render.border_max_y = 0.5 - top / TILES

    def render(self, path: Path) -> None:
        """Renders a frame to a file."""
        self._scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)

    def extent(self, items: list[Object]) -> tuple[float, float, float, float]:
        """Left, top, right and bottom of objects in the picture, with some room."""
        look = self._scene.camera.matrix_basis.inverted()
        corners = [
            look @ item.matrix_world @ Vector(k) for item in items for k in item.bound_box
        ]
        across = [p.x for p in corners]
        down = [-p.y for p in corners]
        return min(across) - 0.05, min(down) - 0.06, max(across) + 0.05, max(down) + 0.06
