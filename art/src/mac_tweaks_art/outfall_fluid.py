"""The fluid in the offshore outfall: meshes whose colors carry its streaks."""

import math
from dataclasses import dataclass
from typing import Any, Final

import bpy
import numpy as np

from mac_tweaks_art.geometry import Model, Object
from mac_tweaks_art.layout import FRAMES
from mac_tweaks_art.outfall_parts import CHUTE_HALF, CHUTE_START, RADIUS, Plan, level

LAYER: Final = "streaks"  # the color layer that the fluid's material shows

_SURFACE: Final = level(0.27)
_LIP: Final = level(0.12)
_RINGS, _SPOKES = 54, 224  # the grid of the pool
_COLUMNS, _ROWS = 56, 60  # the grid of the stream

Array = Any


@dataclass(frozen=True, slots=True)
class Whirl:
    """A wave that goes around in the pool.

    Attributes:
        radius: Where it is strongest.
        width: How far it reaches from there.
        waves: How many fit around the pool.
        turns: How many of them pass a place in a loop.
        phase: Where it starts, in radians.
        twist: How much it trails behind further out.
        strength: Its height.
    """

    radius: float
    width: float
    waves: int
    turns: int
    phase: float
    twist: float
    strength: float


@dataclass(frozen=True, slots=True)
class Ripple:
    """A wave that runs down the chute.

    Attributes:
        turns: How many of its waves pass a place in a loop.
        phase: Where it starts, in radians.
        across: How narrow it is from side to side.
        strength: Its height.
    """

    turns: int
    phase: float
    across: float
    strength: float


def _grid(rows: int, columns: int, *, around: bool) -> list[tuple[int, int, int, int]]:
    """The faces of a grid; going around joins its last column to its first."""
    faces = []
    for i in range(rows - 1):
        for j in range(columns if around else columns - 1):
            k = (j + 1) % columns
            a, b = i * columns, (i + 1) * columns
            faces.append(
                (a + j, b + j, b + k, a + k) if around else (a + j, a + k, b + k, b + j)
            )
    return faces


def _shade(height: Array, pattern: Array) -> Array:
    """Brightness: pale, with bright streaks along the zero lines of a pattern."""
    h = (height - height.mean()) / height.std()
    g = (pattern - pattern.mean()) / pattern.std()
    return (
        0.34
        + 0.09 * h
        + 0.50 * np.exp(-((g / 0.20) ** 2)) * np.clip(0.35 + 0.55 * h, 0, 1)
        + 0.16 * np.clip(h - 1.1, 0, 1)
    )


class Fluid:
    """The pool that turns in the basin and the stream that runs down the chute.

    Attributes:
        objects: Both of them.
    """

    def __init__(self, model: Model, plan: Plan) -> None:
        """Fills the machine, as it is in the first frame."""
        self._model = model
        self._plan = plan
        self._middle = plan.basin(model)
        rng = np.random.default_rng(4)
        self._whirls = [_random_whirl(rng) for _ in range(110)]
        self._ripples = [
            Ripple(
                turns=int(rng.integers(1, 4)),
                phase=rng.random() * 2 * math.pi,
                across=(rng.random() * 2 - 1) * 46,
                strength=0.4 + 0.6 * rng.random(),
            )
            for _ in range(60)
        ]

        model.begin("fluid")
        self._pool = self._add(_RINGS * _SPOKES, _grid(_RINGS, _SPOKES, around=True))
        self._stream = self._add(_COLUMNS * _ROWS, _grid(_ROWS, _COLUMNS, around=False))
        self.objects = [self._pool, self._stream]
        self.move_to(0)

    def _add(self, vertices: int, faces: list[tuple[int, int, int, int]]) -> Object:
        mesh = bpy.data.meshes.new("fluid")
        mesh.from_pydata([(0, 0, 0)] * vertices, [], faces)
        mesh.color_attributes.new(LAYER, "FLOAT_COLOR", "POINT")
        for face in mesh.polygons:
            face.use_smooth = True
        return self._model.adopt(mesh, "fluid")

    def move_to(self, frame: int) -> None:
        """Shapes and shades the fluid for a frame of the loop."""
        t = frame / FRAMES
        self._move_pool(t)
        self._move_stream(t)

    def _move_pool(self, t: float) -> None:
        radii = np.linspace(0.10, RADIUS - 0.085, _RINGS)
        turns = np.arange(_SPOKES) * 2 * math.pi / _SPOKES
        r, a = np.meshgrid(radii, turns, indexing="ij")
        height = np.zeros_like(r)
        pattern = np.zeros_like(r)
        for i, whirl in enumerate(self._whirls):
            wave = (
                whirl.strength
                * np.exp(-(((r - whirl.radius) / whirl.width) ** 2))
                * np.cos(
                    whirl.waves * a
                    + whirl.twist * whirl.waves * 0.35 * np.log(r)
                    - 2 * math.pi * whirl.turns * t
                    + whirl.phase
                )
            )
            height += wave
            pattern += wave * (1 if i % 2 else -1) * (1.3 if i % 3 else 0.4)

        z = _SURFACE - 0.05 * np.exp(-((r / 0.27) ** 2)) + 0.0035 * height
        x, y = self._middle.x + r * np.cos(a), self._middle.y + r * np.sin(a)
        _update(self._pool, (x, y, z), _shade(height, pattern))

    def _move_stream(self, t: float) -> None:
        s = np.linspace(0, 1, _ROWS)[:, None]  # down the chute
        q = np.linspace(-1, 1, _COLUMNS)[None, :]  # across it
        start = self._middle.y + math.cos(CHUTE_START) * (RADIUS - 0.10) - 0.06
        end = self._plan.lip_y * self._model.view.along + 0.015
        y = start + (end - start) * s
        half = CHUTE_HALF + (self._plan.lip_half - CHUTE_HALF) * s**1.5

        height = np.zeros((_ROWS, _COLUMNS))
        pattern = np.zeros((_ROWS, _COLUMNS))
        for i, ripple in enumerate(self._ripples):
            phase = ripple.phase
            wave = (
                ripple.strength
                * np.cos(ripple.across * q * 0.55 + phase + 0.8 * np.sin(2 * q + phase))
                * np.cos(2 * math.pi * ripple.turns * ((y - start) / 1.7 - t) + phase * 3)
            )
            height += wave
            pattern += wave * (1 if i % 2 else -1)

        z = (
            _SURFACE
            - 0.02
            - (_SURFACE - 0.02 - _LIP - 0.03) * s**1.3
            - 0.012 * np.clip((s - 0.8) / 0.2, 0, 1) ** 2
        )
        z = z + 0.0035 * height * (1 - 0.8 * np.clip((s - 0.75) / 0.25, 0, 1))
        shade = (
            _shade(height, pattern) * (1 - 0.35 * np.clip((s - 0.7) / 0.3, 0, 1))
            + 0.17 * np.clip((s - 0.35) / 0.65, 0, 1) ** 1.5
        )
        _update(self._stream, (q * half, np.broadcast_to(y, height.shape), z), shade)


def _random_whirl(rng: np.random.Generator) -> Whirl:
    """Throws the dice, in an order that the finished sprites depend on."""
    radius = 0.14 + 0.66 * rng.random()
    waves = int(rng.integers(1, 7))
    speed = 0.75 - 0.55 * (radius - 0.14) / 0.66
    turns = max(1, round(waves * speed * (0.8 + 0.4 * rng.random())))
    return Whirl(
        radius=radius,
        width=0.022 + 0.05 * rng.random(),
        waves=waves,
        turns=turns,
        phase=rng.random() * 2 * math.pi,
        twist=3.2 + 2.0 * rng.random(),
        strength=1 / (waves**0.3),
    )


def _update(item: Object, position: tuple[Array, Array, Array], shade: Array) -> None:
    """Moves the vertices of a mesh and paints them grey."""
    mesh = item.data
    mesh.vertices.foreach_set("co", np.stack(position, -1).astype("f4").ravel())
    colors = np.repeat(np.clip(shade, 0, 1).ravel()[:, None], 4, 1)
    colors[:, 3] = 1
    mesh.color_attributes[LAYER].data.foreach_set("color", colors.astype("f4").ravel())
    mesh.update()
