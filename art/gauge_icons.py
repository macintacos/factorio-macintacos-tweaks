"""Draws the small icons and the color square in the window of the level gauge. Needs Pillow only.

Usage: python3 gauge_icons.py [../graphics/gauge]
"""

import os
import sys

from PIL import Image, ImageDraw

OUT = (
    sys.argv[1]
    if len(sys.argv) > 1
    else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "graphics", "gauge"
    )
)
SIZE, FINE = 32, 8


def icon(name, draw):
    """Drawn large and scaled down, black like the icons on the game's own small buttons."""
    mask = Image.new("L", (SIZE * FINE, SIZE * FINE), 0)
    draw(ImageDraw.Draw(mask), lambda *points: [value * FINE for value in points])
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    image.putalpha(mask.resize((SIZE, SIZE), Image.LANCZOS))
    image.save(os.path.join(OUT, f"window-{name}.png"), optimize=True)


def color():
    """White, so that the game can tint it. The same on all four sides, unlike the game's own progress bar."""
    image = Image.new("RGBA", (17, 17), (255, 255, 255, 255))
    pen = ImageDraw.Draw(image)
    pen.rectangle((0, 0, 16, 16), outline=(150, 150, 150, 255))
    pen.rectangle((1, 1, 15, 15), outline=(215, 215, 215, 255))
    for x, y in ((0, 0), (16, 0), (0, 16), (16, 16)):
        image.putpixel((x, y), (150, 150, 150, 90))
    image.save(os.path.join(OUT, "window-color.png"), optimize=True)


def plus(pen, at):
    """As tall as a capital letter when it stands in a line of text, with a little room before the text."""
    pen.rectangle(at(4, 14.75, 20, 17.25), fill=255)
    pen.rectangle(at(10.75, 8, 13.25, 24), fill=255)


icon("up", lambda pen, at: pen.polygon(at(16, 6, 29, 24, 3, 24), fill=255))
icon("down", lambda pen, at: pen.polygon(at(16, 26, 29, 8, 3, 8), fill=255))
icon("add", plus)
color()
