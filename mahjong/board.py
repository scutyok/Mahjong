"""Board state and the adjacency/removal rules."""

import random
from collections.abc import Callable
from itertools import combinations

from .layout import Position, turtle_layout
from .tiles import Tile, create_tile_set


class Board:
    """Tiles placed on positions, with rule-checked removal."""

    def __init__(self, tiles: dict[Position, Tile]) -> None:
        """Create a board from a position-to-tile mapping."""
        self.tiles = dict(tiles)

    @classmethod
    def deal(cls, seed: int | None = None,
             layout: Callable[[], list[Position]] = turtle_layout) -> "Board":
        """Shuffle a full set onto the chosen layout.

        Args:
            seed: Optional seed that makes the deal reproducible.
            layout: Factory returning the 144 positions for this board.

        Note:
            A random deal is not guaranteed to be winnable.
        """
        tiles = create_tile_set()
        positions = layout()
        if len(positions) != len(tiles) or len(set(positions)) != len(positions):
            raise ValueError("A board layout must contain 144 unique positions.")
        random.Random(seed).shuffle(tiles)
        return cls(dict(zip(positions, tiles, strict=True)))

    @classmethod
    def deal_solvable(
        cls,
        seed: int | None = None,
        layout: Callable[[], list[Position]] = turtle_layout,
    ) -> "Board":
        """Deal matching pairs in a sequence that can clear the layout."""
        rng = random.Random(seed)
        tiles = create_tile_set()
        positions = layout()
        if len(positions) != len(tiles) or len(set(positions)) != len(positions):
            raise ValueError("A board layout must contain 144 unique positions.")

        pairs = [tiles[index:index + 2] for index in range(0, len(tiles), 2)]
        rng.shuffle(pairs)
        remaining = cls(dict(zip(positions, tiles, strict=True)))
        dealt: dict[Position, Tile] = {}
        for first, second in pairs:
            free = sorted(
                remaining.free_positions(),
                key=lambda pos: (-pos.z, pos.y, pos.x),
            )
            if len(free) < 2:
                raise ValueError("This layout cannot be dealt as a solvable board.")
            for pos, tile in zip(free[:2], (first, second), strict=True):
                dealt[pos] = tile
                del remaining.tiles[pos]
        return cls(dealt)

    def reshuffle(self, seed: int | None = None) -> None:
        """Shuffle remaining faces in place and ensure a legal move exists."""
        free = self.free_positions()
        if len(free) < 2:
            raise ValueError("At least two free tiles are needed to reshuffle.")

        matches = [
            pair for pair in combinations(self.tiles.values(), 2)
            if pair[0].matches(pair[1])
        ]
        if not matches:
            raise ValueError("No matching tile pair remains to reshuffle.")

        rng = random.Random(seed)
        matching_tiles = rng.choice(matches)
        matching_positions = rng.sample(free, 2)
        reserved_uids = {tile.uid for tile in matching_tiles}
        remaining_tiles = [
            tile for tile in self.tiles.values()
            if tile.uid not in reserved_uids
        ]
        remaining_positions = [
            pos for pos in self.tiles if pos not in matching_positions
        ]
        rng.shuffle(remaining_tiles)
        rng.shuffle(remaining_positions)

        shuffled = dict(zip(matching_positions, matching_tiles, strict=True))
        shuffled.update(zip(remaining_positions, remaining_tiles, strict=True))
        self.tiles = shuffled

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
