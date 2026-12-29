"""Scoring, combos, hints, timing, and end states for one round."""

import time
from collections.abc import Callable
from typing import Literal

from .board import Board
from .layout import Position, turtle_layout

COMBO_SECONDS, PAIR_POINTS, HINT_COST = 5, 10, 20
GameState = Literal["playing", "won", "lost"]


class Game:
    """One Mahjong Solitaire round."""

    def __init__(
        self,
        board: Board | None = None,
        layout: Callable[[], list[Position]] = turtle_layout,
    ) -> None:
        """Start a round on a solvable deal unless a board is provided."""
        self.board = board if board is not None else Board.deal_solvable(
            layout=layout)
        self.score = 0
        self.combo = 0
        self.start = time.monotonic()
        self.last_match: float | None = None
        self.end: float | None = None

    @property
    def state(self) -> GameState:
        """Return the current round state."""
        if not self.board.tiles:
            return "won"
        return "playing" if self.board.legal_pairs() else "lost"

    @property
    def elapsed(self) -> int:
        """Return elapsed whole seconds, frozen after a win or loss."""
        return int((self.end if self.end is not None else time.monotonic())
                   - self.start)

    def match(self, first: Position, second: Position) -> None:
        """Remove a valid pair and award points, including any combo bonus."""
        self.board.remove_pair(first, second)
        now = time.monotonic()
        quick = (
            self.last_match is not None
            and now - self.last_match <= COMBO_SECONDS
        )
        self.combo = self.combo + 1 if quick else 1
        self.last_match = now
        self.score += PAIR_POINTS * self.combo
        if self.state != "playing":
            self.end = now

    def reshuffle(self, seed: int | None = None) -> None:
        """Reshuffle remaining tiles and resume a round lost to a dead end."""
        self.board.reshuffle(seed)
        if self.end is not None:
            self.start += time.monotonic() - self.end
            self.end = None
        self.combo = 0
        self.last_match = None

    def hint(self) -> tuple[Position, Position] | None:
        """Return a legal pair and charge the hint cost, if possible."""
        pairs = self.board.legal_pairs()
        if not pairs:
            return None
        self.score = max(0, self.score - HINT_COST)
        self.combo = 0
        self.last_match = None
        return pairs[0]
