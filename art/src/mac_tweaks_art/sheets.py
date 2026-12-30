"""What the pack scripts share: arithmetic on pictures, sprite sheets and icons."""

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from mac_tweaks_art.layout import SPRITE_PIXELS, TILES

Array = Any
Box = tuple[int, int, int, int]  # left, top, right, bottom

SIZE: Final = TILES * SPRITE_PIXELS  # of a frame, once it is scaled down

_GAME_TILE: Final = 32  # what the game takes for the pixels of a tile


def open_picture(path: Path) -> Image.Image:
    """Opens a rendered frame."""
    return Image.open(path).convert("RGBA")


def pixels(image: Image.Image) -> Array:
    """The values of a picture, from 0 to 255."""
    return np.asarray(image, dtype=np.float32)


def picture(values: Array) -> Image.Image:
    """The picture for values from 0 to 255."""
    return Image.fromarray(np.clip(values + 0.5, 0, 255).astype("uint8"), "RGBA")


def alpha(image: Image.Image) -> Array:
    """How opaque a picture is, from 0 to 255."""
    return pixels(image.getchannel("A"))


def with_alpha(image: Image.Image, values: Array) -> Image.Image:
    """The picture with another alpha."""
    changed = image.copy()
    changed.putalpha(Image.fromarray(np.clip(values, 0, 255).astype("uint8")))
    return changed


def light_of(image: Image.Image) -> Array:
    """How much light a picture gives off, from 0 to 255."""
    a = pixels(image)
    return a[..., :3].mean(-1) * a[..., 3] / 255


def additive(light: Array) -> Image.Image:
    """A picture for additive sheets, where black adds nothing."""
    grey = np.clip(light, 0, 255)
    return picture(np.dstack([grey, grey, grey, np.full(grey.shape, 255.0)]))


def grid() -> tuple[Array, Array]:
    """Tiles from the center for every pixel of a frame: to the right, and down."""
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    return (x + 0.5) / SPRITE_PIXELS - TILES / 2, (y + 0.5) / SPRITE_PIXELS - TILES / 2


def contact_shade(contact: Image.Image) -> Array:
    """How dark the ground is under a machine, from 0 to 1, without the noise."""
    return np.clip((alpha(contact) / 255 - 0.03) * 1.15, 0, 1)


def black(opacity: Array) -> Image.Image:
    """Black with an opacity from 0 to 255."""
    return picture(np.dstack([np.zeros((*opacity.shape, 3)), opacity]))


def shadow(cast: Array, contact: Array) -> Image.Image:
    """Joins the cast shadow and the contact shade, both from 0 to 1."""
    dark = np.clip(cast * 1.1, 0, 1)
    return black(255 * (1 - (1 - dark) * (1 - 0.75 * contact)))


def recolored(image: Image.Image, brightness: float, color: float) -> Image.Image:
    """Changes brightness and saturation, and leaves the alpha alone."""
    changed = ImageEnhance.Brightness(image).enhance(brightness)
    changed = ImageEnhance.Color(changed).enhance(color)
    changed.putalpha(image.getchannel("A"))
    return changed


def burnt(image: Image.Image) -> Image.Image:
    """The colors of a wreck."""
    changed = ImageEnhance.Color(image).enhance(0.72)
    changed = ImageEnhance.Brightness(changed).enhance(0.72)
    changed.putalpha(image.getchannel("A"))
    return changed


def bounds(visible: Array) -> Box:
    """The box around everything that is visible."""
    y, x = np.where(visible)
    return int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1


def opaque(images: Iterable[Image.Image]) -> Array:
    """What can be seen in any of the pictures."""
    return np.max([alpha(i) for i in images], 0) > 3


def bright(images: Iterable[Image.Image], floor: int) -> Array:
    """What adds light in any of these additive pictures."""
    return np.max([pixels(i)[..., :3].max(-1) for i in images], 0) > floor


@dataclass(frozen=True, slots=True)
class Sheet:
    """What the game needs to know about a sheet."""

    width: int
    height: int
    frame_count: int
    line_length: int
    shift: tuple[float, float]


class SheetWriter:
    """Crops frames into sheets and keeps their sizes for sprites.lua."""

    def __init__(self, folder: Path) -> None:
        """Writes sheets to a folder."""
        self._folder = folder
        self._sheets: dict[str, Sheet] = {}
        folder.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        name: str,
        frames: Sequence[Image.Image],
        visible: Array | None = None,
        *,
        line: int = 8,
    ) -> None:
        """Writes a sheet, with all its frames cropped to the same box.

        Args:
            name: Name of the sheet.
            frames: The frames, as large as a rendered one.
            visible: What to keep; what is opaque in any frame, unless given.
            line: Frames in a line.

        Raises:
            ValueError: If a frame has another size.
        """
        if any(frame.size != (SIZE, SIZE) for frame in frames):
            raise ValueError(f"{name}: render it with --px {2 * SPRITE_PIXELS}")

        left, top, right, bottom = bounds(opaque(frames) if visible is None else visible)
        left, top = max(0, left - 2), max(0, top - 2)
        right, bottom = min(SIZE, right + 2), min(SIZE, bottom + 2)
        width = right - left + (right - left) % 2
        height = bottom - top + (bottom - top) % 2
        box = (left, top, left + width, top + height)

        line = min(line, len(frames))
        sheet = Image.new("RGBA", (width * line, height * math.ceil(len(frames) / line)))
        for i, frame in enumerate(frames):
            sheet.paste(frame.crop(box), (width * (i % line), height * (i // line)))
        sheet.save(self._folder / f"{name}.png", optimize=True)

        middle = (left + width / 2, top + height / 2)
        x, y = (at / SPRITE_PIXELS - TILES / 2 for at in middle)
        self._sheets[name] = Sheet(width, height, len(frames), line, (x, y))

    def write_lua(self, path: Path, script: str) -> None:
        """Writes sprites.lua, laid out as stylua would.

        Args:
            path: The file.
            script: The script that packed the sheets, for the comment at the top.
        """
        lines = [
            f"-- Written by {script}. Sizes and shifts of the sheets in graphics/.",
            "return {",
        ]
        for name, sheet in self._sheets.items():
            x, y = sheet.shift
            lines += [
                f'  ["{name}"] = {{',
                f"    width = {sheet.width},",
                f"    height = {sheet.height},",
                f"    frame_count = {sheet.frame_count},",
                f"    line_length = {sheet.line_length},",
                f"    scale = {_GAME_TILE / SPRITE_PIXELS:g},",
                f"    shift = {{ {x:.5f}, {y:.5f} }},",
                "  },",
            ]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join([*lines, "}", ""]))


def square(image: Image.Image, center: tuple[float, float], side: float) -> Image.Image:
    """Cuts out a square."""
    (x, y), half = center, side / 2
    return image.crop((int(x - half), int(y - half), int(x + half), int(y + half)))


def icon(
    image: Image.Image, brightness: tuple[float, float, float, float]
) -> Image.Image:
    """An icon in the four sizes that the game wants, next to each other.

    Args:
        image: The icon, square and large.
        brightness: For each size from large to small; small ones read better if lighter.
    """
    mipmaps = Image.new("RGBA", (120, 64))
    x = 0
    sizes = ((64, 95), (32, 95), (16, 60), (8, 60))
    for (size, sharpen), light in zip(sizes, brightness, strict=True):
        small = image.resize((size, size), Image.LANCZOS)
        sharp = small.convert("RGB").filter(ImageFilter.UnsharpMask(0.8, sharpen, 0))
        sharp = ImageEnhance.Brightness(sharp).enhance(light)
        sharp.putalpha(small.getchannel("A"))
        mipmaps.paste(sharp, (x, 0))
        x += size
    return mipmaps
