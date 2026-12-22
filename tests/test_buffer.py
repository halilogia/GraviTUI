import io
import unittest

from gravitui import Buffer, Cell, Color, Style, Rect, gradient, translate_key, Terminal
from gravitui.core import char_width, str_width


class TestColor(unittest.TestCase):
    def test_hex_roundtrip(self):
        self.assertEqual(Color.from_hex("#ff8000"), Color(255, 128, 0))
        self.assertEqual(Color.from_hex("f80").to_hex(), "#ff8800")

    def test_hsv(self):
        self.assertEqual(Color.from_hsv(0, 1, 1), Color(255, 0, 0))
        h, s, v = Color(0, 255, 0).to_hsv()
        self.assertAlmostEqual(h, 120)

    def test_gradient(self):
        g = gradient([Color(0, 0, 0), Color(255, 255, 255)], 5)
        self.assertEqual(len(g), 5)
        self.assertEqual(g[0], Color(0, 0, 0))
        self.assertEqual(g[-1], Color(255, 255, 255))

    def test_sgr(self):
        s = Style(fg=Color(1, 2, 3), bg=Color(4, 5, 6), bold=True)
        self.assertEqual(s.sgr(), "\x1b[0;1;38;2;1;2;3;48;2;4;5;6m")

    def test_bad_hex(self):
        with self.assertRaises(ValueError):
            Color.from_hex("#12")


class TestBuffer(unittest.TestCase):
    def test_put_str_and_clip(self):
        b = Buffer(5, 2)
        n = b.put_str(3, 0, "abcd")
        self.assertEqual(n, 4)
        self.assertEqual(b.to_lines()[0], "   ab")  # tampon disi kesildi
        b.put_str(0, 1, "xyz", clip=Rect(1, 1, 1, 1))
        self.assertEqual(b.to_lines()[1], " y   ")

    def test_out_of_bounds_safe(self):
        b = Buffer(2, 2)
        b.set_char(-1, 5, "x")
        self.assertEqual(b.get(9, 9), Cell())

    def test_set_style_keeps_char(self):
        b = Buffer(3, 1)
        b.put_str(0, 0, "abc")
        b.set_style(Rect(0, 0, 2, 1), Style(fg=Color(9, 9, 9), bold=True))
        self.assertEqual(b.get(0, 0).char, "a")
        self.assertEqual(b.get(1, 0).fg, Color(9, 9, 9))
        self.assertIsNone(b.get(2, 0).fg)

    def test_fill_and_copy(self):
        b = Buffer(3, 3)
        b.fill(Rect(1, 1, 5, 5), "#")
        c = b.copy()
        b.clear()
        self.assertEqual(c.to_lines(), ["   ", " ##", " ##"])

    def test_translate_key(self):
        self.assertEqual(translate_key("\xe0", "H"), "up")
        self.assertEqual(translate_key("\r"), "enter")
        self.assertEqual(translate_key("q"), "q")
        self.assertEqual(translate_key("\x03"), "ctrl+c")

    def test_set_string_and_terminal_raw_mode(self):
        b = Buffer(6, 1)
        b.set_string(1, 0, "hi")
        self.assertEqual(b.to_lines()[0], " hi   ")
        out = io.StringIO()
        t = Terminal(out)
        t.enable_raw_mode()
        self.assertTrue(t._active)
        t.disable_raw_mode()
        self.assertFalse(t._active)

    def test_char_width_and_str_width(self):
        self.assertEqual(char_width(""), 0)
        self.assertEqual(char_width("a"), 1)
        self.assertEqual(char_width(" "), 1)
        self.assertEqual(char_width("ğ"), 1)
        self.assertEqual(char_width("─"), 1)
        self.assertEqual(char_width("▀"), 1)
        self.assertEqual(char_width("中"), 2)
        self.assertEqual(char_width("Ａ"), 2)
        self.assertEqual(char_width("🚀"), 2)
        self.assertEqual(char_width("\u0301"), 0)
        self.assertEqual(char_width("\ufe0f"), 0)
        self.assertEqual(char_width("\u200d"), 0)
        self.assertEqual(char_width("\n"), 0)
        self.assertEqual(char_width("\x1b"), 0)
        self.assertEqual(str_width(""), 0)
        self.assertEqual(str_width("hello"), 5)
        self.assertEqual(str_width("e\u0301"), 1)
        self.assertEqual(str_width("中a日"), 5)
        self.assertEqual(str_width("🚀!"), 3)
        self.assertEqual(str_width("\u26a0\ufe0f"), 1)
        self.assertEqual(str_width("a\nb"), 2)

    def test_put_str_wide_and_combining_chars(self):
        st = Style(fg=Color(10, 20, 30), bg=Color(40, 50, 60), bold=True)
        b = Buffer(6, 1)
        cols = b.put_str(0, 0, "中a", st)
        self.assertEqual(cols, 3)
        self.assertEqual(b.get(0, 0), Cell("中", st.fg, st.bg, st))
        self.assertEqual(b.get(1, 0), Cell("", st.fg, st.bg, st))
        self.assertEqual(b.get(2, 0), Cell("a", st.fg, st.bg, st))
        self.assertEqual(b.to_lines()[0], "中a   ")

        b2 = Buffer(5, 1)
        cols2 = b2.put_str(0, 0, "e\u0301\ufe0f\nx")
        self.assertEqual(cols2, 2)
        self.assertEqual(b2.get(0, 0).char, "e")
        self.assertEqual(b2.get(1, 0).char, "x")

    def test_put_str_wide_clip_and_edge(self):
        b = Buffer(3, 1)
        cols = b.put_str(2, 0, "中")
        self.assertEqual(cols, 2)
        # Ikinci sutun sigmadigi icin genis karakter yazilmaz
        self.assertEqual(b.get(2, 0).char, " ")
        self.assertEqual(b.to_lines()[0], "   ")

        b2 = Buffer(5, 1)
        b2.put_str(1, 0, "中a", clip=Rect(0, 0, 2, 1))
        # Clip ikinci sutunu kapsamiyor; genis karakter ve devami yazilmaz
        self.assertEqual(b2.get(1, 0).char, " ")
        self.assertEqual(b2.get(2, 0).char, " ")

    def test_overwrite_wide_char_clears_partner_cell(self):
        b = Buffer(4, 1)
        b.put_str(0, 0, "中")
        self.assertEqual(b.get(1, 0).char, "")
        b.set_char(0, 0, "A")
        self.assertEqual(b.get(0, 0).char, "A")
        self.assertEqual(b.get(1, 0).char, " ")
        self.assertEqual(b.to_lines()[0], "A   ")

        b2 = Buffer(4, 1)
        b2.put_str(0, 0, "中")
        b2.set_char(1, 0, "B")
        self.assertEqual(b2.get(0, 0).char, " ")
        self.assertEqual(b2.get(1, 0).char, "B")
        self.assertEqual(b2.to_lines()[0], " B  ")

        b3 = Buffer(5, 1)
        b3.put_str(0, 0, "中")
        b3.put_str(1, 0, "X")
        self.assertEqual(b3.get(0, 0).char, " ")
        self.assertEqual(b3.get(1, 0).char, "X")
        self.assertEqual(b3.get(2, 0).char, " ")

    def test_wide_char_replacing_another_wide_char(self):
        b = Buffer(5, 1)
        b.put_str(0, 0, "中")
        b.put_str(1, 0, "漢")
        self.assertEqual(b.get(0, 0).char, " ")
        self.assertEqual(b.get(1, 0).char, "漢")
        self.assertEqual(b.get(2, 0).char, "")
        self.assertEqual(b.get(3, 0).char, " ")
        self.assertEqual(b.to_lines()[0], " 漢  ")


if __name__ == "__main__":
    unittest.main()
