"""Text demo of Phase 1: deal a board and list the legal moves."""

from mahjong.board import Board


def main() -> None:
    """Deal a board and print its free tiles and matching pairs."""
    board = Board.deal()
    free = board.free_positions()
    print(f"Tiles on board: {len(board.tiles)}")
    print(f"Free tiles ({len(free)}):")
    for pos in free:
        print(f"  {board.tiles[pos].code:3} at {tuple(pos)}")
    print("Legal pairs:")
    for a, b in board.legal_pairs():
        print(f"  {board.tiles[a].code} {tuple(a)} + "
              f"{board.tiles[b].code} {tuple(b)}")


if __name__ == "__main__":
    main()
