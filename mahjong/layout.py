"""Board positions on a half-tile grid.

A tile covers 2 x 2 grid units, which lets a tile sit halfway between
others, as the classic "turtle" layout requires.
"""

from typing import NamedTuple


class Position(NamedTuple):
    """Top-left corner (x, y) of a tile on layer z."""

    x: int
    y: int
    z: int


def _row(y: int, first: int, last: int, z: int) -> list[Position]:
    """Return positions for whole-tile columns first..last inclusive."""
    return [Position(2 * col, y, z) for col in range(first, last + 1)]


def turtle_layout() -> list[Position]:
    """Return the 144 positions of the turtle layout."""
    positions: list[Position] = []
    base = [(1, 12), (3, 10), (2, 11), (1, 12),
            (1, 12), (2, 11), (3, 10), (1, 12)]
    for row, (first, last) in enumerate(base):
        positions += _row(2 * row, first, last, 0)
    # The single left tile and the two right "tail" tiles.
    positions += [Position(0, 7, 0), Position(26, 7, 0), Position(28, 7, 0)]
    # Layers 1-3 are centred squares: (layer, first, last, first row).
    for z, first, last, top in ((1, 4, 9, 1), (2, 5, 8, 2), (3, 6, 7, 3)):
        for row in range(top, top + last - first + 1):
            positions += _row(2 * row, first, last, z)
    positions.append(Position(13, 7, 4))
    return positions
