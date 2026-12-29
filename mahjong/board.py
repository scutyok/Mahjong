"""Board state and the adjacency/removal rules."""

import random
from itertools import combinations

from .layout import Position, turtle_layout
from .tiles import Tile, create_tile_set


class Board:
    """Tiles placed on positions, with rule-checked removal."""

    def __init__(self, tiles: dict[Position, Tile]) -> None:
        """Create a board from a position-to-tile mapping."""
        self.tiles = dict(tiles)

    @classmethod
    def deal(cls, seed: int | None = None) -> "Board":
        """Shuffle a full set onto the turtle layout.

        Args:
            seed: Optional seed that makes the deal reproducible.

        Note:
            A random deal is not guaranteed to be winnable.
        """
        tiles = create_tile_set()
        random.Random(seed).shuffle(tiles)
        return cls(dict(zip(turtle_layout(), tiles, strict=True)))

    def is_covered(self, pos: Position) -> bool:
        """Return True if a tile on a higher layer overlaps pos."""
        return any(
            other.z > pos.z
            and abs(other.x - pos.x) < 2
            and abs(other.y - pos.y) < 2
            for other in self.tiles
        )

    def _is_blocked_side(self, pos: Position, dx: int) -> bool:
        """Return True if a neighbour touches pos on the side dx."""
        return any(
            Position(pos.x + dx, pos.y + dy, pos.z) in self.tiles
            for dy in (-1, 0, 1)
        )

    def is_free(self, pos: Position) -> bool:
        """Return True if the tile is uncovered and has an open side."""
        if pos not in self.tiles or self.is_covered(pos):
            return False
        return not (self._is_blocked_side(pos, -2)
                    and self._is_blocked_side(pos, 2))

    def free_positions(self) -> list[Position]:
        """Return the positions of all removable tiles."""
        return [pos for pos in self.tiles if self.is_free(pos)]

    def legal_pairs(self) -> list[tuple[Position, Position]]:
        """Return every pair of free, matching tiles."""
        return [
            (a, b)
            for a, b in combinations(self.free_positions(), 2)
            if self.tiles[a].matches(self.tiles[b])
        ]

    def remove_pair(self, first: Position, second: Position) -> None:
        """Remove two tiles if the move is legal.

        Raises:
            ValueError: If a tile is not free or the faces do not match.
        """
        if not (self.is_free(first) and self.is_free(second)):
            raise ValueError("Both tiles must be free.")
        if not self.tiles[first].matches(self.tiles[second]):
            raise ValueError("Tiles do not match.")
        del self.tiles[first]
        del self.tiles[second]
