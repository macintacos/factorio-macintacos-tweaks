"""Packs the rendered frames of the level gauge into its sprite sheets.

Also animates its lights, and builds its icon and sprites.lua.
"""

import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from mac_tweaks_art.grade import grade, halve
from mac_tweaks_art.layout import DIRECTIONS, FRAMES, SPRITE_PIXELS
from mac_tweaks_art.sheets import (
    Array,
    SheetWriter,
    additive,
    alpha,
    black,
    bright,
    burnt,
    contact_shade,
    grid,
    icon,
    light_of,
    open_picture,
    picture,
    pixels,
    recolored,
    shadow,
    square,
)


def twinkle(column: int, frame: int) -> float:
    """Brightness of a light that is steady but for a little flicker."""
    t = frame / FRAMES
    return (
        0.87
        + 0.09 * math.sin(2 * math.pi * (t + column * 0.37))
        + 0.04 * math.sin(4 * math.pi * (t + column * 0.61))
    )


def arrow(column: int, frame: int) -> float:
    """Brightness of a light while the level changes.

    An arrow head moves on by one row every four frames and drags a tail behind it.
    """
    behind = (frame // 4 - abs(column - 2)) % 8
    return {0: 1.0, 1: 0.74, 2: 0.56}.get(behind, 0.42)


def lights(row: Image.Image, direction: str) -> list[Image.Image]:
    """One row of the display with one to five lights on, twinkling and as arrows."""
    x, y = grid()
    across = x if direction == "north" else -y
    light = light_of(row)
    light = light / light.max() * 250

    # tell the five lights apart, and give each a glow
    lit = across[light > 125]
    middle = (lit.min() + lit.max()) / 2
    column = np.clip(np.round((across - middle) * SPRITE_PIXELS / 8) + 2, 0, 4).astype(
        int
    )
    lamps = [np.where(column == j, light, 0) for j in range(5)]
    lamps = [
        a + 0.30 * gaussian_filter(a, 2.4) + 0.10 * gaussian_filter(a, 7.0) for a in lamps
    ]
    return [
        additive(sum(lamps[j] * brightness(j, f) for j in range(count)))
        for brightness in (twinkle, arrow)
        for count in range(1, 6)
        for f in range(FRAMES)
    ]


def steady_lamp(light: Array) -> list[Image.Image]:
    """The warning lamp, breathing."""
    glow = gaussian_filter(light, 6.0)
    frames = []
    for f in range(FRAMES):
        breath = math.sin(2 * math.pi * f / FRAMES)
        frames.append(
            additive(light * (0.86 + 0.10 * breath) + 0.7 * glow * (1 + 0.12 * breath))
        )
    return frames


def turning_lamp(light: Array) -> list[Image.Image]:
    """The warning lamp with a mirror that goes round in it."""
    x, _ = grid()
    dx = x - x[light > 0.45 * light.max()].mean()
    glow = gaussian_filter(light, 6.0)
    frames = []
    for f in range(FRAMES):
        a = 2 * math.pi * (f / FRAMES)
        front = 0.5 + 0.5 * math.cos(a)
        beam = np.exp(-(((dx - 0.12 * math.sin(a)) / 0.075) ** 2))
        mirror = 0.30 + 1.05 * front**1.5 * beam + 0.18 * front
        frames.append(additive(light * mirror + glow * (0.25 + 1.5 * front**2)))
    return frames


def pack_direction(sheets: SheetWriter, frames: Path, name: str) -> None:
    """Packs what looks different in every direction."""

    def rendered(layer: str) -> Image.Image:
        return open_picture(frames / f"{name}-{layer}.png")

    cast = alpha(halve(rendered("shadow"))) / 255
    contact = contact_shade(halve(rendered("contact")))
    sheets.save(f"{name}-body", [grade(rendered("body"))])
    sheets.save(f"{name}-shadow", [shadow(cast, contact)])
    sheets.save(f"{name}-tag", [grade(rendered("tag"))])

    bulb = light_of(halve(rendered("bulblit")))
    for layer, images in (("lamp", steady_lamp(bulb)), ("alarm", turning_lamp(bulb))):
        sheets.save(f"{name}-{layer}", images, bright(images, 7))


def pack_display(sheets: SheetWriter, frames: Path, name: str) -> None:
    """Packs what looks the same turned by 180 degrees."""
    sheets.save(f"{name}-slider", [grade(open_picture(frames / f"{name}-slider.png"))])
    images = lights(halve(open_picture(frames / f"{name}-rowlit.png")), name)
    sheets.save(f"{name}-pixels", images, bright(images, 7))


def wreck(frames: Path, direction: str) -> Image.Image:
    """The wreck on its shadow, as corpses draw none of their own."""
    contact = contact_shade(halve(open_picture(frames / f"{direction}-contact.png")))
    base = black(contact * 150)
    base.alpha_composite(burnt(grade(open_picture(frames / f"{direction}-main.png"))))
    return base


def portrait(frames: Path) -> Image.Image:
    """The gauge lit in green, for the icon."""
    body = open_picture(frames / "north-body.png")
    lit = light_of(halve(open_picture(frames / "north-iconlit.png")))
    glow = np.clip(lit - light_of(halve(body)), 0, 255)
    glow = glow + 0.35 * gaussian_filter(glow, 4.0)
    a = pixels(recolored(grade(body), 1.12, 1.10)).copy()
    a[..., :3] += glow[..., None] * np.array((0.16, 1.12, 0.24), dtype=np.float32)
    image = picture(a)

    y, x = np.where(alpha(image) > 90)
    side = max(np.ptp(x), np.ptp(y)) * 1.03
    return square(image, ((x.min() + x.max()) / 2, (y.min() + y.max()) / 2), side)


def main() -> None:
    """Packs everything."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path, help="what gauge.py rendered")
    parser.add_argument("mods", type=Path, help="the folder of the mods")
    args = parser.parse_args()

    mod = args.mods / "mac-level-gauge"
    sheets = SheetWriter(mod / "graphics")
    for direction in DIRECTIONS:
        pack_direction(sheets, args.frames, direction)
    for direction in ("north", "east"):
        pack_display(sheets, args.frames, direction)
    wrecks = [wreck(args.frames / "rem", direction) for direction in DIRECTIONS]
    sheets.save("remnants", wrecks, line=1)
    sheets.write_lua(
        mod / "prototypes" / "sprites.lua", "art/src/mac_tweaks_art/pack_gauge.py"
    )

    image = icon(portrait(args.frames / "icon"), (1.05, 1.10, 1.15, 1.15))
    image.save(mod / "graphics" / "icon.png", optimize=True)


if __name__ == "__main__":
    main()
