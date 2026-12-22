"""Charts: Sparkline, BarChart ve LineChart (sifir bagimlilik, Unicode/Braille)."""
from __future__ import annotations

import math
from collections.abc import Sequence as SequenceABC
from typing import List, Optional, Sequence, Tuple, Union

from ..core.buffer import Buffer
from ..core.style import Style, DEFAULT_STYLE
from ..layout.rect import Rect
from .base import Widget
from .block import Block

_SPARK_BARS = "▁▂▃▄▅▆▇█"

# Unicode Braille 2x4 hucre bit maskesi: _BRAILLE_BITS[dy][dx]
# dy=0..3 (ustten alta), dx=0..1 (soldan saga)
_BRAILLE_BITS: Tuple[Tuple[int, int], ...] = (
    (0x01, 0x08),
    (0x02, 0x10),
    (0x04, 0x20),
    (0x40, 0x80),
)

Point = Union[float, int, Tuple[float, float]]


def _finite_or_zero(value: float) -> float:
    """Sonlu olmayan (NaN/Inf) degeri 0.0'a indirger."""
    value = float(value)
    return value if math.isfinite(value) else 0.0


def _format_value(value: float, width: int) -> str:
    """Sayisal degeri dar sutun genisligine sigacak sekilde kisaltir."""
    if width <= 0:
        return ""
    if not math.isfinite(value):
        return ""
    abs_v = abs(value)
    if abs_v >= 1_000_000_000:
        text = f"{value / 1_000_000_000:.1f}B"
    elif abs_v >= 1_000_000:
        text = f"{value / 1_000_000:.1f}M"
    elif abs_v >= 1_000:
        text = f"{value / 1_000:.1f}k"
    elif value == int(value):
        text = str(int(value))
    else:
        text = f"{value:.1f}"
    # ".0k" gibi gereksiz ondaligi temizle
    if "." in text and text[-1] in ("k", "M", "B"):
        num_part, suffix = text[:-1], text[-1]
        if num_part.endswith(".0"):
            text = num_part[:-2] + suffix
    if len(text) > width and "." in text:
        text = f"{value:.0f}"
    return text[:width]


def _bresenham(x0: int, y0: int, x1: int, y1: int):
    """Tamsayi alt-piksel uzayinda (x0, y0) -> (x1, y1) cizgi noktalarini uretir."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        yield x, y
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


class Sparkline(Widget):
    """Unicode blok karakterleriyle (▁▂▃▄▅▆▇█) kompakt tek/cok satirli grafik."""

    def __init__(
        self,
        data: Sequence[float] = (),
        max_value: Optional[float] = None,
        style: Style = DEFAULT_STYLE,
        block: Optional[Block] = None,
    ) -> None:
        self.data = list(data)
        self.max_value = max_value
        self.style = style
        self.block = block

    def render(self, area: Rect, buf: Buffer) -> None:
        if area.is_empty():
            return
        if self.block is not None:
            self.block.render(area, buf)
            area = self.block.inner(area)
        if area.is_empty() or not self.data:
            return

        values = [max(0.0, _finite_or_zero(v)) for v in self.data[-area.width :]]
        max_val = _finite_or_zero(self.max_value) if self.max_value is not None else max(values, default=0.0)

        if area.height == 1:
            y = area.y
            for i, val in enumerate(values):
                if max_val <= 0.0:
                    idx = 0
                else:
                    ratio = min(1.0, val / max_val)
                    idx = int(round(ratio * 7))
                buf.set_char(area.x + i, y, _SPARK_BARS[idx], self.style, clip=area)
            return

        total_levels = area.height * 8
        for i, val in enumerate(values):
            x = area.x + i
            if max_val <= 0.0:
                level = 1
            else:
                ratio = min(1.0, val / max_val)
                level = max(1, int(round(ratio * total_levels))) if val >= 0.0 else 0
            for row in range(area.height):
                y = area.bottom - 1 - row
                row_level = level - row * 8
                if row_level <= 0:
                    break
                ch = _SPARK_BARS[min(8, row_level) - 1]
                buf.set_char(x, y, ch, self.style, clip=area)


class BarChart(Widget):
    """Dikey cubuk grafik: etiket (alt satir) ve kompakt deger (cubuk ustu)."""

    def __init__(
        self,
        data: Sequence[Tuple[str, float]] = (),
        max_value: Optional[float] = None,
        bar_width: int = 3,
        bar_gap: int = 1,
        bar_style: Style = DEFAULT_STYLE,
        value_style: Style = DEFAULT_STYLE,
        label_style: Style = DEFAULT_STYLE,
        block: Optional[Block] = None,
    ) -> None:
        self.data = [(str(label), float(val)) for label, val in data]
        self.max_value = max_value
        self.bar_width = max(1, int(bar_width))
        self.bar_gap = max(0, int(bar_gap))
        self.bar_style = bar_style
        self.value_style = value_style
        self.label_style = label_style
        self.block = block

    def render(self, area: Rect, buf: Buffer) -> None:
        if area.is_empty():
            return
        if self.block is not None:
            self.block.render(area, buf)
            area = self.block.inner(area)
        if area.is_empty() or not self.data:
            return

        has_label = area.height >= 2
        has_value = area.height >= 3
        label_y = area.bottom - 1
        bar_bottom = (area.bottom - 2) if has_label else (area.bottom - 1)
        bar_height = area.height - (1 if has_label else 0) - (1 if has_value else 0)
        if bar_height <= 0:
            return

        clamped = [max(0.0, _finite_or_zero(v)) for _, v in self.data]
        max_val = (_finite_or_zero(self.max_value) if self.max_value is not None
                   else max(clamped, default=0.0))
        total_levels = bar_height * 8

        bw = self.bar_width
        step = bw + self.bar_gap

        for idx, (label, raw_val) in enumerate(self.data):
            bx = area.x + idx * step
            if bx >= area.right:
                break
            vis_w = min(bw, area.right - bx)
            bar_clip = Rect(bx, area.y, vis_w, area.height).intersect(area)
            val = max(0.0, _finite_or_zero(raw_val))

            if max_val <= 0.0 or val <= 0.0:
                level = 0
            else:
                ratio = min(1.0, val / max_val)
                level = int(round(ratio * total_levels))

            filled_rows = 0
            for row in range(bar_height):
                y = bar_bottom - row
                row_level = level - row * 8
                if row_level <= 0:
                    break
                ch = _SPARK_BARS[min(8, row_level) - 1]
                for dx in range(vis_w):
                    buf.set_char(bx + dx, y, ch, self.bar_style, clip=area)
                filled_rows += 1

            if has_value:
                val_text = _format_value(raw_val, bw)
                if val_text:
                    vy = bar_bottom - filled_rows
                    if vy >= area.y:
                        vx = bx + max(0, (bw - len(val_text)) // 2)
                        buf.put_str(vx, vy, val_text, self.value_style, clip=bar_clip)

            if has_label and label:
                lbl = label[:bw]
                lx = bx + max(0, (bw - len(lbl)) // 2)
                buf.put_str(lx, label_y, lbl, self.label_style, clip=bar_clip)


class LineChart(Widget):
    """2x4 Unicode Braille alt-piksel izgarali bagli cizgi grafigi."""

    def __init__(
        self,
        data: Sequence[Point] = (),
        y_bounds: Optional[Tuple[float, float]] = None,
        style: Style = DEFAULT_STYLE,
        block: Optional[Block] = None,
    ) -> None:
        self.data = list(data)
        self.y_bounds = y_bounds
        self.style = style
        self.block = block

    def _to_points(self) -> List[Tuple[float, float]]:
        points: List[Tuple[float, float]] = []
        for i, item in enumerate(self.data):
            if isinstance(item, SequenceABC) and not isinstance(item, (str, bytes)):
                if len(item) >= 2:
                    px, py = float(item[0]), float(item[1])
                    if math.isfinite(px) and math.isfinite(py):
                        points.append((px, py))
            else:
                py = float(item)
                if math.isfinite(py):
                    points.append((float(i), py))
        return points

    def render(self, area: Rect, buf: Buffer) -> None:
        if area.is_empty():
            return
        if self.block is not None:
            self.block.render(area, buf)
            area = self.block.inner(area)
        if area.is_empty():
            return

        points = self._to_points()
        if not points:
            return

        pw = area.width * 2
        ph = area.height * 4

        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        x_min, x_max = min(xs), max(xs)
        if self.y_bounds is not None:
            yb0, yb1 = float(self.y_bounds[0]), float(self.y_bounds[1])
            if math.isfinite(yb0) and math.isfinite(yb1):
                y_min, y_max = yb0, yb1
            else:
                y_min, y_max = min(ys), max(ys)
        else:
            y_min, y_max = min(ys), max(ys)

        x_span = x_max - x_min
        y_span = y_max - y_min

        def map_pt(px: float, py: float) -> Tuple[int, int]:
            if x_span == 0.0:
                sx = (pw - 1) // 2
            else:
                sx = int(round((px - x_min) / x_span * (pw - 1)))
            if y_span == 0.0:
                sy = (ph - 1) // 2
            else:
                sy = int(round((y_max - py) / y_span * (ph - 1)))
            return sx, sy

        grid = [[0] * area.width for _ in range(area.height)]

        def plot(sx: int, sy: int) -> None:
            if 0 <= sx < pw and 0 <= sy < ph:
                grid[sy >> 2][sx >> 1] |= _BRAILLE_BITS[sy & 3][sx & 1]

        mapped = [map_pt(x, y) for x, y in points]
        if len(mapped) == 1:
            plot(mapped[0][0], mapped[0][1])
        else:
            for i in range(len(mapped) - 1):
                x0, y0 = mapped[i]
                x1, y1 = mapped[i + 1]
                for sx, sy in _bresenham(x0, y0, x1, y1):
                    plot(sx, sy)

        for cy in range(area.height):
            row = grid[cy]
            y = area.y + cy
            for cx in range(area.width):
                mask = row[cx]
                if mask:
                    buf.set_char(area.x + cx, y, chr(0x2800 | mask), self.style, clip=area)
