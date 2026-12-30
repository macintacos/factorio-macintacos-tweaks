"""Simulates the jet of the offshore outfall, its splash and the foam it leaves.

Particles in a loop, drawn in greys with alpha; the game tints them per fluid.
"""

import argparse
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from mac_tweaks_art.layout import (
    DIRECTIONS,
    FRAMES,
    SPRITE_PIXELS,
    TILES,
    View,
    parse_frames,
    turn_of,
)

Array = Any

FPS: Final = 30.0
LOOP: Final = FRAMES / FPS  # seconds
FINE: Final = 2  # subpixels across a pixel
FINE_SIZE: Final = TILES * SPRITE_PIXELS * FINE

GRAVITY: Final = 3.4
SLOPE: Final = 0.25  # of the chute, in radians
THICKNESS: Final = 0.045  # of the jet, from its middle

STRANDS: Final = 420
PER_STRAND: Final = 300
DROPS: Final = 330
BUBBLES: Final = 120000
CLUSTERS: Final = 560


@dataclass(frozen=True, slots=True)
class Spout:
    """Where the jet leaves the machine and how, as seen from one side.

    Attributes:
        turn: How the machine is turned, in radians.
        pitch: How steeply the camera looks down, in radians.
        ahead: From the middle of the picture to the middle of the machine.
        lift: How far the camera looks above the ground.
        lip_y: The end of the chute in outfall_parts.py.
        lip_z: Its height.
        half_width: Half its width.
        water: Height of the water that the jet lands in.
        speed: Of the jet.
        drift: How far the foam floats away.
    """

    turn: float
    pitch: float
    ahead: float
    lift: float
    lip_y: float
    half_width: float
    lip_z: float = 0.245
    water: float = -0.42
    speed: float = 0.95
    drift: float = 0.10

    @classmethod
    def facing(cls, direction: str) -> "Spout":
        """The spout as the game shows it."""
        view = View(direction)
        # facing north, carry the splash out from behind the machine
        speed, drift = (1.15, 0.60) if direction == "north" else (0.95, 0.10)
        return cls(
            turn=math.radians(turn_of(direction)),
            pitch=math.radians(45),
            ahead=0.5 * view.along,
            lift=0,
            lip_y=(1.47 if view.upright else 1.68) * view.along,
            half_width=(0.66 if view.upright else 0.74) - 0.015,
            speed=speed,
            drift=drift,
        )

    @classmethod
    def for_icon(cls, angle: float, pitch: float) -> "Spout":
        """The spout at an angle of its own, in degrees, above shallower water."""
        return cls(
            turn=math.radians(angle),
            pitch=math.radians(pitch),
            ahead=0,
            lift=0.2 * math.cos(math.radians(pitch)),
            lip_y=1.42 * View("north", angled=True).along,
            half_width=0.685,
            water=-0.16,
            speed=0.7,
        )

    def turned(self, x: Array, y: Array) -> tuple[Array, Array]:
        """Positions on the ground after turning the machine."""
        c, s = math.cos(self.turn), math.sin(self.turn)
        y = y + self.ahead
        return c * x + -s * y, s * x + c * y

    def splat(self, x: Array, y: Array, z: Array, weight: Array, blur: float) -> Array:
        """Draws particles as soft dots, each adding its weight to the picture."""
        across, up = self.turned(x, y)
        up = up * math.sin(self.pitch) + z * math.cos(self.pitch)
        px = (across + TILES / 2) * SPRITE_PIXELS * FINE - 0.5
        py = (TILES / 2 - up + self.lift) * SPRITE_PIXELS * FINE - 0.5

        picture = np.zeros((FINE_SIZE, FINE_SIZE))
        left, top = np.floor(px).astype(int), np.floor(py).astype(int)
        u, v = px - left, py - top
        for i, j, share in (
            (0, 0, (1 - u) * (1 - v)),
            (1, 0, u * (1 - v)),
            (0, 1, (1 - u) * v),
            (1, 1, u * v),
        ):
            xi, yi = left + i, top + j
            inside = (xi >= 0) & (xi < FINE_SIZE) & (yi >= 0) & (yi < FINE_SIZE)
            np.add.at(picture, (yi[inside], xi[inside]), (weight * share)[inside])
        return gaussian_filter(picture, blur * FINE)


def _per_particle(strands: Array) -> Array:
    """Repeats what belongs to a strand for each of its particles."""
    return np.repeat(strands, PER_STRAND)


class Jet:
    """Strands of water, each with its own offset, speed and rhythm."""

    def __init__(self, rng: np.random.Generator, spout: Spout) -> None:
        """Throws the dice for every particle."""
        particle_count = STRANDS * PER_STRAND
        half = spout.half_width
        across = half * np.clip(
            (2 * rng.random(STRANDS) - 1) + 0.03 * rng.standard_normal(STRANDS), -1, 1
        )
        depth = THICKNESS * (2 * rng.random(STRANDS) - 1)
        depth = depth * np.sqrt(1 - 0.5 * (across / half) ** 4)
        from_middle = THICKNESS * np.abs(depth / THICKNESS)
        speed = spout.speed * (
            1
            + 0.10 * rng.standard_normal(STRANDS)
            - 0.16 * (from_middle / THICKNESS) ** 2
        )
        phase = rng.random(STRANDS) * LOOP
        length = 0.45 + 0.5 * rng.random(STRANDS)

        self._across = across / half
        self._x = _per_particle(across) + 0.014 * rng.standard_normal(particle_count)
        particle_depth = _per_particle(depth) + 0.014 * rng.standard_normal(
            particle_count
        )
        self._y = spout.lip_y + particle_depth * math.sin(SLOPE)
        self._z = spout.lip_z + particle_depth * math.cos(SLOPE)
        self._vx = (
            0.16 * _per_particle(across) / half
            + _per_particle(0.09 * rng.standard_normal(STRANDS))
            + 0.03 * rng.standard_normal(particle_count)
        )
        self._vy = _per_particle(speed) * math.cos(SLOPE)
        self._vz = (
            -_per_particle(speed) * math.sin(SLOPE) + 0.10 * particle_depth / THICKNESS
        )
        self._born = (
            _per_particle(phase)
            + _per_particle(length) * LOOP * rng.random(particle_count)
        ) % LOOP

        fall = self._z - spout.water
        self._lands_after = (
            self._vz + np.sqrt(self._vz**2 + 2 * GRAVITY * fall)
        ) / GRAVITY
        self.landing_x = self._x + self._vx * self._lands_after
        self.landing_y = self._y + self._vy * self._lands_after
        self._spout = spout

    def light(self, rng: np.random.Generator) -> Array:
        """Makes some particles brighter; streaks and pulses then travel with them.

        Returns:
            The brightness of every particle, which `draw` asks for.
        """
        patches = np.interp(self._across, np.linspace(-1, 1, 31), rng.random(31))
        strands = _per_particle(0.40 + 0.26 * rng.random(STRANDS) ** 1.2 + 0.28 * patches)
        rhythm = _per_particle(2.2 * patches + 0.35 * rng.random(STRANDS))
        pulse = np.sin(2 * np.pi * (2 * self._born / LOOP + rhythm))
        return strands * (0.74 + 0.26 * pulse)

    def draw(self, t: float, brightness: Array) -> tuple[Array, Array]:
        """Brightness and alpha at a time, for particles as bright as this."""
        spout = self._spout
        age = (t - self._born) % LOOP
        in_air = age < self._lands_after
        x, y = self._x + self._vx * age, self._y + self._vy * age
        z = self._z + self._vz * age - 0.5 * GRAVITY * age**2
        _, up = spout.turned(x, y)
        # what is nearest to the camera dominates
        near = np.exp(7.0 * ((z - spout.lip_z) - (up - up[in_air].mean()) * 0.8))

        def splat(weight: Array, blur: float) -> Array:
            return spout.splat(x[in_air], y[in_air], z[in_air], weight[in_air], blur)

        density = splat(np.ones_like(x), 1.15)
        density /= np.percentile(density[density > density.max() * 0.02], 60)
        total = splat(near, 0.95)
        least = total.max() * 1e-5
        shine = splat(near * brightness, 0.95) / np.maximum(total, least)
        alpha = np.clip(1 - np.exp(-6.5 * density**1.15), 0, 1) * 0.96

        # shade it like a surface, but not at the lip, where it is still smooth
        thickness = gaussian_filter(np.minimum(density, 1.6), 2.2 * FINE)
        relief = (
            np.gradient(thickness, axis=1) * 0.8 + np.gradient(thickness, axis=0)
        ) * 7
        fresh = splat(near * np.clip(1 - age / 0.16, 0, 1), 1.6)
        fresh = fresh / np.maximum(gaussian_filter(total, 1.3 * FINE), least)
        relief = relief * np.clip(1 - 1.6 * fresh, 0, 1)
        light = 0.10 + 0.86 * shine + np.clip(relief, -0.10, 0.12)
        light = light + 0.8 * (light - gaussian_filter(light, 2.2 * FINE))

        # it turns white where it hits the water
        churn = splat(near * np.clip((spout.water + 0.17 - z) / 0.17, 0, 1), 2.0)
        churn = churn / np.maximum(gaussian_filter(total, 1.75 * FINE), least)
        light = light + 0.30 * np.clip(churn, 0, 1)
        return 0.26 + 0.74 * np.clip(light, 0, 1), alpha


class Spray:
    """Droplets thrown up where the jet lands."""

    def __init__(self, rng: np.random.Generator, spout: Spout, jet: Jet) -> None:
        """Throws the dice for every droplet."""
        splashed_by = rng.integers(0, len(jet.landing_x), DROPS)
        self._x, self._y = jet.landing_x[splashed_by], jet.landing_y[splashed_by]
        direction_thrown = 2 * np.pi * rng.random(DROPS)
        speed = 0.22 + 0.62 * rng.random(DROPS) ** 1.6
        self._vx = speed * np.cos(direction_thrown) * 1.25
        self._vy = speed * np.sin(direction_thrown) * 0.9 + 0.32
        self._vz = 0.5 + 0.85 * rng.random(DROPS)
        self._born = rng.random(DROPS) * LOOP
        self._lands_after = 2 * self._vz / GRAVITY
        self._weight = 0.35 + 1.0 * rng.random(DROPS) ** 2
        self._spout = spout

    def draw(self, t: float) -> Array:
        """Alpha at a time."""
        age = (t - self._born) % LOOP
        in_air = age < self._lands_after
        weight = self._weight[in_air] * (1 - (age / self._lands_after)[in_air] * 0.6)
        picture = np.zeros((FINE_SIZE, FINE_SIZE))
        for lag in (0, 0.35, 0.7):  # short motion blur
            lagged_age = age - lag / FPS
            x, y = self._x + self._vx * lagged_age, self._y + self._vy * lagged_age
            z = self._spout.water + self._vz * lagged_age - 0.5 * GRAVITY * lagged_age**2
            picture += self._spout.splat(x[in_air], y[in_air], z[in_air], weight, 0.55)
        return np.clip(picture * 2.6, 0, 1) * 0.9


class Foam:
    """Clusters of bubbles that drift outwards on the surface."""

    def __init__(self, rng: np.random.Generator, spout: Spout, jet: Jet) -> None:
        """Throws the dice for every cluster and bubble."""
        self._cluster = rng.integers(0, CLUSTERS, BUBBLES)
        splashed_by = rng.integers(0, len(jet.landing_x), CLUSTERS)
        self._x, self._y = jet.landing_x[splashed_by], jet.landing_y[splashed_by]
        self._heading = 2 * np.pi * rng.random(CLUSTERS)
        self._speed = 0.16 + 0.46 * rng.random(CLUSTERS)
        self._born = rng.random(CLUSTERS) * LOOP
        self._life = 0.7 + 1.1 * rng.random(CLUSTERS)
        self._radius = 0.035 + 0.085 * rng.random(CLUSTERS)

        # most bubbles fill their cluster, the others make up its ragged rim
        self._angle = 2 * np.pi * rng.random(BUBBLES)
        self._distance = np.where(
            rng.random(BUBBLES) < 0.42,
            0.86 + 0.10 * rng.standard_normal(BUBBLES),
            np.sqrt(rng.random(BUBBLES)),
        )
        ragged = 1
        for lobes, depth in ((2, 0.30), (3, 0.22), (5, 0.12)):
            phase = 6.3 * rng.random(CLUSTERS)[self._cluster]
            ragged = ragged + depth * np.sin(lobes * self._angle + phase)
        self._distance = self._distance * ragged
        self._spout = spout

    def draw(self, t: float) -> tuple[Array, Array]:
        """Brightness and alpha at a time."""
        foam = np.zeros((FINE_SIZE, FINE_SIZE))
        for loops in range(2):  # some outlive the loop
            foam += self._draw_loop((t - self._born) % LOOP + loops * LOOP)
        foam /= np.percentile(foam[foam > foam.max() * 0.03], 72)

        alpha = np.clip(1 - np.exp(-1.15 * foam**1.7), 0, 1)
        sharper = alpha - gaussian_filter(alpha, 2 * FINE)
        relief = gaussian_filter(foam, 0.8 * FINE) - gaussian_filter(foam, 3 * FINE)
        return (
            np.clip(0.74 + 0.30 * relief, 0.45, 1),
            np.clip(alpha * 0.9 + 0.25 * sharper, 0, 0.92),
        )

    def _draw_loop(self, age: Array) -> Array:
        done = np.minimum(age / self._life, 1)
        spread = 1 - np.exp(-2.2 * age)
        x = self._x * 1.1 + np.cos(self._heading) * self._speed * spread * 1.2
        y = self._y + np.sin(self._heading) * self._speed * spread
        y = y + self._spout.drift * spread
        radius = self._radius * (1 + 1.9 * done)
        weight = (1 - done) ** 1.2 * np.minimum(1, age * 10)

        cluster_of = self._cluster
        x = x[cluster_of] + radius[cluster_of] * self._distance * np.cos(self._angle)
        y = (
            y[cluster_of]
            + radius[cluster_of] * self._distance * np.sin(self._angle) * 0.85
        )
        is_showing = (done < 1)[cluster_of] & (y > self._spout.lip_y - 0.25)
        z = np.full_like(x[is_showing], self._spout.water)
        return self._spout.splat(
            x[is_showing], y[is_showing], z, weight[cluster_of][is_showing], 0.9
        )


def _picture(light: Array, alpha: Array) -> Image.Image:
    """Scales down to the size of the sprite."""
    size = TILES * SPRITE_PIXELS
    fine = np.zeros((FINE_SIZE, FINE_SIZE, 4))
    fine[..., :3] = light[..., None] * alpha[..., None]
    fine[..., 3] = alpha
    averaged = fine.reshape(size, FINE, size, FINE, 4).mean((1, 3))
    opacity = averaged[..., 3:]
    visible = opacity > 1e-4
    averaged[..., :3] = np.where(
        visible, averaged[..., :3] / np.maximum(opacity, 1e-4), averaged[..., :3]
    )
    return Image.fromarray((np.clip(averaged, 0, 1) * 255 + 0.5).astype("uint8"), "RGBA")


class Simulation:
    """The jet with its spray, and the foam."""

    def __init__(self, spout: Spout) -> None:
        """Throws the dice, in an order that the finished sprites depend on."""
        rng = np.random.default_rng(11)
        self._jet = Jet(rng, spout)
        self._spray = Spray(rng, spout, self._jet)
        self._foam = Foam(rng, spout, self._jet)
        self._brightness = self._jet.light(rng)

    def draw(self, frame: int) -> dict[str, Image.Image]:
        """The layers of a frame by name."""
        t = frame / FPS
        light, jet = self._jet.draw(t, self._brightness)
        spray = self._spray.draw(t) * (1 - 0.75 * jet)
        alpha = 1 - (1 - jet) * (1 - spray)
        light = np.clip(light, 0.2, 1) * jet * (1 - spray) + 0.98 * spray
        light = np.clip(light / np.maximum(alpha, 1e-4), 0.14, 1)
        return {
            "jet": _picture(light, np.clip(alpha, 0, 1)),
            "foam": _picture(*self._foam.draw(t)),
        }


def main() -> None:
    """Draws the frames that the command line asks for."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("view", choices=(*DIRECTIONS, "icon"))
    parser.add_argument("out", type=Path, help="folder for the frames")
    parser.add_argument(
        "--frames",
        type=parse_frames,
        default="all",
        help="all, or numbers with commas between them",
    )
    parser.add_argument("--angle", type=float, default=148, help="of the icon")
    parser.add_argument("--pitch", type=float, default=50, help="of the icon")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    if args.view == "icon":
        spout = Spout.for_icon(args.angle, args.pitch)
    else:
        spout = Spout.facing(args.view)
    simulation = Simulation(spout)
    for frame in args.frames:
        for layer, picture in simulation.draw(frame).items():
            picture.save(args.out / f"{args.view}-{layer}-{frame:02d}.png")


if __name__ == "__main__":
    main()
