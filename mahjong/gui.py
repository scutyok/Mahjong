"""Tkinter user interface."""

import tkinter as tk
from tkinter import font as tkfont

from .board import Board
from .layout import Position
from .tiles import Suit, Tile

HALF_W, HALF_H, DEPTH = 24, 32, 5
SUIT_NAMES = {Suit.DOTS: "DOTS", Suit.BAMBOO: "BAMBOO",
              Suit.CHARACTERS: "CHARACTERS", Suit.FLOWER: "FLOWER",
              Suit.SEASON: "SEASON"}
FELT = "#14553f"
GOLD = "#d7b45a"
PALE_GOLD = "#f5dda0"
INK = "#25372f"


def label(tile: Tile) -> str:
    """Return the text printed on a tile face."""
    if tile.suit is Suit.WIND:
        return ("East", "South", "West", "North")[tile.rank - 1]
    if tile.suit is Suit.DRAGON:
        return ("Red", "Green", "White")[tile.rank - 1] + " Dragon"
    return f"{tile.rank} {SUIT_NAMES[tile.suit].title()}"


def _blend(top: str, bottom: str, amount: float) -> str:
    """Interpolate between two hexadecimal colors."""
    start = tuple(int(top[i:i + 2], 16) for i in (1, 3, 5))
    end = tuple(int(bottom[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(
        f"{round(a + (b - a) * amount):02x}" for a, b in zip(start, end)
    )


class App:
    """Main window showing a layered, clickable board."""

    def __init__(self, root: tk.Tk) -> None:
        """Build the widgets and draw a new board."""
        self.root = root
        root.title("Mahjong Solitaire — Imperial Table")
        root.geometry("1100x760")
        root.minsize(700, 520)
        root.configure(bg="#172d37")
        self.canvas = tk.Canvas(root, bg="#172d37", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.board = Board.deal()
        self.selected: Position | None = None
        self.fullscreen = False
        self._font_cache: dict[tuple[str, int], tkfont.Font] = {}
        self.canvas.bind("<Configure>", self._on_resize)
        root.bind("<F11>", self.toggle_fullscreen)
        root.bind("<Escape>", self.exit_fullscreen)
        self.draw()

    def _on_resize(self, _event: tk.Event) -> None:
        self.draw()

    def draw(self) -> None:
        """Redraw the interface and board to fit the current window."""
        self.canvas.delete("all")
        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)
        self._draw_chrome(width, height)
        self._draw_board(width, height)

    def _draw_chrome(self, width: int, height: int) -> None:
        self.canvas.create_rectangle(0, 0, width, height, fill="#172d37",
                                     outline="")
        self._draw_gradient(0, 0, width, 86, ("#2d5966", "#183643"))
        self.canvas.create_rectangle(0, 82, width, 87, fill="#101f27",
                                     outline="")
        self.canvas.create_line(0, 82, width, 82, fill=GOLD, width=2)

        self.canvas.create_rectangle(18, 15, 72, 69, fill="#10242d",
                                     outline=GOLD, width=2)
        self.canvas.create_rectangle(22, 19, 68, 65, fill="#d7b45a",
                                     outline="#f6e3aa", width=2)
        self.canvas.create_rectangle(27, 24, 63, 60, fill="#f7f0d9",
                                     outline="#93783d", width=2)
        self.canvas.create_oval(36, 33, 54, 51, fill="#176149",
                                outline="#b63830", width=3)
        self.canvas.create_text(45, 42, text="萬", fill="#f5dda0",
                                font=("Arial", 12, "bold"))
        self.canvas.create_text(86, 28, anchor="w", text="MAHJONG SOLITAIRE",
                                fill="#fff3d0", font=("Georgia", 19, "bold"))
        self.canvas.create_text(87, 54, anchor="w",
                                text="THE IMPERIAL TURTLE  •  CLASSIC TABLE",
                                fill="#d2c7a8", font=("Arial", 9, "bold"))

        button_width = 142
        button_x = width - button_width - 20
        self._draw_button(button_x, 23, button_x + button_width, 62,
                          "WINDOWED" if self.fullscreen else "FULL SCREEN",
                          "fullscreen")
        self.canvas.create_text(button_x - 12, 42, anchor="e", text="F11",
                                fill="#b9c8c7", font=("Arial", 9, "bold"))

        footer_top = height - 38
        self.canvas.create_rectangle(0, footer_top, width, height,
                                     fill="#10252d", outline="")
        self.canvas.create_line(0, footer_top, width, footer_top,
                                fill=GOLD, width=1)
        remaining = len(self.board.tiles)
        free = len(self.board.free_positions())
        status = (f" TILES REMAINING  {remaining:03d}     "
                  f"OPEN TILES  {free:02d}     "
                  "SELECT A FREE TILE  •  F11 FULL SCREEN  •  ESC TO RESTORE")
        self.canvas.create_text(18, footer_top + 19, anchor="w", text=status,
                                fill="#d9d1b9", font=("Arial", 9, "bold"))
        self.canvas.create_text(width - 18, footer_top + 19, anchor="e",
                                text="IMPERIAL EDITION  /  2005",
                                fill="#a8b9b3", font=("Arial", 8, "bold"))

    def _draw_gradient(self, left: int, top: int, right: int, bottom: int,
                       colors: tuple[str, str]) -> None:
        first = tuple(int(colors[0][i:i + 2], 16) for i in (1, 3, 5))
        last = tuple(int(colors[1][i:i + 2], 16) for i in (1, 3, 5))
        height = max(bottom - top, 1)
        for y in range(top, bottom):
            amount = (y - top) / height
            color = "#" + "".join(
                f"{round(a + (b - a) * amount):02x}"
                for a, b in zip(first, last)
            )
            self.canvas.create_line(left, y, right, y, fill=color)

    def _draw_button(self, left: int, top: int, right: int, bottom: int,
                     text: str, tag: str) -> None:
        self.canvas.create_rectangle(left + 2, top + 3, right + 2, bottom + 3,
                                     fill="#101d22", outline="", tags=tag)
        self.canvas.create_rectangle(left, top, right, bottom, fill="#a18442",
                                     outline="#f2dc9d", width=2, tags=tag)
        self.canvas.create_rectangle(left + 4, top + 4, right - 4, bottom - 4,
                                     fill="#385b5b", outline="#1c3639",
                                     width=1, tags=tag)
        self.canvas.create_line(left + 7, top + 6, right - 7, top + 6,
                                fill="#789087", width=1, tags=tag)
        self.canvas.create_text((left + right) / 2, (top + bottom) / 2,
                                text=text, fill="#fff3d0",
                                font=("Arial", 9, "bold"), tags=tag)
        self.canvas.tag_bind(tag, "<Button-1>", self.toggle_fullscreen)
        self.canvas.tag_bind(tag, "<Enter>",
                             lambda _event: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>",
                             lambda _event: self.canvas.configure(cursor=""))

    def _draw_board(self, width: int, height: int) -> None:
        left, top = 18, 96
        right, bottom = width - 18, height - 48
        self.canvas.create_rectangle(left + 4, top + 5, right + 4, bottom + 5,
                                     fill="#0c1d22", outline="")
        self.canvas.create_rectangle(left, top, right, bottom, fill="#8b713d",
                                     outline="#ead28d", width=2)
        self.canvas.create_rectangle(left + 5, top + 5, right - 5, bottom - 5,
                                     fill="#102c31", outline="#433e2c", width=2)
        felt_left, felt_top = left + 12, top + 12
        felt_right, felt_bottom = right - 12, bottom - 12
        self.canvas.create_rectangle(felt_left, felt_top, felt_right, felt_bottom,
                                     fill=FELT, outline="#d4b45f", width=2)
        for y in range(felt_top + 7, felt_bottom, 8):
            self.canvas.create_line(felt_left + 2, y, felt_right - 2, y,
                                    fill="#195b44")
        self.canvas.create_rectangle(felt_left + 5, felt_top + 5,
                                     felt_right - 5, felt_bottom - 5,
                                     outline="#6d9b70", width=1)
        self._draw_corner_ornaments(felt_left, felt_top, felt_right, felt_bottom)

        area_width = max(felt_right - felt_left - 34, 1)
        area_height = max(felt_bottom - felt_top - 24, 1)
        scale = min(area_width / (30 * HALF_W),
                    area_height / (16 * HALF_H), 1.35)
        unit_w, unit_h = HALF_W * scale, HALF_H * scale
        depth = DEPTH * scale
        board_width, board_height = 30 * unit_w, 16 * unit_h
        origin_x = felt_left + (felt_right - felt_left - board_width) / 2
        origin_y = felt_top + (felt_bottom - felt_top - board_height) / 2
        for layer in sorted({pos.z for pos in self.board.tiles}):
            positions = sorted(
                (pos for pos in self.board.tiles if pos.z == layer),
                key=lambda pos: (pos.y, pos.x),
            )
            for pos in positions:
                self._draw_tile(pos, origin_x, origin_y, unit_w, unit_h,
                                depth, scale)

    def _draw_corner_ornaments(self, left: int, top: int, right: int,
                               bottom: int) -> None:
        for x, y, dx, dy in ((left + 12, top + 12, 1, 1),
                             (right - 12, top + 12, -1, 1),
                             (left + 12, bottom - 12, 1, -1),
                             (right - 12, bottom - 12, -1, -1)):
            self.canvas.create_line(x, y, x + dx * 15, y, fill=PALE_GOLD,
                                    width=2)
            self.canvas.create_line(x, y, x, y + dy * 15, fill=PALE_GOLD,
                                    width=2)
            self.canvas.create_oval(x - 2, y - 2, x + 2, y + 2,
                                    fill=GOLD, outline="")

    def _draw_tile(self, pos: Position, origin_x: float, origin_y: float,
                   unit_w: float, unit_h: float, depth: float,
                   scale: float) -> None:
        tile = self.board.tiles[pos]
        x = origin_x + pos.x * unit_w - pos.z * depth
        y = origin_y + pos.y * unit_h - pos.z * depth
        tile_w, tile_h = 2 * unit_w, 2 * unit_h
        right, bottom = x + tile_w, y + tile_h
        free = self.board.is_free(pos)
        if pos == self.selected:
            top_shade, bottom_shade = "#fff6d8", "#dfad55"
            border, side_shade = "#a93c2e", "#9c6c32"
        elif free:
            top_shade, bottom_shade = "#fffdf3", "#dfd0aa"
            border, side_shade = "#a58a4d", "#8b7848"
        else:
            top_shade, bottom_shade = "#d7d8d0", "#999c94"
            border, side_shade = "#77766f", "#77756b"
        tag = f"t{tile.uid}"

        self.canvas.create_polygon(
            x + depth, bottom, right, bottom, right + depth, bottom + depth,
            x + depth, bottom + depth, fill="#403c2f", outline="#211f1a",
            tags=tag)
        self.canvas.create_polygon(
            right, y + depth, right + depth, y + 2 * depth,
            right + depth, bottom + depth, right, bottom,
            fill=side_shade, outline="#554a32", tags=tag)
        self.canvas.create_rectangle(x + 2, y + 3, right + 2, bottom + 3,
                                     fill="#3f392c", outline="", tags=tag)
        self.canvas.create_rectangle(x, y, right, bottom, fill=top_shade,
                                     outline="", tags=tag)
        for band in range(9):
            band_top = y + tile_h * band / 9
            band_bottom = y + tile_h * (band + 1) / 9
            shade = _blend(top_shade, bottom_shade, band / 8)
            self.canvas.create_rectangle(
                x + 1, band_top, right - 1, band_bottom + 1,
                fill=shade, outline="", tags=tag)
        self.canvas.create_rectangle(x, y, right, bottom, fill="",
                                     outline=border,
                                     width=max(1, round(scale)), tags=tag)
        inset = max(3, 4 * scale)
        self.canvas.create_rectangle(x + inset, y + inset, right - inset,
                                     bottom - inset, outline="#c9b982",
                                     width=1, tags=tag)
        gleam = "#fffef6" if free else "#e8e8df"
        if pos == self.selected:
            gleam = "#fff5d5"
        self.canvas.create_line(x + inset + 2, y + inset + 1,
                                right - inset - 2, y + inset + 1,
                                fill=gleam, width=max(1, round(2 * scale)),
                                tags=tag)
        self.canvas.create_line(x + inset + 1, y + inset + 2,
                                x + inset + 1, bottom - inset - 2,
                                fill=gleam, width=max(1, round(scale)),
                                tags=tag)
        self.canvas.create_line(x + inset + 2, bottom - inset - 1,
                                right - inset - 2, bottom - inset - 1,
                                fill="#88764d" if free else "#696b64",
                                width=max(1, round(scale)), tags=tag)
        self.canvas.create_line(right - inset - 1, y + inset + 2,
                                right - inset - 1, bottom - inset - 2,
                                fill="#a39469" if free else "#777970",
                                width=max(1, round(scale)), tags=tag)
        if scale >= 0.68:
            self._draw_face(tile, x, y, tile_w, tile_h, scale, free, tag)
            nail = max(1, 1.5 * scale)
            for nx, ny in ((x + 7 * scale, y + 7 * scale),
                           (right - 7 * scale, y + 7 * scale),
                           (x + 7 * scale, bottom - 7 * scale),
                           (right - 7 * scale, bottom - 7 * scale)):
                self.canvas.create_oval(nx - nail, ny - nail, nx + nail,
                                        ny + nail, fill="#b59a5e",
                                        outline="#8f7644", tags=tag)
        else:
            self.canvas.create_text(x + tile_w / 2, y + tile_h / 2,
                                    text=str(tile.rank), fill=INK,
                                    font=self._fitted_font(
                                        str(tile.rank), "Arial",
                                        max(7, round(10 * scale)),
                                        tile_w - 8),
                                    tags=tag)
        self.canvas.tag_bind(tag, "<Button-1>",
                             lambda _event, p=pos: self.click(p))
        if free:
            self.canvas.tag_bind(
                tag, "<Enter>",
                lambda _event: self.canvas.configure(cursor="hand2"))
            self.canvas.tag_bind(
                tag, "<Leave>",
                lambda _event: self.canvas.configure(cursor=""))

    def _draw_face(self, tile: Tile, x: float, y: float, tile_w: float,
                   tile_h: float, scale: float, free: bool, tag: str) -> None:
        ink = "#25372f" if free else "#58594f"
        accents = {
            Suit.DOTS: "#b44232",
            Suit.BAMBOO: "#28764a",
            Suit.CHARACTERS: "#285a8a",
            Suit.WIND: "#315c83",
            Suit.FLOWER: "#9a4e71",
            Suit.SEASON: "#82713d",
        }
        accent = (("#b44232", "#28764a", "#64665f")[tile.rank - 1]
                  if tile.suit is Suit.DRAGON else accents[tile.suit])
        mid_x = x + tile_w / 2
        text_width = max(tile_w - 12 * scale, 1)
        if tile.suit in (Suit.DOTS, Suit.BAMBOO, Suit.CHARACTERS):
            suit_name = {
                Suit.DOTS: "DOTS",
                Suit.BAMBOO: "BAMBOO",
                Suit.CHARACTERS: "CHAR.",
            }[tile.suit]
            self.canvas.create_text(
                mid_x, y + tile_h * 0.20, text=str(tile.rank), fill=accent,
                font=self._fitted_font(
                    str(tile.rank), "Georgia", max(6, round(11 * scale)),
                    text_width),
                tags=tag)
            self.canvas.create_text(
                mid_x, y + tile_h * 0.41, text=suit_name,
                fill=ink, font=self._fitted_font(
                    suit_name, "Arial", max(4, round(6 * scale)), text_width),
                tags=tag)
            self._draw_suit_emblem(tile, mid_x, y + tile_h * 0.69, scale,
                                   accent, tag)
        else:
            emblem_y = y + tile_h * 0.39
            self.canvas.create_oval(mid_x - 12 * scale,
                                    emblem_y - 12 * scale,
                                    mid_x + 12 * scale,
                                    emblem_y + 12 * scale,
                                    fill="#f2e8ce", outline=accent,
                                    width=max(1, round(scale)), tags=tag)
            if tile.suit is Suit.WIND:
                emblem = ("E", "S", "W", "N")[tile.rank - 1]
            elif tile.suit is Suit.DRAGON:
                emblem = ("中", "發", "白")[tile.rank - 1]
            elif tile.suit is Suit.FLOWER:
                emblem = "✿"
            else:
                emblem = ("春", "夏", "秋", "冬")[tile.rank - 1]
            self.canvas.create_text(
                mid_x, emblem_y, text=emblem, fill=accent,
                font=self._fitted_font(
                    emblem, "Arial", max(6, round(10 * scale)), text_width),
                tags=tag)
            face_label = label(tile).upper()
            if tile.suit is Suit.DRAGON:
                face_label = face_label.replace(" ", "\n")
            self.canvas.create_text(
                mid_x, y + tile_h * 0.76, text=face_label,
                fill=ink, font=self._fitted_font(
                    face_label, "Arial", max(4, round(6 * scale)), text_width),
                tags=tag)

    def _fitted_font(self, text: str, family: str, requested_size: int,
                     width: float) -> tkfont.Font:
        """Return the largest bold font size that keeps text inside a tile."""
        lines = text.splitlines() or [text]
        for size in range(max(requested_size, 4), 3, -1):
            key = (family, size)
            if key not in self._font_cache:
                self._font_cache[key] = tkfont.Font(
                    root=self.root, family=family, size=size, weight="bold")
            font = self._font_cache[key]
            if max(font.measure(line) for line in lines) <= width:
                return font
        key = (family, 4)
        if key not in self._font_cache:
            self._font_cache[key] = tkfont.Font(
                root=self.root, family=family, size=4, weight="bold")
        return self._font_cache[key]

    def _draw_suit_emblem(self, tile: Tile, cx: float, cy: float,
                          scale: float, color: str, tag: str) -> None:
        if tile.suit is Suit.DOTS:
            count = tile.rank
            positions = [
                (col, row) for row in range(3) for col in range(3)
            ]
            for index in range(count):
                col, row = positions[index]
                px, py = cx + (col - 1) * 6 * scale, cy + (row - 1) * 6 * scale
                radius = 1.7 * scale
                self.canvas.create_oval(px - radius, py - radius,
                                        px + radius, py + radius, fill=color,
                                        outline="#f1d998", width=1, tags=tag)
        elif tile.suit is Suit.BAMBOO:
            for index in range(min(tile.rank, 4)):
                px = cx + (index - 1.5) * 5 * scale
                self.canvas.create_line(px, cy + 7 * scale, px, cy - 7 * scale,
                                       fill=color, width=max(2, round(2 * scale)),
                                       tags=tag)
                self.canvas.create_line(px - 1.5 * scale, cy, px + 1.5 * scale,
                                       cy, fill="#e8d8aa",
                                       width=max(1, round(scale)), tags=tag)
        else:
            self.canvas.create_oval(cx - 8 * scale, cy - 8 * scale,
                                    cx + 8 * scale, cy + 8 * scale,
                                    outline=color, width=max(1, round(scale)),
                                    tags=tag)
            self.canvas.create_text(
                cx, cy, text="萬", fill=color,
                font=("Arial", max(8, round(11 * scale)), "bold"), tags=tag)

    def click(self, pos: Position) -> None:
        """Select or deselect a free tile."""
        if not self.board.is_free(pos):
            return
        self.selected = None if pos == self.selected else pos
        self.draw()

    def toggle_fullscreen(self, _event: tk.Event | None = None) -> None:
        """Toggle borderless fullscreen mode."""
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)
        self.draw()

    def exit_fullscreen(self, _event: tk.Event | None = None) -> None:
        """Return to the resizable window when Escape is pressed."""
        if self.fullscreen:
            self.fullscreen = False
            self.root.attributes("-fullscreen", False)
            self.draw()


def run() -> None:
    """Start the application."""
    root = tk.Tk()
    App(root)
    root.mainloop()
