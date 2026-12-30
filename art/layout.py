"""What the models, the fluid simulation and the pack scripts agree on.

Lengths are in tiles. In a model, +Y points into the water (or to the full end of the
gauge) and +Z is up.
"""

import math
from dataclasses import dataclass
from typing import Final

TILES: Final = 7  # the width and height of a rendered frame
SPRITE_PIXELS: Final = 64  # a tile in a finished sprite
FRAMES: Final = 32  # in every looping animation
ROOT2: Final = math.sqrt(2)

DIRECTIONS: Final = ("north", "east", "south", "west")


def turn_of(direction: str) -> float:
    """Degrees that a model turns counterclockwise to face a direction."""
    return -90 * DIRECTIONS.index(direction) % 360


@dataclass(frozen=True, slots=True)
class View:
    """How a model is stretched, to undo how the camera shortens what lies on the ground.

    The game looks down at 45 degrees and yet draws tiles as squares, so whatever runs up
    the screen is built longer by the square root of two.

    Attributes:
        direction: Where the model faces.
        angled: Whether it is seen at an angle of its own, as an icon is.
    """

    direction: str
    angled: bool = False

    @property
    def upright(self) -> bool:
        """Whether the model runs up the screen."""
        return self.direction in ("north", "south") and not self.angled

    @property
    def lying(self) -> bool:
        """Whether the model runs across the screen."""
        return not self.upright and not self.angled

    @property
    def along(self) -> float:
        """Stretch along the model's Y axis."""
        if self.angled:
            return 1.12
        return ROOT2 if self.upright else 1.0

    @property
    def across(self) -> float:
        """Stretch along the model's X axis."""
        if self.angled:
            return 1.12
        return 1.0 if self.upright else ROOT2


def parse_frames(text: str) -> list[int]:
    """Reads a `--frames` argument: `all`, or numbers with commas between them."""
    return list(range(FRAMES)) if text == "all" else [int(f) for f in text.split(",")]
