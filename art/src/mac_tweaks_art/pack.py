"""Packs the rendered frames of the offshore outfall into its sprite sheets.

Also builds its icon, the thumbnail of the mod pack and sprites.lua.
"""

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import Final

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import binary_dilation, gaussian_filter

from mac_tweaks_art.grade import grade, halve
from mac_tweaks_art.layout import DIRECTIONS, FRAMES, SPRITE_PIXELS, TILES
from mac_tweaks_art.sheets import (
    Array,
    SheetWriter,
    additive,
    alpha,
    bounds,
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
    with_alpha,
)

# Where the machine points on the screen: to the right, and down.
AHEAD: Final = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}

RGB = tuple[float, float, float]


def shadow_on_water(frames: Path, direction: str) -> Image.Image:
    """The shadow of the machine, weaker where it falls on water."""
    x, y = grid()
    right, down = AHEAD[direction]
    ahead = x * right + y * down
    fade = 1 - 0.35 * np.clip((ahead - 0.95) / 0.5, 0, 1)
    cast = alpha(halve(open_picture(frames / f"{direction}-shadow-00.png"))) / 255
    contact = contact_shade(halve(open_picture(frames / f"{direction}-contact-00.png")))
    return shadow(cast * fade, contact * fade * fade)


def cut_to_light(frames: Sequence[Image.Image], floor: int) -> list[Image.Image]:
    """Makes everything transparent that adds less light than the floor."""
    return [with_alpha(i, np.where(bright([i], floor), 255, 0)) for i in frames]


def pack_direction(sheets: SheetWriter, frames: Path, fluid: Path, name: str) -> None:
    """Packs the sheets of one direction."""

    def rendered(layer: str, frame: int = 0) -> Image.Image:
        return open_picture(frames / f"{name}-{layer}-{frame:02d}.png")

    def simulated(layer: str) -> list[Image.Image]:
        return [Image.open(fluid / f"{name}-{layer}-{f:02d}.png") for f in range(FRAMES)]

    body = grade(rendered("body"))
    sheets.save(f"{name}-body", [body])
    sheets.save(f"{name}-shadow", [shadow_on_water(frames, name)])
    sheets.save(f"{name}-wheel", [grade(rendered("moving", f)) for f in range(FRAMES)])

    pool = [halve(rendered("fluid", f)) for f in range(FRAMES)]
    sheets.save(f"{name}-pool", pool)
    # what covers the fluid when the outfall is off
    wet = binary_dilation(np.max([alpha(i) for i in pool], 0) > 0, iterations=2)
    sheets.save(f"{name}-dry", [with_alpha(body, alpha(body) * wet)])

    gloss = [light_of(halve(rendered("gloss", f))) for f in range(FRAMES)]
    gloss = [additive(np.minimum(light * 0.9, 95)) for light in gloss]
    sheets.save(f"{name}-gloss", cut_to_light(gloss, 6))
    lamps = light_of(halve(rendered("led")))
    lamps = lamps + 0.55 * gaussian_filter(lamps, 2.2) * 2.2  # the glow around them
    sheets.save(f"{name}-lamps", cut_to_light([additive(lamps)], 3))
    lit = additive(light_of(halve(rendered("lit"))) * 0.8)
    sheets.save(f"{name}-lit", cut_to_light([lit], 3))

    jets = simulated("jet")
    if name != "south":  # the machine stands in front of its own water
        front = 1 - alpha(halve(rendered("body"))) / 255
        jets = [with_alpha(jet, alpha(jet) * front) for jet in jets]
    sheets.save(f"{name}-jet", jets)
    sheets.save(f"{name}-foam", simulated("foam"))
    shine = [additive(shine_of(jet)) for jet in jets]
    sheets.save(f"{name}-shine", cut_to_light(shine, 6))


def shine_of(jet: Image.Image) -> Array:
    """The light that the brightest streaks of the jet give off if its fluid glows."""
    a = pixels(jet)
    return np.clip((a[..., 0] / 255 - 0.60) / 0.34, 0, 1) ** 1.3 * a[..., 3] * 0.36


def reflection(frames: Path) -> Image.Image:
    """Red marks where the water darkens, one variation per direction."""
    width, height = 132, 192
    middle = TILES * 32 // 2
    box = (
        middle - width // 2,
        middle - height // 2,
        middle + width // 2,
        middle + height // 2,
    )
    sheet = Image.new("RGBA", (width * len(DIRECTIONS), height))
    for i, direction in enumerate(DIRECTIONS):
        body = halve(open_picture(frames / f"{direction}-body-00.png"), 4)
        blurred = body.getchannel("A").crop(box).filter(ImageFilter.GaussianBlur(5))
        mark = Image.new("RGBA", (width, height), (255, 0, 0, 0))
        mark.putalpha(blurred)
        sheet.paste(mark, (width * i, 0))
    return sheet


def wreck(frames: Path) -> Image.Image:
    """The wreck on its shadow, as corpses draw none of their own."""
    cast = alpha(halve(open_picture(frames / "north-shadow-00.png"))) / 255
    contact = contact_shade(halve(open_picture(frames / "north-contact-00.png")))
    base = shadow(cast, contact)
    base.putalpha(base.getchannel("A").point(lambda v: int(v * 0.55)))
    base.alpha_composite(burnt(grade(open_picture(frames / "north-main-00.png"))))
    return base


def portrait(frames: Path) -> Image.Image:
    """The machine with water in it, for the icon."""
    size = TILES * SPRITE_PIXELS * 2

    def water(name: str, low: RGB, high: RGB) -> Image.Image:
        """Colors a grey layer of fluid."""
        a = open_picture(frames / f"{name}.png").resize((size, size), Image.LANCZOS)
        a = pixels(a)
        light = np.clip((a[..., :1] / 255 - 0.24) / 0.66, 0, 1)
        color = (np.array(low) * (1 - light) + np.array(high) * light) * 255
        return picture(
            np.concatenate([color, np.clip((a[..., 3:] - 30) * 2.2, 0, 255)], -1)
        )

    def machine(name: str) -> Image.Image:
        return recolored(grade(open_picture(frames / f"{name}.png")), 1.05, 1.08)

    image = Image.new("RGBA", (size, size))
    image.alpha_composite(water("icon-foam-08", (0.12, 0.46, 0.70), (0.80, 0.96, 1)))
    image.alpha_composite(machine("north-body-00"))
    image.alpha_composite(water("north-fluid-00", (0.02, 0.26, 0.60), (0.42, 0.80, 1)))
    gloss = pixels(halve(open_picture(frames / "north-gloss-00.png")))
    gloss = picture(gloss * np.array([0.35, 0.35, 0.35, 1], dtype=np.float32))
    shiny = pixels(image).copy()
    shiny[..., :3] += light_of(gloss)[..., None]
    image = picture(shiny)
    image.alpha_composite(water("icon-jet-08", (0.03, 0.28, 0.60), (0.58, 0.88, 1)))
    image.alpha_composite(machine("north-moving-00"))

    left, top, right, bottom = bounds(alpha(image) > 90)
    side = max(right - left, bottom - top) * 1.02
    return square(image, ((left + right) / 2, (top + bottom) / 2), side)


def thumbnail(image: Image.Image) -> Image.Image:
    """The icon on a dark background, for the mod portal."""
    down = np.linspace(0, 1, 144)[:, None, None]
    top, bottom = np.array([[[74, 84, 80, 255]]]), np.array([[[26, 33, 36, 255]]])
    shade = top * (1 - down) + bottom * down
    background = picture(np.broadcast_to(shade, (144, 144, 4)))
    background.alpha_composite(image.resize((132, 132), Image.LANCZOS), (6, 6))
    return background.convert("RGB")


def main() -> None:
    """Packs everything."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path, help="what outfall.py rendered")
    parser.add_argument("fluid", type=Path, help="what fluid.py drew")
    parser.add_argument("mods", type=Path, help="the folder of the mods")
    args = parser.parse_args()

    mod = args.mods / "mac-offshore-outfall"
    graphics = mod / "graphics"
    sheets = SheetWriter(graphics)
    for direction in DIRECTIONS:
        pack_direction(sheets, args.frames, args.fluid, direction)
    reflection(args.frames).save(graphics / "reflection.png", optimize=True)
    sheets.save("remnants", [wreck(args.frames / "rem")])
    sheets.write_lua(mod / "prototypes" / "sprites.lua", "art/src/mac_tweaks_art/pack.py")

    image = portrait(args.frames / "icon")
    icon(image, (1.0, 1.06, 1.12, 1.15)).save(graphics / "icon.png", optimize=True)
    thumbnail(image).save(args.mods / "mac-tweaks" / "thumbnail.png", optimize=True)


if __name__ == "__main__":
    main()
