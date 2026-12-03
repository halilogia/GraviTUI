"""TextInput, TextInputState ve Scrollbar widget'lari."""
from __future__ import annotations

from typing import Optional, Tuple
import unicodedata

from ..core.buffer import Buffer
from ..core.style import Style, DEFAULT_STYLE, Color
from ..layout.rect import Rect
from .base import Widget
from .block import Block


def _ch_w(ch: str) -> int:
    if unicodedata.combining(ch) or ch == "\ufe0f" or ord(ch) < 32:
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def _span_w(text: str) -> int:
    return sum(_ch_w(c) for c in text)


def _slice_width(text: str, width: int) -> str:
    """Genisligi `width` sutunu asmayan en uzun oneki dondurur."""
    out, used = [], 0
    for ch in text:
        cw = _ch_w(ch)
        if cw > 0 and used + cw > width:
            break
        out.append(ch)
        used += cw
    return "".join(out)


def _cursor_style(base: Style, cursor: Style) -> Style:
    return Style(cursor.fg or base.fg, cursor.bg or base.bg,
                 cursor.bold, cursor.dim, cursor.italic, cursor.underline)


class TextInputState:
    """Tek satirlik metin giris durumu: metin, imlec konumu ve odak."""

    def __init__(self, text: str = "", cursor: int = 0, focused: bool = True, offset: int = 0):
        self.text = text
        self.cursor = max(0, min(len(text), cursor))
        self.focused = focused
        self.offset = max(0, offset)

    def insert(self, ch: str) -> None:
        if not ch:
            return
        self.cursor = max(0, min(len(self.text), self.cursor))
        self.text = self.text[:self.cursor] + ch + self.text[self.cursor:]
        self.cursor += len(ch)

    def clear(self) -> None:
        self.text = ""
        self.cursor = 0
        self.offset = 0

    def handle_key(self, key: str) -> bool:
        """Klavye olayini isler; taninan tus ise True dondurur."""
        if not self.focused:
            return False
        self.cursor = max(0, min(len(self.text), self.cursor))
        if key == "left":
            self.cursor = max(0, self.cursor - 1)
        elif key == "right":
            self.cursor = min(len(self.text), self.cursor + 1)
        elif key == "home":
            self.cursor = 0
        elif key == "end":
            self.cursor = len(self.text)
        elif key == "backspace":
            if self.cursor > 0:
                self.text = self.text[:self.cursor - 1] + self.text[self.cursor:]
                self.cursor -= 1
        elif key == "delete":
            if self.cursor < len(self.text):
                self.text = self.text[:self.cursor] + self.text[self.cursor + 1:]
        elif key == "space":
            self.insert(" ")
        elif len(key) == 1 and ord(key) >= 32:
            self.insert(key)
        else:
            return False
        return True


class TextInput(Widget):
    """Yatay kaydirmali tek satirlik metin giris alani."""

    def __init__(self, state: TextInputState, placeholder: str = "",
                 block: Optional[Block] = None, style: Style = DEFAULT_STYLE,
                 cursor_style: Style = Style(fg=Color(10, 8, 22), bg=Color(255, 215, 80), bold=True),
                 placeholder_style: Style = Style(fg=Color(130, 125, 160), dim=True)):
        self.state = state
        self.placeholder = placeholder
        self.block = block
        self.style = style
        self.cursor_style = cursor_style
        self.placeholder_style = placeholder_style

    def _fit_offset(self, width: int) -> int:
        text = self.state.text
        cursor = max(0, min(len(text), self.state.cursor))
        self.state.cursor = cursor
        off = max(0, min(self.state.offset, len(text)))
        if cursor < off:
            off = cursor
        cur_w = _ch_w(text[cursor]) if cursor < len(text) else 1
        while off < cursor and _span_w(text[off:cursor]) + cur_w > width:
            off += 1
        tail_pad = 1 if cursor == len(text) else 0
        while off > 0 and _span_w(text[off - 1:]) + tail_pad <= width:
            off -= 1
        self.state.offset = off
        return off

    def render(self, area: Rect, buf: Buffer) -> None:
        if area.is_empty():
            return
        if self.block is not None:
            self.block.render(area, buf)
            area = self.block.inner(area)
        if area.is_empty():
            return
        fill_rect = area if self.style != DEFAULT_STYLE else Rect(area.x, area.y, area.width, 1)
        buf.fill(fill_rect, " ", self.style)

        if not self.state.text:
            self.state.offset = 0
            if self.placeholder:
                p_style = self.style.patch(self.placeholder_style)
                buf.put_str(area.x, area.y, _slice_width(self.placeholder, area.width), p_style, clip=area)
            if self.state.focused:
                ch = buf.get(area.x, area.y).char if buf.in_bounds(area.x, area.y) else " "
                buf.set_char(area.x, area.y, ch, _cursor_style(self.style, self.cursor_style), clip=area)
            return

        off = self._fit_offset(area.width)
        text = self.state.text
        buf.put_str(area.x, area.y, _slice_width(text[off:], area.width), self.style, clip=area)
        if self.state.focused:
            cx = area.x + _span_w(text[off:self.state.cursor])
            if area.contains(cx, area.y):
                cur_ch = text[self.state.cursor] if self.state.cursor < len(text) else " "
                cst = _cursor_style(self.style, self.cursor_style)
                buf.set_char(cx, area.y, cur_ch, cst, clip=area)
                if _ch_w(cur_ch) == 2 and area.contains(cx + 1, area.y) and buf.get(cx + 1, area.y).char == "":
                    buf.set_char(cx + 1, area.y, "", cst, clip=area)


class Scrollbar(Widget):
    """Orantili dikey (sag sutun) veya yatay (alt satir) kaydirma cubugu."""

    def __init__(self, total: int, offset: int, visible: int, orientation: str = "vertical",
                 track_char: str = "│", thumb_char: str = "█",
                 track_style: Style = Style(fg=Color(90, 80, 140), dim=True),
                 thumb_style: Style = Style(fg=Color(255, 215, 80))):
        if orientation not in ("vertical", "horizontal"):
            raise ValueError(f"Gecersiz orientation: {orientation!r}")
        self.total = total
        self.offset = offset
        self.visible = visible
        self.orientation = orientation
        self.track_char = track_char
        self.thumb_char = thumb_char
        self.track_style = track_style
        self.thumb_style = thumb_style

    def _thumb_span(self, track_len: int) -> Tuple[int, int]:
        if track_len <= 0 or self.total <= 0 or self.visible <= 0:
            return 0, 0
        if self.total <= self.visible:
            return 0, track_len
        thumb_len = max(1, min(track_len, round(track_len * self.visible / self.total)))
        if track_len > 1 and thumb_len == track_len:
            thumb_len = track_len - 1
        max_off = self.total - self.visible
        off = max(0, min(max_off, self.offset))
        start = round((track_len - thumb_len) * off / max_off) if max_off > 0 else 0
        return start, start + thumb_len

    def render(self, area: Rect, buf: Buffer) -> None:
        if area.is_empty():
            return
        vertical = self.orientation == "vertical"
        track_len = area.height if vertical else area.width
        start, end = self._thumb_span(track_len)
        for i in range(track_len):
            is_thumb = start <= i < end
            x = (area.right - 1) if vertical else (area.x + i)
            y = (area.y + i) if vertical else (area.bottom - 1)
            buf.set_char(x, y, self.thumb_char if is_thumb else self.track_char,
                         self.thumb_style if is_thumb else self.track_style, clip=area)
