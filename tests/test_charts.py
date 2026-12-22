"""Headless unit tests for Sparkline, BarChart, and LineChart."""
import unittest

from gravitui import (
    Buffer,
    Rect,
    Style,
    Block,
    ALL,
    GREEN,
    YELLOW,
    CYAN,
    Sparkline,
    BarChart,
    LineChart,
)
from gravitui.widgets import (
    Sparkline as WSparkline,
    BarChart as WBarChart,
    LineChart as WLineChart,
)
from gravitui.widgets.charts import _format_value

SPARK_CHARS = set("▁▂▃▄▅▆▇█")


def _is_braille(ch: str) -> bool:
    return len(ch) == 1 and 0x2801 <= ord(ch) <= 0x28FF


class TestChartExports(unittest.TestCase):
    def test_top_level_and_widgets_exports_match(self):
        self.assertIs(Sparkline, WSparkline)
        self.assertIs(BarChart, WBarChart)
        self.assertIs(LineChart, WLineChart)


class TestSparkline(unittest.TestCase):
    def test_empty_area_and_empty_data(self):
        buf = Buffer(10, 4)
        Sparkline([1, 2, 3]).render(Rect(0, 0, 0, 0), buf)
        Sparkline([1, 2, 3]).render(Rect(0, 0, 5, 0), buf)
        Sparkline([]).render(Rect(0, 0, 5, 1), buf)
        self.assertTrue(all(c.char == " " for row in buf.cells for c in row))

    def test_single_row_progression_and_style(self):
        buf = Buffer(8, 1)
        st = Style(fg=GREEN)
        Sparkline([0, 1, 2, 3, 4, 5, 6, 7], style=st).render(Rect(0, 0, 8, 1), buf)
        line = "".join(c.char for c in buf.cells[0])
        self.assertEqual(line, "▁▂▃▄▅▆▇█")
        self.assertEqual(buf.get(7, 0).fg, GREEN)

    def test_max_value_override(self):
        buf = Buffer(2, 1)
        Sparkline([5, 10], max_value=10).render(Rect(0, 0, 2, 1), buf)
        self.assertEqual(buf.get(0, 0).char, "▅")
        self.assertEqual(buf.get(1, 0).char, "█")

    def test_multi_row_sparkline(self):
        buf = Buffer(3, 3)
        Sparkline([0, 5, 10]).render(Rect(0, 0, 3, 3), buf)
        # Tallest bar fills all 3 rows
        self.assertEqual(buf.get(2, 0).char, "█")
        self.assertEqual(buf.get(2, 1).char, "█")
        self.assertEqual(buf.get(2, 2).char, "█")
        # Zero bar draws baseline only on bottom row
        self.assertEqual(buf.get(0, 2).char, "▁")
        self.assertEqual(buf.get(0, 0).char, " ")
        # Middle bar occupies lower part, empty at top
        self.assertEqual(buf.get(1, 2).char, "█")
        self.assertEqual(buf.get(1, 0).char, " ")

    def test_trailing_window_when_data_exceeds_width(self):
        buf = Buffer(3, 1)
        Sparkline([1, 2, 3, 0, 5, 10]).render(Rect(0, 0, 3, 1), buf)
        self.assertEqual(buf.get(0, 0).char, "▁")
        self.assertEqual(buf.get(2, 0).char, "█")

    def test_negative_constant_and_single_point(self):
        buf = Buffer(4, 1)
        Sparkline([-5, -1, 0, -2]).render(Rect(0, 0, 4, 1), buf)
        self.assertTrue(all(buf.get(x, 0).char == "▁" for x in range(4)))

        buf2 = Buffer(4, 1)
        Sparkline([42]).render(Rect(0, 0, 4, 1), buf2)
        self.assertEqual(buf2.get(0, 0).char, "█")
        self.assertEqual(buf2.get(1, 0).char, " ")

    def test_non_finite_values_and_max_value(self):
        nan, inf = float("nan"), float("inf")
        for data, max_value in (
            ([nan, inf, -inf, 5], None),
            ([1, 2, 3], nan),
            ([1, 2, 3], inf),
            ([nan, inf], 10),
        ):
            for height in (1, 3):
                buf = Buffer(6, height)
                Sparkline(data, max_value=max_value).render(Rect(0, 0, 6, height), buf)
                for row in buf.cells:
                    for cell in row:
                        self.assertTrue(cell.char == " " or cell.char in SPARK_CHARS)

    def test_block_wrapping_and_clipping(self):
        buf = Buffer(10, 5)
        area = Rect(1, 1, 6, 3)
        block = Block(borders=ALL, title="CPU")
        Sparkline([1, 5, 10, 3, 8, 2], block=block).render(area, buf)
        # Borders preserved
        self.assertEqual(buf.get(1, 1).char, "┌")
        self.assertEqual(buf.get(6, 3).char, "┘")
        # Inner row has sparkline chars only inside [2..5]
        for x in range(2, 6):
            self.assertIn(buf.get(x, 2).char, SPARK_CHARS)
        # Outside area untouched
        self.assertEqual(buf.get(0, 0).char, " ")
        self.assertEqual(buf.get(8, 2).char, " ")


class TestBarChart(unittest.TestCase):
    def test_empty_area_and_empty_data(self):
        buf = Buffer(10, 5)
        BarChart([("A", 10)]).render(Rect(0, 0, 0, 0), buf)
        BarChart([]).render(Rect(0, 0, 10, 5), buf)
        self.assertTrue(all(c.char == " " for row in buf.cells for c in row))

    def test_bars_labels_and_values(self):
        buf = Buffer(12, 6)
        data = [("A", 10), ("B", 5), ("C", 0)]
        BarChart(
            data,
            bar_width=3,
            bar_gap=1,
            bar_style=Style(fg=GREEN),
            value_style=Style(fg=YELLOW),
            label_style=Style(fg=CYAN),
        ).render(Rect(0, 0, 12, 6), buf)
        lines = buf.to_lines()
        # Labels on bottom row
        self.assertEqual(lines[5].strip(), "A   B   C")
        self.assertEqual(buf.get(1, 5).fg, CYAN)
        # Tallest bar ("A") fills rows 1..4, value "10" sits on row 0
        self.assertIn("10", lines[0][:3])
        self.assertEqual(buf.get(0, 1).char, "█")
        self.assertEqual(buf.get(0, 4).fg, GREEN)
        # Value style applied
        self.assertEqual(buf.get(1, 0).fg, YELLOW)
        # Bar B has value "5" above it
        self.assertIn("5", lines[2][4:7])
        # Bar C has value "0" on row above empty bar
        self.assertIn("0", lines[4][8:11])

    def test_compact_value_formatting(self):
        buf = Buffer(11, 5)
        BarChart([("K", 1500), ("M", 2_000_000)], bar_width=4, bar_gap=1).render(
            Rect(0, 0, 11, 5), buf
        )
        text = "\n".join(buf.to_lines())
        self.assertIn("1.5k", text)
        self.assertIn("2M", text)

    def test_short_heights(self):
        buf1 = Buffer(8, 1)
        BarChart([("A", 10), ("B", 5)], bar_width=2, bar_gap=1).render(Rect(0, 0, 8, 1), buf1)
        self.assertEqual(buf1.get(0, 0).char, "█")
        self.assertIn(buf1.get(3, 0).char, SPARK_CHARS)

        buf2 = Buffer(8, 2)
        BarChart([("A", 10)], bar_width=2, bar_gap=1).render(Rect(0, 0, 8, 2), buf2)
        self.assertEqual(buf2.get(0, 0).char, "█")
        self.assertEqual(buf2.get(0, 1).char, "A")

    def test_negative_and_constant_values(self):
        buf = Buffer(8, 4)
        BarChart([("N", -5), ("Z", 0)], bar_width=3, bar_gap=1).render(Rect(0, 0, 8, 4), buf)
        # No full bars drawn, labels still rendered
        self.assertEqual(buf.get(1, 3).char, "N")
        self.assertEqual(buf.get(5, 3).char, "Z")
        for y in range(3):
            for x in range(8):
                self.assertNotEqual(buf.get(x, y).char, "█")

    def test_non_finite_values_render_safely(self):
        nan, inf = float("nan"), float("inf")
        buf = Buffer(16, 5)
        data = [("N", nan), ("I", inf), ("J", -inf), ("V", 5)]
        BarChart(data, bar_width=3, bar_gap=1).render(Rect(0, 0, 16, 5), buf)
        text = "\n".join(buf.to_lines())
        self.assertNotIn("nan", text.lower())
        self.assertNotIn("inf", text.lower())
        self.assertEqual(buf.to_lines()[4].strip(), "N   I   J   V")
        # NaN/Inf cubuklar 0 kabul edilir; sadece sonlu 5 degeri cizilir
        self.assertFalse(any(
            buf.get(0, y).char in SPARK_CHARS for y in range(4)
        ))

        # NaN/Inf max_value çökmemeli, çubuklar sıfır seviyede kalmalı
        for max_value in (nan, inf, -inf):
            buf2 = Buffer(8, 4)
            BarChart([("A", 5)], max_value=max_value, bar_width=3).render(
                Rect(0, 0, 8, 4), buf2
            )
            for y in range(3):
                for x in range(8):
                    self.assertNotIn(buf2.get(x, y).char, SPARK_CHARS)
            self.assertEqual(buf2.get(1, 3).char, "A")

    def test_format_value_non_finite(self):
        for bad in (float("nan"), float("inf"), float("-inf")):
            self.assertEqual(_format_value(bad, 4), "")
            self.assertEqual(_format_value(bad, 0), "")
        self.assertEqual(_format_value(1500, 4), "1.5k")
        self.assertEqual(_format_value(10, 4), "10")

    def test_block_wrapping_and_clipping(self):
        buf = Buffer(12, 7)
        area = Rect(1, 1, 8, 5)
        block = Block(borders=ALL, title="Sales")
        BarChart([("A", 10), ("B", 8), ("C", 6)], bar_width=3, bar_gap=1, block=block).render(
            area, buf
        )
        # Borders intact
        self.assertEqual(buf.get(1, 1).char, "┌")
        self.assertEqual(buf.get(8, 5).char, "┘")
        # Nothing leaked outside area
        for x in range(12):
            self.assertEqual(buf.get(x, 0).char, " ")
            self.assertEqual(buf.get(x, 6).char, " ")
        for y in range(7):
            self.assertEqual(buf.get(0, y).char, " ")
            self.assertEqual(buf.get(9, y).char, " ")


class TestLineChart(unittest.TestCase):
    def test_empty_area_and_empty_data(self):
        buf = Buffer(10, 5)
        LineChart([1, 2, 3]).render(Rect(0, 0, 0, 0), buf)
        LineChart([]).render(Rect(0, 0, 10, 5), buf)
        self.assertTrue(all(c.char == " " for row in buf.cells for c in row))

    def test_braille_output_and_connectivity(self):
        buf = Buffer(10, 5)
        st = Style(fg=CYAN)
        LineChart([0, 10, 0, 10], style=st).render(Rect(0, 0, 10, 5), buf)
        braille_cells = [
            (x, y, c)
            for y, row in enumerate(buf.cells)
            for x, c in enumerate(row)
            if c.char != " "
        ]
        self.assertGreater(len(braille_cells), 10)
        for _, _, c in braille_cells:
            self.assertTrue(_is_braille(c.char), f"Expected Braille char, got {c.char!r}")
            self.assertEqual(c.fg, CYAN)
        # First sample starts at bottom-left, last sample ends at top-right
        self.assertTrue(_is_braille(buf.get(0, 4).char))
        self.assertTrue(_is_braille(buf.get(9, 0).char))

    def test_tuple_points_and_y_bounds(self):
        buf = Buffer(6, 4)
        pts = [(0, 50), (5, 50), (10, 50)]
        LineChart(pts, y_bounds=(0, 100)).render(Rect(0, 0, 6, 4), buf)
        # Horizontal line at y=50 sits in the middle rows, not top/bottom edges
        top_non_space = sum(1 for x in range(6) if buf.get(x, 0).char != " ")
        bot_non_space = sum(1 for x in range(6) if buf.get(x, 3).char != " ")
        mid_non_space = sum(
            1 for x in range(6) for y in (1, 2) if buf.get(x, y).char != " "
        )
        self.assertEqual(top_non_space, 0)
        self.assertEqual(bot_non_space, 0)
        self.assertEqual(mid_non_space, 6)

    def test_single_point_and_constant_and_negative(self):
        buf1 = Buffer(5, 3)
        LineChart([7]).render(Rect(0, 0, 5, 3), buf1)
        count1 = sum(1 for row in buf1.cells for c in row if _is_braille(c.char))
        self.assertEqual(count1, 1)

        buf2 = Buffer(5, 3)
        LineChart([-10, -10, -10]).render(Rect(0, 0, 5, 3), buf2)
        self.assertTrue(all(_is_braille(buf2.get(x, 1).char) for x in range(5)))

        buf3 = Buffer(5, 3)
        LineChart([(2, -5), (2, 5)]).render(Rect(0, 0, 5, 3), buf3)
        self.assertTrue(any(_is_braille(buf3.get(2, y).char) for y in range(3)))

    def test_block_wrapping_and_clipping(self):
        buf = Buffer(12, 7)
        area = Rect(2, 1, 8, 5)
        block = Block(borders=ALL, title="Wave")
        LineChart([(0, -5), (1, 20), (2, -5)], y_bounds=(0, 10), block=block).render(
            area, buf
        )
        # Borders preserved
        self.assertEqual(buf.get(2, 1).char, "┌")
        self.assertEqual(buf.get(9, 5).char, "┘")
        # At least one Braille dot rendered inside inner area
        inner_braille = sum(
            1
            for y in range(2, 5)
            for x in range(3, 9)
            if _is_braille(buf.get(x, y).char)
        )
        self.assertGreater(inner_braille, 0)
        # Outside area untouched
        for y in range(7):
            for x in range(12):
                if not area.contains(x, y):
                    self.assertEqual(buf.get(x, y).char, " ")

    def test_non_finite_values_are_skipped(self):
        # Mixed NaN / inf / -inf scalars still plot valid points cleanly
        buf1 = Buffer(8, 4)
        LineChart([0.0, float("nan"), float("inf"), float("-inf"), 10.0]).render(
            Rect(0, 0, 8, 4), buf1
        )
        self.assertGreater(
            sum(1 for row in buf1.cells for c in row if _is_braille(c.char)), 0
        )

        # Tuple points with non-finite x or y are skipped without crashing
        buf2 = Buffer(6, 4)
        LineChart(
            [(float("nan"), 1.0), (1.0, float("inf")), (2.0, float("-inf")), (3.0, 5.0)]
        ).render(Rect(0, 0, 6, 4), buf2)
        self.assertEqual(
            sum(1 for row in buf2.cells for c in row if _is_braille(c.char)), 1
        )

        # All non-finite renders nothing without raising
        buf3 = Buffer(6, 4)
        LineChart([float("nan"), float("inf"), float("-inf")]).render(
            Rect(0, 0, 6, 4), buf3
        )
        self.assertTrue(all(c.char == " " for row in buf3.cells for c in row))

        # Non-finite y_bounds falls back to finite data bounds
        buf4 = Buffer(6, 4)
        LineChart([0.0, 5.0, 10.0], y_bounds=(float("-inf"), float("nan"))).render(
            Rect(0, 0, 6, 4), buf4
        )
        self.assertGreater(
            sum(1 for row in buf4.cells for c in row if _is_braille(c.char)), 0
        )


if __name__ == "__main__":
    unittest.main()
