"""Scales rendered frames down to sprites and gives them the finish a painter would."""

from typing import Any, Final

import numpy as np
from PIL import Image

Array = Any

_LUMA: Final = (0.3, 0.59, 0.11)


def halve(image: Image.Image, factor: int = 2) -> Image.Image:
    """Scales down by a whole factor, without the color of what is transparent."""
    a = np.asarray(image.convert("RGBA"), dtype=np.float32).copy()
    a[..., :3] *= a[..., 3:] / 255
    h, w = a.shape[:2]
    a = a.reshape(h // factor, factor, w // factor, factor, 4).mean((1, 3))
    alpha = a[..., 3:]
    a[..., :3] = np.where(alpha > 0.5, a[..., :3] * 255 / np.maximum(alpha, 0.5), 0)
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype("uint8"), "RGBA")


def _luma(color: Array) -> Array:
    return color @ np.array(_LUMA, "float32")


def _blur(plane: Array, kernel: Array) -> Array:
    n = len(kernel) // 2
    for axis in (0, 1):
        padded = np.pad(plane, [(n, n) if i == axis else (0, 0) for i in (0, 1)])
        size = plane.shape[axis]
        plane = sum(
            w * np.take(padded, range(i, i + size), axis) for i, w in enumerate(kernel)
        )
    return plane


def _soften(plane: Array, alpha: Array, radius: float) -> Array:
    """Blur that ignores what lies outside the sprite."""
    reach = int(3 * radius + 1)
    kernel = np.exp(-0.5 * (np.arange(-reach, reach + 1) / radius) ** 2)
    kernel = (kernel / kernel.sum()).astype("float32")
    return _blur(plane * alpha, kernel) / np.maximum(_blur(alpha, kernel), 1e-3)


def grade(image: Image.Image) -> Image.Image:
    """Halves a frame, then pulls shapes apart, deepens creases and picks out edges."""
    a = np.asarray(halve(image), dtype=np.float32) / 255
    alpha = a[..., 3]
    color = a[..., :3]
    light = _luma(color)
    form = _soften(light, alpha, 7)
    near = _soften(light, alpha, 2.2)
    fine = _soften(light, alpha, 0.8)

    target = light + 0.30 * (near - form) + 0.35 * (light - near) + 0.75 * (light - fine)
    ratio = target / np.maximum(light, 1e-3)
    darker = light * (0.45 + 0.55 * np.exp((np.minimum(ratio, 1) - 1) / 0.55))
    target = np.where(ratio < 1, darker, target)  # never all the way to black
    target = target - 0.10 * np.clip(1 - target / 0.22, 0, 1) * target
    target = np.where(target > 0.80, 0.80 + (target - 0.80) * 0.55, target)

    color = color * (target / np.maximum(light, 1e-3))[..., None]
    grey = _luma(color)[..., None]
    color = grey + (color - grey) * 1.04
    graded = np.concatenate([color, alpha[..., None]], -1)
    return Image.fromarray((np.clip(graded, 0, 1) * 255 + 0.5).astype("uint8"), "RGBA")
