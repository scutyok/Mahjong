# Mahjong Solitaire

Requires Python 3.10+.

- Install: `python -m pip install -r requirements.txt`
- Demo: `python main.py`
- Tests: `python -m unittest`

Choose Turtle, Four Winds, or Butterfly from the map menu. Select two free
matching tiles to remove them. **Reshuffle** keeps the current layout and cleared
spaces, shuffles the remaining faces, and ensures a legal move is available
when the board geometry allows it. The card artwork and text fade together.

Each map uses a deal with a complete matching clear sequence. Matches score
points, quick consecutive matches build a combo, and **Hint** highlights a
legal pair for a 20-point cost. The status bar tracks score, combo, elapsed
time, and pairs remaining. A completed or stuck table shows its win/loss panel;
from a dead end you can reshuffle or start a new deal.

The OpenGL window is resizable. Use **Full Screen** or **F11** to toggle
fullscreen; **Esc** exits fullscreen or returns to the map menu. **H** shows a
hint and **N** starts a new deal.

## Phases
1. Board model, tile set and rules (done)
2. Resizable OpenGL interface and map menu (done)
3. Matching, animated removal and in-place reshuffle (done)
4. Solvable deals, score, combos, timer, hints and win/loss (done)
