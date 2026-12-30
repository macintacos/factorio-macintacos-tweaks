"""Draws the small icons and the color square in the window of the level gauge."""

import argparse
from collections.abc import Callable
from pathlib import Path
from typing import Final

from PIL import Image, ImageDraw

SIZE: Final = 32
FINE: Final = 8  # drawn this much larger, then scaled down


def at(*points: float) -> list[float]:
    """Coordinates in the large drawing for pixels of the icon."""
    return [value * FINE for value in points]


def up(pen: ImageDraw.ImageDraw) -> None:
    """A triangle that points up."""
    pen.polygon(at(16, 6, 29, 24, 3, 24), fill=255)


def down(pen: ImageDraw.ImageDraw) -> None:
    """A triangle that points down."""
    pen.polygon(at(16, 26, 29, 8, 3, 8), fill=255)


def plus(pen: ImageDraw.ImageDraw) -> None:
    """As tall as a capital letter, with a little room before the text that follows."""
    pen.rectangle(at(4, 14.75, 20, 17.25), fill=255)
    pen.rectangle(at(10.75, 8, 13.25, 24), fill=255)


def icon(draw: Callable[[ImageDraw.ImageDraw], None]) -> Image.Image:
    """An icon in black, like those on the game's own small buttons."""
    mask = Image.new("L", (SIZE * FINE, SIZE * FINE), 0)
    draw(ImageDraw.Draw(mask))
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    image.putalpha(mask.resize((SIZE, SIZE), Image.LANCZOS))
    return image


def color_square() -> Image.Image:
    """A white square for the game to tint.

    It is the same on all four sides, unlike the game's own progress bar.
    """
    image = Image.new("RGBA", (17, 17), (255, 255, 255, 255))
    pen = ImageDraw.Draw(image)
    pen.rectangle((0, 0, 16, 16), outline=(150, 150, 150, 255))
    pen.rectangle((1, 1, 15, 15), outline=(215, 215, 215, 255))
    for corner in ((0, 0), (16, 0), (0, 16), (16, 16)):
        image.putpixel(corner, (150, 150, 150, 90))
    return image


def main() -> None:
    """Draws all of them."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mods", type=Path, help="the folder of the mods")
    graphics = parser.parse_args().mods / "mac-level-gauge" / "graphics"
    images = {
        "up": icon(up),
        "down": icon(down),
        "add": icon(plus),
        "color": color_square(),
    }
    for name, image in images.items():
        image.save(graphics / f"window-{name}.png", optimize=True)


if __name__ == "__main__":
    main()
