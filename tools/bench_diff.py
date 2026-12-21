"""Reproducible benchmark for GraviTUI Buffer, DiffWriter, and chart widgets.

Run from repo root:
    python tools/bench_diff.py
"""
from __future__ import annotations

import io
import math
import platform
import sys
import time
from pathlib import Path
from typing import Callable, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gravitui import (CYAN, GREEN, ORANGE, YELLOW, BarChart, Buffer, Cell,  # noqa: E402
                      Color, DiffWriter, LineChart, Rect, Sparkline, Style)

SIZES: Tuple[Tuple[int, int], ...] = ((80, 24), (120, 36), (160, 50))
STYLE_A = Style(fg=Color(120, 210, 255), bg=Color(12, 16, 24))
STYLE_B = Style(fg=Color(255, 190, 90), bg=Color(24, 18, 12), bold=True)
GLYPHS = ".:-=+*#%@"


def _seed(buf: Buffer) -> None:
    for y in range(buf.height):
        st = STYLE_A if (y & 1) == 0 else STYLE_B
        buf.cells[y] = [Cell(GLYPHS[(x + y) % 9], st.fg, st.bg, st) for x in range(buf.width)]


def _measure(frames: int, buf: Buffer, writer: DiffWriter, out: io.StringIO,
             update: Callable[[int], None]) -> Tuple[float, float, float]:
    out.seek(0)
    out.truncate(0)
    t0 = time.perf_counter()
    for i in range(frames):
        update(i)
        writer.flush(buf)
    elapsed = time.perf_counter() - t0
    total_bytes = len(out.getvalue().encode("utf-8"))
    return (frames / elapsed if elapsed > 0 else 0.0), (elapsed / frames) * 1000.0, total_bytes / frames


def bench_size(w: int, h: int) -> List[Tuple[str, str, int, float, float, float]]:
    size_str = f"{w}x{h}"
    buf, out = Buffer(w, h), io.StringIO()
    writer = DiffWriter(out)
    _seed(buf)
    writer.flush(buf)

    def sparse_update(i: int) -> None:
        st = STYLE_B if (i & 1) == 0 else STYLE_A
        cell = Cell(GLYPHS[i % 9], st.fg, st.bg, st)
        for k in range(5):
            idx = (i * 31 + k * 97) % (w * h)
            buf.set_cell(idx % w, idx // w, cell)

    rows = [
        ("Sparse diff (5 cells)", size_str, 200, *_measure(200, buf, writer, out, sparse_update)),
        ("Unchanged frame", size_str, 200, *_measure(200, buf, writer, out, lambda _i: None)),
    ]

    buf_full, out_full = Buffer(w, h), io.StringIO()
    writer_full = DiffWriter(out_full)

    def full_update(i: int) -> None:
        st = STYLE_A if (i & 1) == 0 else STYLE_B
        base = i + 1
        for y in range(h):
            buf_full.cells[y] = [Cell(GLYPHS[(base + x + y) % 9], st.fg, st.bg, st) for x in range(w)]

    rows.append(("Full redraw (all cells)", size_str, 30, *_measure(30, buf_full, writer_full, out_full, full_update)))
    return rows


def bench_charts(w: int = 120, h: int = 36, frames: int = 100) -> Tuple[str, str, int, float, float, float]:
    buf, out = Buffer(w, h), io.StringIO()
    writer = DiffWriter(out)
    top, rest = Rect(0, 0, w, h).split_v(h // 3)
    mid, bot = rest.split_v(rest.height // 2)
    labels = [f"B{k}" for k in range(16)]
    spark = Sparkline(style=Style(fg=CYAN), max_value=100.0)
    bar = BarChart(bar_width=5, bar_gap=2, bar_style=Style(fg=GREEN), value_style=Style(fg=YELLOW), max_value=100.0)
    line = LineChart(style=Style(fg=ORANGE), y_bounds=(0.0, 100.0))

    def update(i: int) -> None:
        p = i * 0.15
        buf.clear()
        spark.data = [50.0 + 45.0 * math.sin(p + x * 0.2) for x in range(w)]
        bar.data = [(labels[k], 50.0 + 45.0 * math.cos(p + k * 0.4)) for k in range(16)]
        line.data = [(x, 50.0 + 45.0 * math.sin(p * 1.2 + x * 0.15)) for x in range(w)]
        spark.render(top, buf)
        bar.render(mid, buf)
        line.render(bot, buf)

    return ("Charts (Spark/Bar/Line)", f"{w}x{h}", frames, *_measure(frames, buf, writer, out, update))


def main() -> int:
    results = [row for w, h in SIZES for row in bench_size(w, h)] + [bench_charts()]
    print(f"GraviTUI Diff Benchmark ({platform.system()} {platform.release()}, Python {platform.python_version()})\n")
    print("| Scenario | Size | Frames | FPS | ms/frame | Avg bytes/frame |")
    print("| :--- | :---: | ---: | ---: | ---: | ---: |")
    for name, size, frames, fps, ms, b in results:
        print(f"| {name} | {size} | {frames} | {fps:,.1f} | {ms:.3f} | {b:,.1f} |")
    ok = all(r[5] == 0.0 for r in results if r[0] == "Unchanged frame")
    print(f"\nUnchanged frame check: {'0 bytes/frame across all sizes (PASS)' if ok else 'NON-ZERO BYTES (FAIL)'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
