"""Tests for score, hints, round state, and solvable deals."""

import unittest
from unittest.mock import patch

from mahjong.board import Board
from mahjong.game import Game
from mahjong.layout import LAYOUTS, Position
from mahjong.tiles import Suit, Tile, create_tile_set


class GameTests(unittest.TestCase):
    def test_match_scores_and_wins(self):
        first, second = Position(0, 0, 0), Position(4, 0, 0)
        board = Board({
            first: Tile(0, Suit.DOTS, 1),
            second: Tile(1, Suit.DOTS, 1),
        })
        with patch("mahjong.game.time.monotonic", side_effect=(10, 14)):
            game = Game(board)
            game.match(first, second)
            self.assertEqual((game.score, game.state), (10, "won"))
            self.assertEqual(game.elapsed, 4)

    def test_fast_matches_build_a_combo_and_timeout_resets_it(self):
        positions = [Position(4 * index, 0, 0) for index in range(6)]
        board = Board({
            pos: Tile(index, Suit.DOTS, 1)
            for index, pos in enumerate(positions)
        })
        clock = iter((100, 101, 104, 110))
        with patch("mahjong.game.time.monotonic", side_effect=lambda: next(clock)):
            game = Game(board)
            game.match(positions[0], positions[1])
            game.match(positions[2], positions[3])
            self.assertEqual((game.score, game.combo), (30, 2))
            game.match(positions[4], positions[5])
        self.assertEqual((game.score, game.combo), (40, 1))
        self.assertEqual(game.state, "won")

    def test_hint_costs_points_and_resets_combo(self):
        first, second = Position(0, 0, 0), Position(4, 0, 0)
        game = Game(Board({
            first: Tile(0, Suit.DOTS, 1),
            second: Tile(1, Suit.DOTS, 1),
        }))
        game.score = 35
        game.combo = 3
        game.last_match = 10
        self.assertEqual(game.hint(), (first, second))
        self.assertEqual((game.score, game.combo, game.last_match), (15, 0, None))

    def test_hint_never_scores_below_zero(self):
        first, second = Position(0, 0, 0), Position(4, 0, 0)
        game = Game(Board({
            first: Tile(0, Suit.DOTS, 1),
            second: Tile(1, Suit.DOTS, 1),
        }))
        self.assertEqual(game.hint(), (first, second))
        self.assertEqual(game.score, 0)

    def test_dead_end_can_be_reshuffled(self):
        positions = [Position(2 * index, 0, 0) for index in range(5)]
        tiles = (
            Tile(0, Suit.BAMBOO, 1),
            Tile(1, Suit.DOTS, 2),
            Tile(2, Suit.DOTS, 2),
            Tile(3, Suit.DOTS, 2),
            Tile(4, Suit.CHARACTERS, 1),
        )
        game = Game(Board(dict(zip(positions, tiles, strict=True))))
        self.assertEqual(game.state, "lost")
        game.reshuffle(seed=3)
        self.assertEqual(game.state, "playing")
        self.assertTrue(game.board.legal_pairs())

    def test_solvable_deal_contains_all_tiles_for_every_map(self):
        for layout in LAYOUTS.values():
            board = Board.deal_solvable(seed=1, layout=layout)
            self.assertEqual(len({tile.uid for tile in board.tiles.values()}), 144)
            self.assertTrue(board.legal_pairs())

    def test_solvable_deal_has_a_full_matching_clear_order(self):
        for layout in LAYOUTS.values():
            board = Board.deal_solvable(seed=2, layout=layout)
            geometry = Board(dict(zip(
                layout(), create_tile_set(), strict=True)))
            while geometry.tiles:
                free = sorted(
                    geometry.free_positions(),
                    key=lambda pos: (-pos.z, pos.y, pos.x),
                )
                self.assertGreaterEqual(len(free), 2)
                first, second = free[:2]
                self.assertTrue(board.tiles[first].matches(board.tiles[second]))
                del geometry.tiles[first]
                del geometry.tiles[second]


if __name__ == "__main__":
    unittest.main()
