"""Tile model and generation of the standard 144-tile set."""

from dataclasses import dataclass
from enum import Enum


class Suit(Enum):
    """Tile families. The value is the prefix of a tile's code."""

    DOTS = "D"
    BAMBOO = "B"
    CHARACTERS = "C"
    WIND = "W"
    DRAGON = "R"
    FLOWER = "F"
    SEASON = "S"


# Suits in which any two tiles match, whatever their rank.
BONUS_SUITS = frozenset({Suit.FLOWER, Suit.SEASON})

# suit -> (number of ranks, copies of each rank)
SET_COMPOSITION = {
    Suit.DOTS: (9, 4),
    Suit.BAMBOO: (9, 4),
    Suit.CHARACTERS: (9, 4),
    Suit.WIND: (4, 4),
    Suit.DRAGON: (3, 4),
    Suit.FLOWER: (4, 1),
    Suit.SEASON: (4, 1),
}


@dataclass(frozen=True)
class Tile:
    """One physical tile.

    Attributes:
        uid: Unique identifier within a set (0-143).
        suit: Family of the tile.
        rank: Number within the family, starting at 1.
    """

    uid: int
    suit: Suit
    rank: int

    @property
    def code(self) -> str:
        """Short face identifier, for example ``D5`` or ``W2``."""
        return f"{self.suit.value}{self.rank}"

    def matches(self, other: "Tile") -> bool:
        """Return True if the two distinct tiles form a legal pair."""
        if self.uid == other.uid or self.suit != other.suit:
            return False
        return self.suit in BONUS_SUITS or self.rank == other.rank


def create_tile_set() -> list[Tile]:
    """Return the full, unshuffled set of 144 tiles."""
    faces = [
        (suit, rank)
        for suit, (ranks, copies) in SET_COMPOSITION.items()
        for rank in range(1, ranks + 1)
        for _ in range(copies)
    ]
    return [Tile(uid, suit, rank) for uid, (suit, rank) in enumerate(faces)]
