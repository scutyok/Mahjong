# Mahjong Solitaire

Requires Python 3.10+.

- Install: `python -m pip install -r requirements.txt`
- Demo: `python main.py`
- Tests: `python -m unittest`

Choose Turtle, Four Winds, or Butterfly from the map menu. Select two free
matching tiles to remove them. **Reshuffle** keeps the current layout and cleared
spaces, shuffles the remaining faces, and ensures a legal move is available
when the board geometry allows it. The card artwork and text fade together.

The OpenGL window is resizable. Use **Full Screen** or **F11** to toggle
fullscreen; **Esc** exits fullscreen or returns to the map menu.

## Phases
1. Board model, tile set and rules (done)
2. Resizable OpenGL interface and map menu (done)
3. Matching, animated removal and in-place reshuffle (done)
