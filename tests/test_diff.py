import io
import re
import unittest

from gravitui import Buffer, DiffWriter, Color, Style
from gravitui.core import char_width


class TestDiff(unittest.TestCase):
    def test_first_frame_clears_and_draws(self):
        w = DiffWriter()
        b = Buffer(4, 2)
        b.put_str(0, 0, "hi")
        out = w.render(b)
        self.assertIn("\x1b[2J", out)
        self.assertIn("\x1b[1;1H", out)
        self.assertIn("hi", out)

    def test_identical_frame_emits_nothing(self):
        w = DiffWriter()
        b = Buffer(4, 2)
        b.put_str(0, 0, "hi")
        w.render(b)
        self.assertEqual(w.render(b), "")

    def test_only_changed_cells(self):
        w = DiffWriter()
        b = Buffer(10, 3)
        b.put_str(0, 0, "aaaaaaaaaa")
        w.render(b)
        b.set_char(4, 2, "Z")
        out = w.render(b)
        self.assertIn("\x1b[3;5H", out)
        self.assertEqual(out.count("Z"), 1)
        self.assertNotIn("a", out)

    def test_adjacent_cells_share_one_cursor_jump(self):
        w = DiffWriter()
        b = Buffer(10, 1)
        w.render(b)
        b.put_str(2, 0, "xyz")
        out = w.render(b)
        self.assertEqual(len(re.findall(r"\x1b\[\d+;\d+H", out)), 1)
        self.assertIn("xyz", out)

    def test_truecolor_and_style_dedup(self):
        w = DiffWriter()
        b = Buffer(5, 1)
        w.render(b)
        st = Style(fg=Color(10, 20, 30))
        b.put_str(0, 0, "abc", st)
        out = w.render(b)
        self.assertEqual(out.count("38;2;10;20;30"), 1)

    def test_resize_forces_full(self):
        w = DiffWriter()
        w.render(Buffer(3, 3))
        self.assertIn("\x1b[2J", w.render(Buffer(4, 3)))

    def test_default_out_is_stdout(self):
        import sys
        w = DiffWriter()
        self.assertIs(w.out, sys.stdout)

    def test_flush_writes_stream(self):
        s = io.StringIO()
        w = DiffWriter(s)
        b = Buffer(3, 1)
        b.put_str(0, 0, "ok")
        n = w.flush(b)
        self.assertEqual(n, len(s.getvalue()))
        self.assertIn("ok", s.getvalue())

    def test_wide_char_skips_continuation_and_advances_cx(self):
        w = DiffWriter()
        b = Buffer(6, 1)
        b.put_str(0, 0, "中a")
        out = w.render(b)
        self.assertIn("中a", out)
        # Wide char at x=0 advances cx to 2, so 'a' at x=2 needs no extra cursor jump.
        self.assertEqual(len(re.findall(r"\x1b\[\d+;\d+H", out)), 1)
        self.assertEqual(w.render(b), "")

    def test_wide_char_incremental_and_replace(self):
        w = DiffWriter()
        b = Buffer(6, 1)
        b.put_str(0, 0, "ab")
        w.render(b)
        b.put_str(0, 0, "中")
        out = w.render(b)
        self.assertIn("中", out)
        self.assertEqual(len(re.findall(r"\x1b\[\d+;\d+H", out)), 1)

        b.put_str(2, 0, "z")
        out2 = w.render(b)
        self.assertIn("\x1b[1;3H", out2)
        self.assertIn("z", out2)
        self.assertNotIn("中", out2)

    def test_wide_char_overwrite_redraws_cleared_partner(self):
        w = DiffWriter()
        b = Buffer(5, 1)
        b.put_str(0, 0, "中")
        w.render(b)
        b.set_char(0, 0, "A")
        out = w.render(b)
        # Sol hucre ile birlikte yetim kalan devam hucresi de boslukla boyanmali
        self.assertIn("\x1b[1;1H", out)
        self.assertIn("A ", out)
        self.assertEqual(b.to_lines()[0], "A    ")

    def test_wide_char_right_edge_clipping_does_not_draw_half(self):
        w = DiffWriter()
        b = Buffer(3, 1)
        b.put_str(2, 0, "中")
        self.assertEqual(b.to_lines()[0], "   ")
        out = w.render(b)
        self.assertNotIn("中", out)

    def test_zero_width_manual_cell_advances_cx_at_least_one(self):
        w = DiffWriter()
        b = Buffer(4, 1)
        w.render(b)
        b.set_char(0, 0, "\u0301")
        b.set_char(1, 0, "x")
        out = w.render(b)
        self.assertEqual(char_width("\u0301"), 0)
        self.assertEqual(len(re.findall(r"\x1b\[\d+;\d+H", out)), 1)
        self.assertIn("\u0301x", out)


if __name__ == "__main__":
    unittest.main()
