"""Tests for the tile set, layout and removal rules."""

import unittest

from mahjong.board import Board
from mahjong.layout import Position, turtle_layout
from mahjong.tiles import Suit, Tile, create_tile_set


class BoardTests(unittest.TestCase):
    """Phase 1 rule checks."""

    def test_set_and_layout_have_144_unique_entries(self):
        self.assertEqual(len({t.uid for t in create_tile_set()}), 144)
        self.assertEqual(len(set(turtle_layout())), 144)

    def test_matching(self):
        self.assertTrue(Tile(0, Suit.FLOWER, 1).matches(
            Tile(1, Suit.FLOWER, 3)))
        self.assertFalse(Tile(0, Suit.DOTS, 1).matches(
            Tile(1, Suit.DOTS, 2)))

    def test_middle_and_covered_tiles_are_not_free(self):
        row = [Position(x, 0, 0) for x in (0, 2, 4)]
        board = Board({p: Tile(i, Suit.DOTS, 1) for i, p in enumerate(row)})
        self.assertEqual(board.free_positions(), [row[0], row[2]])
        board.tiles[Position(1, 0, 1)] = Tile(3, Suit.DOTS, 1)
        self.assertFalse(board.is_free(row[0]))

    def test_illegal_removal_raises(self):
        a, b = Position(0, 0, 0), Position(4, 0, 0)
        board = Board({a: Tile(0, Suit.DOTS, 1), b: Tile(1, Suit.DOTS, 2)})
        with self.assertRaises(ValueError):
            board.remove_pair(a, b)


if __name__ == "__main__":
    unittest.main()
