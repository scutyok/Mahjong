"""OpenGL-backed Mahjong Solitaire interface."""

from __future__ import annotations

from collections.abc import Callable

import pyglet
from PIL import Image, ImageDraw, ImageFont
from pyglet import shapes
from pyglet.graphics import Batch, Group
from pyglet.image import AbstractImage, ImageData
from pyglet.sprite import Sprite
from pyglet.text import Label
from pyglet.window import key, mouse

from .board import Board
from .game import Game
from .layout import LAYOUTS, Position
from .tiles import Suit, Tile

HALF_W, HALF_H, DEPTH = 24, 32, 5
FACE_W, FACE_H, EDGE = 240, 320, 25
ART_W, ART_H = FACE_W + EDGE, FACE_H + EDGE
GOLD = (215, 180, 90)
PALE_GOLD = (245, 221, 160)
DARK = (23, 45, 55)
FELT = (20, 85, 63)
INK = (37, 55, 47)
SUIT_NAMES = {
    Suit.DOTS: "DOTS",
    Suit.BAMBOO: "BAMBOO",
    Suit.CHARACTERS: "CHARACTERS",
    Suit.FLOWER: "FLOWER",
    Suit.SEASON: "SEASON",
}
SUIT_COLORS = {
    Suit.DOTS: (180, 66, 50),
    Suit.BAMBOO: (40, 118, 74),
    Suit.CHARACTERS: (40, 90, 138),
    Suit.WIND: (49, 92, 131),
    Suit.FLOWER: (154, 78, 113),
    Suit.SEASON: (130, 113, 61),
}


def _blend(start: tuple[int, int, int],
           end: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return tuple(round(a + (b - a) * amount) for a, b in zip(start, end))


def tile_caption(tile: Tile) -> str:
    """Return the short title shown on a tile."""
    if tile.suit is Suit.WIND:
        return ("EAST", "SOUTH", "WEST", "NORTH")[tile.rank - 1]
    if tile.suit is Suit.DRAGON:
        return ("RED", "GREEN", "WHITE")[tile.rank - 1] + " DRAGON"
    if tile.suit is Suit.FLOWER:
        return ("PLUM", "ORCHID", "CHRYS", "BAM")[tile.rank - 1]
    if tile.suit is Suit.SEASON:
        return ("SPRING", "SUMMER", "AUTUMN", "WINTER")[tile.rank - 1]
    return f"{tile.rank} {SUIT_NAMES[tile.suit]}"


class App(pyglet.window.Window):
    """Resizable OpenGL window with map selection and animated board play."""

    def __init__(self) -> None:
        super().__init__(
            width=1100,
            height=760,
            caption="Mahjong Solitaire — Imperial Table",
            resizable=True,
            vsync=True,
        )
        self.set_minimum_size(700, 520)
        self.app_view = "menu"
        self.map_name: str | None = None
        self.board: Board | None = None
        self.game: Game | None = None
        self.layout_positions: list[Position] = []
        self.selected: Position | None = None
        self._hint_pair: tuple[Position, Position] | None = None
        self._hint_remaining = 0.0
        self._last_status_seconds = -1
        self.message = "Choose a map to begin."
        self._is_fullscreen = False
        self.hover_action: str | None = None
        self._hitboxes: list[tuple[float, float, float, float, str, str | None]] = []
        self._ui_batch = Batch()
        self._ui_objects: list[object] = []
        self._ui_needs_rebuild = True
        self._overlay_batch: Batch | None = None
        self._font_cache: dict[tuple[str, int], ImageFont.ImageFont] = {}
        self._tile_texture_cache: dict[
            tuple[Suit, int, bool, bool], AbstractImage
        ] = {}
        self._preview_cache: dict[str, AbstractImage] = {}
        self._tile_batch = Batch()
        self._tile_sprites: dict[Position, Sprite] = {}
        self._tile_rects: list[tuple[Position, float, float, float, float]] = []
        self._base_tile_rects: dict[
            Position, tuple[float, float, float, float, float, float]
        ] = {}
        self._removing: tuple[Position, Position] | None = None
        self._animation_elapsed = 0.0
        self._animation_duration = 0.28
        self._animation_factor = 1.0
        self._windowed_size = (self.width, self.height)
        pyglet.clock.schedule_interval(self.update, 1 / 60)
        self.invalid = True

    def on_resize(self, width: int, height: int) -> None:
        super().on_resize(width, height)
        if (not getattr(self, "_is_fullscreen", False)
                and width > 0 and height > 0):
            self._windowed_size = width, height
        if self.board is not None:
            self._rebuild_board_sprites()
        self._ui_needs_rebuild = True
        self.invalid = True

    def on_draw(self) -> None:
        self.clear()
        if self._ui_needs_rebuild:
            if self.app_view == "menu":
                self._draw_menu()
            else:
                self._draw_game()
            self._ui_needs_rebuild = False
        self._ui_batch.draw()
        if self.app_view == "game":
            self._tile_batch.draw()
            if self._overlay_batch is not None:
                self._overlay_batch.draw()

    def on_close(self) -> None:
        pyglet.clock.unschedule(self.update)
        super().on_close()

    def _texture(self, image: Image.Image) -> AbstractImage:
        rgba = image.convert("RGBA")
        image_data = ImageData(
            rgba.width,
            rgba.height,
            "RGBA",
            rgba.tobytes(),
            pitch=-rgba.width * 4,
        )
        return image_data.get_texture()

    def _font(self, family: str, size: int) -> ImageFont.ImageFont:
        key = family, size
        if key not in self._font_cache:
            file_name = {"Georgia": "georgiab.ttf", "Arial": "arialbd.ttf"}[family]
            try:
                self._font_cache[key] = ImageFont.truetype(file_name, size)
            except OSError:
                self._font_cache[key] = ImageFont.load_default(size=size)
        return self._font_cache[key]

    def _fit_font(self, draw: ImageDraw.ImageDraw, text: str,
                  family: str, size: int, max_width: int) -> ImageFont.ImageFont:
        lines = text.splitlines() or [text]
        for font_size in range(size, 8, -1):
            font = self._font(family, font_size)
            if max(
                draw.textbbox((0, 0), line, font=font)[2]
                - draw.textbbox((0, 0), line, font=font)[0]
                for line in lines
            ) <= max_width:
                return font
        return self._font(family, 9)

    def _draw_centered(self, draw: ImageDraw.ImageDraw, text: str,
                       center: tuple[int, int], font: ImageFont.ImageFont,
                       fill: tuple[int, int, int]) -> None:
        lines = text.splitlines() or [text]
        heights = [
            draw.textbbox((0, 0), line, font=font)[3]
            - draw.textbbox((0, 0), line, font=font)[1]
            for line in lines
        ]
        y = center[1] - sum(heights) / 2
        for line, line_height in zip(lines, heights):
            draw.text((center[0], y), line, font=font, fill=fill, anchor="mt")
            y += line_height

    def _tile_texture(self, tile: Tile, free: bool,
                      selected: bool) -> AbstractImage:
        cache_key = tile.suit, tile.rank, free, selected
        if cache_key in self._tile_texture_cache:
            return self._tile_texture_cache[cache_key]

        image = Image.new("RGBA", (ART_W, ART_H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        if selected:
            top, bottom = (255, 247, 215), (220, 164, 77)
            border, side = (169, 60, 46), (151, 103, 46)
        elif free:
            top, bottom = (255, 253, 243), (219, 205, 167)
            border, side = (163, 137, 76), (139, 120, 72)
        else:
            top, bottom = (216, 216, 207), (150, 153, 145)
            border, side = (119, 118, 111), (111, 112, 105)

        draw.rounded_rectangle(
            (7, 9, FACE_W + 8, FACE_H + 10),
            radius=13,
            fill=(20, 22, 17, 155),
        )
        draw.polygon(
            ((0, FACE_H - 2), (FACE_W, FACE_H - 2),
             (ART_W, ART_H), (EDGE, ART_H)),
            fill=(61, 54, 38, 255),
            outline=(35, 31, 23, 255),
        )
        for band in range(12):
            y1 = FACE_H * band // 12
            y2 = FACE_H * (band + 1) // 12
            shade = _blend(side, (70, 62, 44), band / 11)
            draw.polygon(
                ((FACE_W - 1, y1), (ART_W, y1 + EDGE),
                 (ART_W, y2 + EDGE), (FACE_W - 1, y2)),
                fill=(*shade, 255),
            )
        draw.rounded_rectangle(
            (0, 0, FACE_W - 1, FACE_H - 1),
            radius=13,
            fill=top,
            outline=border,
            width=5,
        )
        for band in range(1, 12):
            y1 = FACE_H * band // 12
            y2 = FACE_H * (band + 1) // 12
            shade = _blend(top, bottom, band / 11)
            draw.rectangle((5, y1, FACE_W - 5, y2), fill=shade)
        draw.rounded_rectangle(
            (8, 8, FACE_W - 9, FACE_H - 9),
            radius=9,
            outline=(201, 181, 131),
            width=2,
        )
        gloss = (255, 255, 246) if free else (232, 232, 220)
        if selected:
            gloss = (255, 246, 213)
        draw.line((17, 14, FACE_W - 17, 14), fill=gloss, width=4)
        draw.line((14, 18, 14, FACE_H - 18), fill=gloss, width=2)
        draw.line(
            (18, FACE_H - 14, FACE_W - 18, FACE_H - 14),
            fill=(117, 99, 64),
            width=2,
        )
        for x, y in ((18, 18), (FACE_W - 18, 18),
                     (18, FACE_H - 18), (FACE_W - 18, FACE_H - 18)):
            draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=GOLD)

        ink = INK if free else (54, 57, 52)
        accent = SUIT_COLORS.get(tile.suit, (180, 66, 50))
        if tile.suit is Suit.DRAGON:
            accent = ((180, 66, 50), (40, 118, 74), (100, 102, 95))[
                tile.rank - 1
            ]
        if not free:
            accent = _blend(accent, (112, 112, 105), 0.45)

        if tile.suit in (Suit.DOTS, Suit.BAMBOO, Suit.CHARACTERS):
            rank = str(tile.rank)
            self._draw_centered(
                draw, rank, (FACE_W // 2, 60),
                self._fit_font(draw, rank, "Georgia", 76, FACE_W - 42),
                accent,
            )
            suit_name = {
                Suit.DOTS: "DOTS",
                Suit.BAMBOO: "BAM",
                Suit.CHARACTERS: "CHAR",
            }[tile.suit]
            self._draw_centered(
                draw, suit_name, (FACE_W // 2, 132),
                self._fit_font(draw, suit_name, "Arial", 70, FACE_W - 34),
                ink,
            )
            self._draw_emblem(draw, tile, FACE_W // 2, 218, accent)
        else:
            if tile.suit is Suit.WIND:
                emblem = ("E", "S", "W", "N")[tile.rank - 1]
            elif tile.suit is Suit.DRAGON:
                emblem = ("R", "G", "W")[tile.rank - 1]
            elif tile.suit is Suit.FLOWER:
                emblem = "*"
            else:
                emblem = ("SPR", "SUM", "AUT", "WIN")[tile.rank - 1]
            draw.ellipse((61, 45, 179, 163), fill=(244, 235, 211),
                         outline=accent, width=6)
            self._draw_centered(
                draw, emblem, (FACE_W // 2, 104),
                self._fit_font(draw, emblem, "Georgia", 55, 100), accent,
            )
            caption = tile_caption(tile)
            if tile.suit is Suit.DRAGON:
                caption = caption.replace(" ", "\n")
            self._draw_centered(
                draw, caption, (FACE_W // 2, 222),
                self._fit_font(draw, caption, "Arial", 64, FACE_W - 28),
                ink,
            )

        self._tile_texture_cache[cache_key] = self._texture(image)
        return self._tile_texture_cache[cache_key]

    def _draw_emblem(self, draw: ImageDraw.ImageDraw, tile: Tile,
                     cx: int, cy: int, color: tuple[int, int, int]) -> None:
        if tile.suit is Suit.DOTS:
            for index in range(tile.rank):
                col, row = index % 3, index // 3
                x = cx + (col - 1) * 34
                y = cy + (row - 1) * 34
                draw.ellipse((x - 12, y - 12, x + 12, y + 12),
                             fill=color, outline=(241, 217, 152), width=3)
        elif tile.suit is Suit.BAMBOO:
            for index in range(min(tile.rank, 4)):
                x = cx + (index - 1.5) * 34
                draw.line((x, cy - 42, x, cy + 42), fill=color, width=10)
                draw.line((x - 8, cy, x + 8, cy), fill=(232, 216, 170),
                          width=4)
        else:
            draw.ellipse((cx - 45, cy - 45, cx + 45, cy + 45),
                         outline=color, width=5)
            self._draw_centered(
                draw, "C", (cx, cy), self._font("Georgia", 47), color)

    def _map_preview(self, name: str,
                     factory: Callable[[], list[Position]]) -> AbstractImage:
        if name in self._preview_cache:
            return self._preview_cache[name]
        width, height = 500, 190
        image = Image.new("RGBA", (width, height), (17, 65, 51, 255))
        draw = ImageDraw.Draw(image)
        positions = factory()
        projected = [
            (pos.x * HALF_W - pos.z * DEPTH,
             pos.y * HALF_H - pos.z * DEPTH, pos.z)
            for pos in positions
        ]
        min_x = min(x for x, _, _ in projected)
        min_y = min(y for _, y, _ in projected)
        max_x = max(x + 2 * HALF_W + DEPTH for x, _, _ in projected)
        max_y = max(y + 2 * HALF_H + DEPTH for _, y, _ in projected)
        factor = min((width - 32) / (max_x - min_x),
                     (height - 24) / (max_y - min_y), 0.65)
        origin_x = (width - (max_x - min_x) * factor) / 2 - min_x * factor
        origin_y = (height - (max_y - min_y) * factor) / 2 - min_y * factor
        draw.rectangle((4, 4, width - 5, height - 5),
                       outline=(177, 153, 94), width=2)
        for pos, (world_x, world_y, _) in zip(positions, projected):
            x = origin_x + world_x * factor
            y = origin_y + world_y * factor
            w, h = 2 * HALF_W * factor, 2 * HALF_H * factor
            draw.rectangle((x + 2, y + 2, x + w + 2, y + h + 2),
                           fill=(78, 65, 42))
            draw.rectangle((x, y, x + w, y + h),
                           fill=(244, 234, 204),
                           outline=(159, 132, 72), width=1)
        self._preview_cache[name] = self._texture(image)
        return self._preview_cache[name]

    def _draw_rect(self, batch: Batch, group: Group, x: float, top: float,
                   width: float, height: float,
                   color: tuple[int, int, int] | tuple[int, int, int, int]
                   ) -> shapes.Rectangle:
        rectangle = shapes.Rectangle(
            x, self.height - top - height, width, height,
            color=color, batch=batch, group=group,
        )
        self._ui_objects.append(rectangle)
        return rectangle

    def _draw_text(self, batch: Batch, group: Group, text: str,
                   x: float, top: float, size: int,
                   color: tuple[int, int, int] | tuple[int, int, int, int],
                   *, anchor_x: str = "center",
                   family: str = "Arial",
                   weight: str = "normal") -> Label:
        label = Label(
            text,
            x=x,
            y=self.height - top,
            anchor_x=anchor_x,
            anchor_y="center",
            font_name=family,
            font_size=size,
            weight=weight,
            color=(*color, 255) if len(color) == 3 else color,
            batch=batch,
            group=group,
        )
        self._ui_objects.append(label)
        return label

    def _reset_ui(self) -> None:
        for item in self._ui_objects:
            item.delete()
        self._ui_objects.clear()
        self._ui_batch = Batch()
        self._overlay_batch = None

    def _draw_button(self, batch: Batch, base: Group, text_group: Group,
                     label: str, x: float, top: float, width: float,
                     height: float, action: str,
                     parameter: str | None = None) -> None:
        hovered = self.hover_action == action
        self._draw_rect(batch, base, x + 2, top + 3, width, height,
                        (13, 29, 34))
        self._draw_rect(batch, base, x, top, width, height,
                        (190, 157, 76) if hovered else GOLD)
        self._draw_rect(batch, base, x + 3, top + 3, width - 6, height - 6,
                        (64, 98, 91) if hovered else (48, 80, 77))
        self._draw_rect(batch, base, x + 7, top + 5, width - 14, 2,
                        (128, 158, 142))
        self._draw_text(batch, text_group, label, x + width / 2,
                        top + height / 2, 10, (255, 243, 208),
                        weight="bold")
        self._hitboxes.append((x, top, x + width, top + height,
                               action, parameter))

    def _draw_header(self, batch: Batch, base: Group, text_group: Group,
                     *, game: bool) -> None:
        self._draw_rect(batch, base, 0, 0, self.width, self.height, DARK)
        for y in range(86):
            color = _blend((45, 89, 102), (24, 54, 67), y / 85)
            self._draw_rect(batch, base, 0, y, self.width, 1, color)
        self._draw_rect(batch, base, 0, 82, self.width, 5, (16, 31, 39))
        self._draw_rect(batch, base, 0, 82, self.width, 2, GOLD)
        self._draw_rect(batch, base, 18, 15, 54, 54, GOLD)
        self._draw_rect(batch, base, 22, 19, 46, 46, (247, 240, 217))
        self._draw_rect(batch, base, 28, 25, 34, 34, (23, 97, 73))
        self._draw_text(batch, text_group, "M", 45, 42, 22,
                        (245, 221, 160), family="Georgia", weight="bold")
        title = "MAHJONG" if game else "MAHJONG SOLITAIRE"
        self._draw_text(batch, text_group, title, 86, 28, 18,
                        (255, 243, 208), anchor_x="left",
                        family="Georgia", weight="bold")
        subtitle = ("THE IMPERIAL TURTLE  •  CLASSIC TABLE" if not game
                    else self.message.upper()[:30])
        self._draw_text(batch, text_group, subtitle, 87, 54, 9,
                        (210, 199, 168), anchor_x="left", weight="bold")

    def _draw_menu(self) -> None:
        self._reset_ui()
        batch = self._ui_batch
        base = Group(order=0)
        preview_group = Group(order=1)
        text_group = Group(order=2)
        objects: list[object] = []
        self._hitboxes = []
        self._draw_header(batch, base, text_group, game=False)
        self._draw_button(
            batch, base, text_group,
            "FULL SCREEN" if not self._is_fullscreen else "WINDOWED",
            self.width - 162, 23, 142, 39, "fullscreen",
        )
        title_top = 137
        objects.append(self._draw_text(
            batch, text_group, "CHOOSE YOUR MAHJONG TABLE",
            self.width / 2, title_top, 23, (255, 243, 208),
            family="Georgia", weight="bold",
        ))
        objects.append(self._draw_text(
            batch, text_group, "Three classic formations • 144 tiles each",
            self.width / 2, title_top + 34, 12, (190, 205, 188),
        ))

        margin, gap = 22, 18
        card_width = (self.width - 2 * margin - 2 * gap) / 3
        card_top = 204
        card_height = max(255, min(330, self.height - card_top - 28))
        for index, (name, factory) in enumerate(LAYOUTS.items()):
            left = margin + index * (card_width + gap)
            hovered = self.hover_action == f"map:{name}"
            fill = (37, 83, 72) if hovered else (29, 66, 60)
            objects.append(self._draw_rect(
                batch, base, left + 3, card_top + 4, card_width, card_height,
                (11, 27, 30),
            ))
            objects.append(self._draw_rect(
                batch, base, left, card_top, card_width, card_height,
                (221, 190, 112) if hovered else (145, 120, 65),
            ))
            objects.append(self._draw_rect(
                batch, base, left + 3, card_top + 3,
                card_width - 6, card_height - 6, fill,
            ))
            objects.append(self._draw_rect(
                batch, base, left + 8, card_top + 8,
                card_width - 16, 34, (35, 72, 71),
            ))
            objects.append(self._draw_text(
                batch, text_group, f"0{index + 1}  {name.upper()}",
                left + card_width / 2, card_top + 25, 12,
                (255, 240, 199), weight="bold",
            ))

            preview_top = card_top + 55
            preview_width = card_width - 24
            preview_height = min(146, card_height * 0.48)
            objects.append(self._draw_rect(
                batch, base, left + 12, preview_top, preview_width,
                preview_height, (17, 65, 51),
            ))
            preview = Sprite(
                self._map_preview(name, factory),
                batch=batch,
                group=preview_group,
            )
            preview.scale_x = preview_width / preview.width
            preview.scale_y = preview_height / preview.height
            preview.x = left + 12
            preview.y = self.height - preview_top - preview_height
            objects.append(preview)
            self._ui_objects.append(preview)
            objects.append(self._draw_text(
                batch, text_group, "144 TILES  •  SELECT TO PLAY",
                left + card_width / 2, preview_top + preview_height + 28, 9,
                (211, 202, 171), weight="bold",
            ))
            button_top = card_top + card_height - 51
            self._draw_button(
                batch, base, text_group, "PLAY THIS MAP",
                left + 16, button_top, card_width - 32, 36,
                "start", name,
            )
            self._hitboxes.append((
                left, card_top, left + card_width, card_top + card_height,
                "start", name,
            ))
    def _board_geometry(self) -> tuple[float, float, float]:
        positions = self.layout_positions
        projected = [
            (pos.x * HALF_W - pos.z * DEPTH,
             pos.y * HALF_H - pos.z * DEPTH)
            for pos in positions
        ]
        min_x = min(x for x, _ in projected)
        min_y = min(y for _, y in projected)
        max_x = max(x + 2 * HALF_W + DEPTH for x, _ in projected)
        max_y = max(y + 2 * HALF_H + DEPTH for _, y in projected)
        frame_left, frame_top = 18, 96
        frame_right, frame_bottom = self.width - 18, self.height - 48
        felt_left, felt_top = frame_left + 12, frame_top + 12
        felt_right, felt_bottom = frame_right - 12, frame_bottom - 12
        avail_width = max(felt_right - felt_left - 34, 1)
        avail_height = max(felt_bottom - felt_top - 24, 1)
        scale = min(
            avail_width / (max_x - min_x),
            avail_height / (max_y - min_y),
            1.35,
        )
        origin_x = felt_left + (felt_right - felt_left
                                - (max_x - min_x) * scale) / 2 - min_x * scale
        origin_y = felt_top + (felt_bottom - felt_top
                               - (max_y - min_y) * scale) / 2 - min_y * scale
        return origin_x, origin_y, scale

    def _rebuild_board_sprites(self) -> None:
        if self.board is None:
            return
        for sprite in self._tile_sprites.values():
            sprite.delete()
        self._tile_sprites.clear()
        self._tile_rects.clear()
        self._base_tile_rects.clear()
        self._tile_batch = Batch()
        origin_x, origin_y, scale = self._board_geometry()
        tile_w, tile_h = 2 * HALF_W * scale, 2 * HALF_H * scale
        full_w = (2 * HALF_W + DEPTH) * scale
        full_h = (2 * HALF_H + DEPTH) * scale
        factor = self._animation_factor
        for pos in sorted(self.board.tiles, key=lambda item: (
                item.z, item.y, item.x)):
            tile = self.board.tiles[pos]
            is_free = self.board.is_free(pos)
            is_selected = (
                pos == self.selected
                or (self._hint_pair is not None and pos in self._hint_pair)
            )
            texture = self._tile_texture(tile, is_free, is_selected)
            sprite = Sprite(
                texture,
                batch=self._tile_batch,
                group=Group(order=pos.z * 10000 + pos.y * 100 + pos.x),
            )
            base_x = origin_x + (pos.x * HALF_W - pos.z * DEPTH) * scale
            base_top = origin_y + (pos.y * HALF_H - pos.z * DEPTH) * scale
            base_y = self.height - base_top - full_h
            sx, sy = full_w / ART_W, full_h / ART_H
            sprite.scale_x, sprite.scale_y = sx * factor, sy * factor
            sprite.x = base_x + full_w * (1 - factor) / 2
            sprite.y = base_y + full_h * (1 - factor) / 2
            if self._removing is not None and pos in self._removing:
                sprite.opacity = max(0, round(255 * factor))
            self._tile_sprites[pos] = sprite
            self._base_tile_rects[pos] = (
                base_x, base_y, full_w, full_h, sx, sy)
            self._tile_rects.append((pos, base_x, base_top, tile_w, tile_h))

    def _draw_game(self) -> None:
        self._reset_ui()
        batch = self._ui_batch
        base = Group(order=0)
        text_group = Group(order=1)
        objects: list[object] = []
        self._hitboxes = []
        self._draw_header(batch, base, text_group, game=True)
        x = self.width - 20
        for label, button_width, action in (
            ("FULL SCREEN" if not self._is_fullscreen else "WINDOWED", 118, "fullscreen"),
            ("MAP MENU", 104, "menu"),
            ("RESHUFFLE", 116, "reshuffle"),
        ):
            x -= button_width
            self._draw_button(batch, base, text_group, label, x, 23,
                              button_width, 39, action)
            x -= 10

        frame_left, frame_top = 18, 96
        frame_right, frame_bottom = self.width - 18, self.height - 48
        objects.append(self._draw_rect(
            batch, base, frame_left + 4, frame_top + 5,
            frame_right - frame_left, frame_bottom - frame_top,
            (12, 29, 34),
        ))
        objects.append(self._draw_rect(
            batch, base, frame_left, frame_top,
            frame_right - frame_left, frame_bottom - frame_top,
            (139, 113, 61),
        ))
        objects.append(self._draw_rect(
            batch, base, frame_left + 5, frame_top + 5,
            frame_right - frame_left - 10, frame_bottom - frame_top - 10,
            (16, 44, 49),
        ))
        felt_left, felt_top = frame_left + 12, frame_top + 12
        felt_right, felt_bottom = frame_right - 12, frame_bottom - 12
        objects.append(self._draw_rect(
            batch, base, felt_left, felt_top,
            felt_right - felt_left, felt_bottom - felt_top, FELT,
        ))
        for stripe_y in range(int(felt_top + 7), int(felt_bottom), 8):
            objects.append(self._draw_rect(
                batch, base, felt_left + 2, stripe_y,
                felt_right - felt_left - 4, 1, (25, 91, 68),
            ))
        self._draw_rect(batch, base, felt_left + 5, felt_top + 5,
                        felt_right - felt_left - 10,
                        felt_bottom - felt_top - 10, FELT)
        for px, py, dx, dy in (
            (felt_left + 12, felt_top + 12, 1, 1),
            (felt_right - 12, felt_top + 12, -1, 1),
            (felt_left + 12, felt_bottom - 12, 1, -1),
            (felt_right - 12, felt_bottom - 12, -1, -1),
        ):
            self._draw_rect(batch, base, min(px, px + dx * 15), py - 1,
                            15, 2, PALE_GOLD)
            self._draw_rect(batch, base, px - 1, min(py, py + dy * 15),
                            2, 15, PALE_GOLD)

        footer_top = self.height - 38
        objects.append(self._draw_rect(
            batch, base, 0, footer_top, self.width, 38, (16, 37, 45),
        ))
        self._draw_rect(batch, base, 0, footer_top, self.width, 1, GOLD)
        score = self.game.score if self.game else 0
        combo = self.game.combo if self.game else 0
        elapsed = self.game.elapsed if self.game else 0
        pairs_left = len(self.board.tiles) // 2 if self.board else 0
        status = (f"SCORE {score:04d}   COMBO x{combo}   "
                  f"TIME {elapsed // 60:02d}:{elapsed % 60:02d}   "
                  f"PAIRS {pairs_left:02d}")
        self._draw_text(batch, text_group, status, 18, footer_top + 19, 9,
                        (217, 209, 185), anchor_x="left", weight="bold")
        self._draw_button(
            batch, base, text_group, "HINT",
            self.width - 20 - 84 - 8 - 62, footer_top + 5,
            62, 28, "hint",
        )
        self._draw_button(
            batch, base, text_group, "NEW DEAL",
            self.width - 20 - 84, footer_top + 5, 84, 28, "new_game",
        )
        if self.game is not None and self.game.state != "playing":
            self._draw_end_overlay()

    def _draw_end_overlay(self) -> None:
        if self.game is None:
            return
        batch = Batch()
        base, text = Group(order=0), Group(order=1)
        shade = shapes.Rectangle(
            0, 0, self.width, self.height,
            color=(5, 17, 19, 190), batch=batch, group=base,
        )
        self._ui_objects.append(shade)
        panel_width, panel_height = min(420, self.width - 48), 218
        left = (self.width - panel_width) / 2
        top = (self.height - panel_height) / 2
        panel_shadow = self._draw_rect(
            batch, base, left + 5, top + 6,
            panel_width, panel_height, (8, 18, 20, 230),
        )
        panel_frame = self._draw_rect(
            batch, base, left, top, panel_width, panel_height, GOLD,
        )
        panel = self._draw_rect(
            batch, base, left + 4, top + 4,
            panel_width - 8, panel_height - 8, (24, 57, 54, 255),
        )
        state = self.game.state
        title = "TABLE CLEARED" if state == "won" else "NO MOVES LEFT"
        subtitle = (
            f"FINAL SCORE  {self.game.score}   •   TIME  "
            f"{self.game.elapsed // 60:02d}:{self.game.elapsed % 60:02d}"
            if state == "won"
            else "Reshuffle the remaining tiles or start a new deal."
        )
        title_label = self._draw_text(
            batch, text, title, self.width / 2, top + 55, 22,
            (255, 239, 188), family="Georgia", weight="bold",
        )
        sub_label = self._draw_text(
            batch, text, subtitle, self.width / 2, top + 99, 11,
            (220, 215, 194),
        )
        self._draw_button(
            batch, base, text, "NEW DEAL",
            left + 24, top + 149, 106, 38, "new_game",
        )
        if state == "lost":
            self._draw_button(
                batch, base, text, "RESHUFFLE",
                left + panel_width / 2 - 62, top + 149, 124, 38,
                "reshuffle",
            )
        self._draw_button(
            batch, base, text, "MAP MENU",
            left + panel_width - 130, top + 149, 106, 38, "menu",
        )
        self._overlay_batch = batch
    def _start_map(self, name: str) -> None:
        factory = LAYOUTS[name]
        self.map_name = name
        self.layout_positions = factory()
        self.game = Game(layout=factory)
        self.board = self.game.board
        self.selected = None
        self._hint_pair = None
        self._hint_remaining = 0.0
        self._removing = None
        self._animation_elapsed = 0.0
        self._animation_factor = 1.0
        self._last_status_seconds = self.game.elapsed
        self.message = f"{name.upper()} TABLE • MATCH FREE PAIRS"
        self.app_view = "game"
        self._rebuild_board_sprites()
        self._ui_needs_rebuild = True
        self.invalid = True

    def _new_game(self) -> None:
        if self.map_name is not None and self._removing is None:
            self._start_map(self.map_name)

    def _reshuffle(self) -> None:
        if self.game is None or self._removing is not None:
            return
        try:
            self.game.reshuffle()
        except ValueError as error:
            self.message = str(error)
        else:
            self.selected = None
            self._hint_pair = None
            self._hint_remaining = 0.0
            self.message = "TILES RESHUFFLED • A MOVE IS READY"
            self._rebuild_board_sprites()
        self._ui_needs_rebuild = True
        self.invalid = True

    def _show_hint(self) -> None:
        if self.game is None or self._removing is not None:
            return
        pair = self.game.hint()
        if pair is None:
            self.message = "NO LEGAL HINT • RESHUFFLE OR START A NEW DEAL"
        else:
            self.selected = None
            self._hint_pair = pair
            self._hint_remaining = 2.5
            self.message = "HINT SHOWN • 20 POINT COST"
        self._rebuild_board_sprites()
        self._ui_needs_rebuild = True
        self.invalid = True

    def _select_tile(self, pos: Position) -> None:
        if (self.game is None or self.game.state != "playing"
                or self._removing is not None):
            return
        if not self.board.is_free(pos):
            return
        self._hint_pair = None
        self._hint_remaining = 0.0
        first = self.selected
        if first is None:
            self.selected = pos
            self.message = "CHOOSE ITS MATCHING FREE TILE"
        elif first == pos:
            self.selected = None
            self.message = "SELECTION CLEARED"
        elif self.board.tiles[first].matches(self.board.tiles[pos]):
            self.selected = None
            self._removing = (first, pos)
            self._animation_elapsed = 0.0
            self._animation_factor = 1.0
            self.message = "MATCHED • ANIMATING"
        else:
            self.selected = pos
            self.message = "NO MATCH • SELECTION MOVED"
        self._rebuild_board_sprites()
        self._ui_needs_rebuild = True
        self.invalid = True

    def update(self, delta_time: float) -> None:
        redraw = False
        if self.game is not None:
            elapsed = self.game.elapsed
            if elapsed != self._last_status_seconds:
                self._last_status_seconds = elapsed
                self._ui_needs_rebuild = True
                redraw = True

        if self._hint_pair is not None:
            self._hint_remaining -= delta_time
            if self._hint_remaining <= 0:
                self._hint_pair = None
                self._rebuild_board_sprites()
                self._ui_needs_rebuild = True
                redraw = True

        if self._removing is not None and self.game is not None:
            self._animation_elapsed += delta_time
            progress = min(
                self._animation_elapsed / self._animation_duration, 1.0)
            eased = progress * progress * (3 - 2 * progress)
            self._animation_factor = max(0.0, 1.0 - eased)
            for pos in self._removing:
                sprite = self._tile_sprites.get(pos)
                geometry = self._base_tile_rects.get(pos)
                if sprite is None or geometry is None:
                    continue
                base_x, base_y, full_w, full_h, sx, sy = geometry
                sprite.scale_x = sx * self._animation_factor
                sprite.scale_y = sy * self._animation_factor
                sprite.x = base_x + full_w * (1 - self._animation_factor) / 2
                sprite.y = base_y + full_h * (1 - self._animation_factor) / 2
                sprite.opacity = round(255 * self._animation_factor)
            if progress >= 1.0:
                pair = self._removing
                score_before = self.game.score
                self.game.match(*pair)
                self._removing = None
                self._animation_factor = 1.0
                if self.game.state == "won":
                    self.message = f"TABLE CLEARED • +{self.game.score - score_before}"
                elif self.game.state == "lost":
                    self.message = "NO MOVES • RESHUFFLE OR START A NEW DEAL"
                else:
                    self.message = (
                        f"COMBO x{self.game.combo} • "
                        f"+{self.game.score - score_before}"
                    )
                self._rebuild_board_sprites()
                self._ui_needs_rebuild = True
                redraw = True
            redraw = True

        if redraw:
            self.invalid = True

    def on_mouse_motion(self, x: int, y: int,
                        dx: int, dy: int) -> None:
        top_y = self.height - y
        previous = self.hover_action
        self.hover_action = None
        for left, top, right, bottom, action, parameter in reversed(
                self._hitboxes):
            if left <= x <= right and top <= top_y <= bottom:
                self.hover_action = (
                    f"map:{parameter}" if action == "start" and parameter
                    else action
                )
                break
        if previous != self.hover_action:
            self._ui_needs_rebuild = True
            self.invalid = True

    def on_mouse_press(self, x: int, y: int,
                       button: int, modifiers: int) -> None:
        if button != mouse.LEFT:
            return
        top_y = self.height - y
        for left, top, right, bottom, action, parameter in reversed(
                self._hitboxes):
            if left <= x <= right and top <= top_y <= bottom:
                if action == "start" and parameter:
                    self._start_map(parameter)
                elif action == "reshuffle":
                    self._reshuffle()
                elif action == "hint":
                    self._show_hint()
                elif action == "new_game":
                    self._new_game()
                elif action == "menu":
                    self._show_menu()
                elif action == "fullscreen":
                    self._toggle_fullscreen()
                return
        if self.app_view != "game" or self.board is None:
            return
        for pos, left, top, width, height in reversed(self._tile_rects):
            if left <= x <= left + width and top <= top_y <= top + height:
                self._select_tile(pos)
                return

    def on_key_press(self, symbol: int, modifiers: int) -> None:
        if symbol == key.F11:
            self._toggle_fullscreen()
        elif symbol == key.H and self.app_view == "game":
            self._show_hint()
        elif symbol == key.N and self.app_view == "game":
            self._new_game()
        elif symbol == key.ESCAPE:
            if self._is_fullscreen:
                self._toggle_fullscreen()
            elif self.app_view == "game":
                self._show_menu()
            else:
                self.close()

    def _show_menu(self) -> None:
        self.app_view = "menu"
        self.board = None
        self.game = None
        self.layout_positions = []
        self.selected = None
        self._hint_pair = None
        self._hint_remaining = 0.0
        self._removing = None
        for sprite in self._tile_sprites.values():
            sprite.delete()
        self._tile_sprites.clear()
        self._tile_rects.clear()
        self._base_tile_rects.clear()
        self._tile_batch = Batch()
        self.message = "Choose a map to begin."
        self._ui_needs_rebuild = True
        self.invalid = True

    def _toggle_fullscreen(self) -> None:
        if self._is_fullscreen:
            self.set_fullscreen(False)
            self._is_fullscreen = False
            self.set_size(*self._windowed_size)
        else:
            self._windowed_size = (self.width, self.height)
            self._is_fullscreen = True
            self.set_fullscreen(True)
        self._ui_needs_rebuild = True
        self.invalid = True


def run() -> None:
    """Start the OpenGL application."""
    App()
    pyglet.app.run()
