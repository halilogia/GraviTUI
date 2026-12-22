"""Hucre izgarasi: Cell, Buffer ve Unicode genislik hesabi."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
import unicodedata

from .style import Style, DEFAULT_STYLE, Color
from ..layout.rect import Rect


def char_width(ch: str) -> int:
    """Tek Unicode karakterin terminal sutun genisligini dondurur (0, 1 veya 2)."""
    if not ch:
        return 0
    if len(ch) > 1:
        return sum(char_width(c) for c in ch)
    if " " <= ch <= "~":
        return 1
    if (unicodedata.combining(ch)
            or unicodedata.category(ch) in ("Cc", "Cf", "Mn", "Me")
            or ch in ("\ufe0f", "\ufe0e")):
        return 0
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 2
    return 1


def str_width(text: str) -> int:
    """Metnin toplam terminal sutun genisligini dondurur."""
    return sum(char_width(ch) for ch in text)


@dataclass(frozen=True)
class Cell:
    char: str = " "
    fg: Optional[Color] = None
    bg: Optional[Color] = None
    style: Style = DEFAULT_STYLE

    def full_style(self) -> Style:
        return Style(self.fg or self.style.fg, self.bg or self.style.bg,
                     self.style.bold, self.style.dim, self.style.italic, self.style.underline)


BLANK = Cell()


class Buffer:
    def __init__(self, width: int, height: int):
        self.width = max(0, width)
        self.height = max(0, height)
        self.cells = [[BLANK] * self.width for _ in range(self.height)]

    @property
    def area(self) -> Rect:
        return Rect(0, 0, self.width, self.height)

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def get(self, x: int, y: int) -> Cell:
        return self.cells[y][x] if self.in_bounds(x, y) else BLANK

    def _break_wide_at(self, x: int, y: int) -> None:
        """Hucre bir genis karakterin parcasiysa es hucresini bosluga cevirir."""
        if not self.in_bounds(x, y):
            return
        cell = self.cells[y][x]
        if cell.char == "":
            if x > 0 and char_width(self.cells[y][x - 1].char) == 2:
                self.cells[y][x - 1] = BLANK
        elif char_width(cell.char) == 2:
            if x + 1 < self.width and self.cells[y][x + 1].char == "":
                self.cells[y][x + 1] = BLANK

    def set_cell(self, x: int, y: int, cell: Cell, clip: Optional[Rect] = None) -> None:
        if not self.in_bounds(x, y):
            return
        if clip is not None and not clip.contains(x, y):
            return
        w = char_width(cell.char) if cell.char else 0
        if w == 2 and (x + 1 >= self.width or (clip is not None and not clip.contains(x + 1, y))):
            return
        self._break_wide_at(x, y)
        if w == 2:
            self._break_wide_at(x + 1, y)
        self.cells[y][x] = cell
        if w == 2:
            self.cells[y][x + 1] = Cell("", cell.fg, cell.bg, cell.style)

    def set_char(self, x: int, y: int, ch: str, style: Style = DEFAULT_STYLE,
                 clip: Optional[Rect] = None) -> None:
        self.set_cell(x, y, Cell(ch, style.fg, style.bg, style), clip)

    def put_str(self, x: int, y: int, text: str, style: Style = DEFAULT_STYLE,
                clip: Optional[Rect] = None) -> int:
        """Metni yazar; genis ve sifir-genislikli karakterleri isler, toplam sutunu dondurur."""
        col = 0
        for ch in text:
            w = char_width(ch)
            if w == 0:
                continue
            self.set_cell(x + col, y, Cell(ch, style.fg, style.bg, style), clip)
            col += w
        return col

    def set_string(self, x: int, y: int, text: str, style: Style = DEFAULT_STYLE,
                   clip: Optional[Rect] = None) -> int:
        """set_string alias (put_str uyumlulugu)."""
        return self.put_str(x, y, text, style, clip)

    def set_style(self, area: Rect, style: Style) -> None:
        """Alandaki tum hucrelere stil bindirir (karakter korunur)."""
        r = area.intersect(self.area)
        for y in range(r.y, r.bottom):
            for x in range(r.x, r.right):
                c = self.cells[y][x]
                merged = c.full_style().patch(style)
                self.cells[y][x] = Cell(c.char, merged.fg, merged.bg, merged)

    def fill(self, area: Rect, ch: str = " ", style: Style = DEFAULT_STYLE) -> None:
        r = area.intersect(self.area)
        cell = Cell(ch, style.fg, style.bg, style)
        for y in range(r.y, r.bottom):
            row = self.cells[y]
            for x in range(r.x, r.right):
                row[x] = cell

    def clear(self) -> None:
        self.cells = [[BLANK] * self.width for _ in range(self.height)]

    def resize(self, width: int, height: int) -> None:
        self.width, self.height = max(0, width), max(0, height)
        self.clear()

    def to_lines(self) -> list:
        return ["".join(c.char for c in row) for row in self.cells]

    def copy(self) -> "Buffer":
        b = Buffer(self.width, self.height)
        b.cells = [row[:] for row in self.cells]
        return b
