import random
import unittest

from gravitui import (Buffer, Rect, Block, ALL, ROUNDED, DOUBLE, NONE, CENTER, RIGHT, Paragraph,
                      Line, Span, Style, Color, ListWidget, ListState, TableWidget, Length, Fill,
                      Gauge, Tabs, Popup, TileMap, Tile, Tree, TreeNode, ParticleFX)
from gravitui.extensions import shake_buffer, glitch_buffer
from gravitui.widgets import wrap_line, TextInput, TextInputState, Scrollbar


def render(widget, w, h):
    b = Buffer(w, h)
    widget.render(b.area, b)
    return b


class TestBlock(unittest.TestCase):
    def test_borders(self):
        for kind, tl in ((ALL, "┌"), (ROUNDED, "╭"), (DOUBLE, "╔")):
            self.assertEqual(render(Block(kind), 6, 3).get(0, 0).char, tl)

    def test_none_and_inner(self):
        blk = Block(NONE, padding=(1, 1, 1, 1))
        self.assertEqual(blk.inner(Rect(0, 0, 10, 10)), Rect(1, 1, 8, 8))
        self.assertEqual(render(blk, 4, 4).to_lines()[0], "    ")
        self.assertEqual(Block(ALL).inner(Rect(0, 0, 10, 5)), Rect(1, 1, 8, 3))

    def test_title_alignment(self):
        self.assertIn(" Hi ", render(Block(ALL, "Hi"), 12, 3).to_lines()[0])
        self.assertTrue(render(Block(ALL, "Hi", RIGHT), 12, 3).to_lines()[0].endswith(" Hi ┐"))
        line = render(Block(ALL, "Hi", CENTER), 12, 3).to_lines()[0]
        self.assertEqual(line.index(" Hi "), 4)

    def test_tiny_area_no_crash(self):
        self.assertNotIn("L", render(Block(ALL, "Long title"), 2, 1).to_lines()[0])
        self.assertEqual(len(render(Block(ALL, "Long title"), 1, 1).to_lines()[0]), 1)


class TestParagraph(unittest.TestCase):
    def test_wrap(self):
        lines = [x.plain() for x in wrap_line(Line.of("hello brave new world"), 11)]
        self.assertEqual(lines, ["hello brave", "new world"])

    def test_long_word_split(self):
        lines = [x.plain() for x in wrap_line(Line.of("abcdefghij"), 4)]
        self.assertEqual(lines, ["abcd", "efgh", "ij"])

    def test_align(self):
        self.assertEqual(render(Paragraph("ab", align=CENTER), 6, 1).to_lines()[0], "  ab  ")
        self.assertEqual(render(Paragraph("ab", align=RIGHT), 6, 1).to_lines()[0], "    ab")

    def test_spans_keep_color(self):
        red = Style(fg=Color(255, 0, 0))
        p = Paragraph([Line([Span("ab", red), Span("cd")])])
        b = render(p, 6, 1)
        self.assertEqual(b.get(1, 0).fg, Color(255, 0, 0))
        self.assertIsNone(b.get(2, 0).fg)

    def test_multiline_and_block(self):
        b = render(Paragraph("a\nb", block=Block(ALL)), 5, 4)
        self.assertEqual(b.to_lines()[1][1], "a")
        self.assertEqual(b.to_lines()[2][1], "b")

    def test_scroll(self):
        self.assertEqual(render(Paragraph("a\nb\nc", scroll=1), 3, 1).to_lines()[0], "b  ")


class TestListTable(unittest.TestCase):
    def test_list_selection_and_scroll(self):
        st = ListState(selected=5)
        b = render(ListWidget([f"i{i}" for i in range(10)], st), 8, 3)
        self.assertEqual(st.offset, 3)
        self.assertTrue(b.to_lines()[2].startswith("> i5"))

    def test_state_move_clamps(self):
        st = ListState(0)
        st.move(-1, 3)
        self.assertEqual(st.selected, 0)
        st.move(10, 3)
        self.assertEqual(st.selected, 2)

    def test_table(self):
        t = TableWidget([["a", "1"], ["bb", "22"]], [Length(4), Fill()], header=["N", "V"],
                        state=ListState(1))
        b = render(t, 10, 3)
        lines = b.to_lines()
        self.assertTrue(lines[0].startswith("N    V"))
        self.assertTrue(lines[2].startswith("bb   22"))
        self.assertTrue(b.get(0, 2).style.bold)


class TestGaugeTabsPopup(unittest.TestCase):
    def test_gauge_fill(self):
        b = render(Gauge(0.5, label=""), 10, 1)
        filled = [b.get(x, 0).bg for x in range(10)]
        self.assertEqual(sum(1 for c in filled if c != Color(50, 50, 60)), 5)

    def test_gauge_label_default(self):
        self.assertIn("50%", render(Gauge(0.5), 10, 1).to_lines()[0])

    def test_gauge_clamps(self):
        self.assertEqual(Gauge(5).ratio, 1.0)
        self.assertEqual(Gauge.percent(25).ratio, 0.25)

    def test_tabs(self):
        b = render(Tabs(["A", "B"], selected=1), 12, 1)
        self.assertEqual(b.to_lines()[0].strip(), "A │ B")
        self.assertTrue(b.get(5, 0).style.underline)

    def test_popup_centered(self):
        p = Popup(Paragraph("hi"), 8, 3, title="T")
        b = render(p, 20, 7)
        self.assertEqual(p.popup_area(Rect(0, 0, 20, 7)), Rect(6, 2, 8, 3))
        self.assertEqual(b.get(6, 2).char, "╭")
        self.assertEqual(b.get(7, 3).char, "h")


class TestExtensions(unittest.TestCase):
    def test_tilemap_bfs(self):
        m = TileMap(5, 3, layers=1)
        floor, wall = Tile("."), Tile("#", walkable=False)
        m.fill_rect(Rect(0, 0, 5, 3), floor)
        for y in (0, 1):
            m.set_tile(2, y, wall)
        path = m.find_path((0, 0), (4, 0))
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (4, 0))
        self.assertEqual(len(path), 9)  # duvarin altindan dolanir
        m.set_tile(2, 2, wall)
        self.assertIsNone(m.find_path((0, 0), (4, 0)))
        self.assertIsNone(m.find_path((0, 0), (2, 1)))

    def test_tilemap_render_layers(self):
        m = TileMap(3, 1)
        m.set_tile(0, 0, Tile("."), 0)
        m.set_tile(0, 0, Tile("@"), 1)
        self.assertEqual(render(m, 3, 1).get(0, 0).char, "@")

    def test_tree(self):
        t = Tree([TreeNode("root", [TreeNode("a"), TreeNode("b", [TreeNode("c")])])])
        self.assertEqual(len(t.visible()), 1)
        t.expand()
        self.assertEqual(len(t.visible()), 3)
        t.move(2)
        t.toggle()
        self.assertEqual([n.label for n, _ in t.visible()], ["root", "a", "b", "c"])
        t.collapse()
        t.selected = 0
        t.collapse()
        self.assertEqual(len(t.visible()), 1)
        t.toggle()
        self.assertIn("▼ root", render(t, 20, 4).to_lines()[0])

    def test_particles_lifecycle(self):
        fx = ParticleFX(seed=1)
        fx.burst(5, 5, 20, colors=[Color(255, 0, 0)], life=0.5)
        self.assertEqual(len(fx.particles), 20)
        b = render(fx, 12, 12)
        self.assertTrue(any(c.char != " " for row in b.cells for c in row))
        fx.update(1.0)
        self.assertEqual(fx.particles, [])

    def test_shake_and_glitch(self):
        b = Buffer(4, 2)
        b.put_str(0, 0, "abcd")
        shake_buffer(b, 1, 1)
        self.assertEqual(b.to_lines(), ["    ", " abc"])
        b.put_str(0, 0, "wxyz")
        glitch_buffer(b, 1.0, random.Random(0))
        self.assertEqual(sorted(b.to_lines()[0]), sorted("wxyz"))

    def test_fx_shake_resets(self):
        fx = ParticleFX(seed=2)
        fx.shake(3, 0.1)
        fx.update(0.05)
        fx.update(0.1)
        self.assertEqual(fx.shake_offset, (0, 0))


class TestTextInputState(unittest.TestCase):
    def test_insert_space_and_cursor_navigation(self):
        st = TextInputState()
        for ch in "ab":
            self.assertTrue(st.handle_key(ch))
        self.assertTrue(st.handle_key("space"))
        st.insert("cd")
        self.assertEqual(st.text, "ab cd")
        self.assertEqual(st.cursor, 5)
        self.assertTrue(st.handle_key("home"))
        self.assertEqual(st.cursor, 0)
        self.assertTrue(st.handle_key("left"))
        self.assertEqual(st.cursor, 0)
        self.assertTrue(st.handle_key("right"))
        self.assertEqual(st.cursor, 1)
        self.assertTrue(st.handle_key("X"))
        self.assertEqual(st.text, "aXb cd")
        self.assertTrue(st.handle_key("end"))
        self.assertEqual(st.cursor, 6)
        self.assertTrue(st.handle_key("right"))
        self.assertEqual(st.cursor, 6)

    def test_backspace_delete_and_clear(self):
        st = TextInputState("abcd", cursor=2)
        self.assertTrue(st.handle_key("backspace"))
        self.assertEqual((st.text, st.cursor), ("acd", 1))
        self.assertTrue(st.handle_key("delete"))
        self.assertEqual((st.text, st.cursor), ("ad", 1))
        st.handle_key("home")
        self.assertTrue(st.handle_key("backspace"))
        self.assertEqual((st.text, st.cursor), ("ad", 0))
        st.handle_key("end")
        self.assertTrue(st.handle_key("delete"))
        self.assertEqual((st.text, st.cursor), ("ad", 2))
        st.clear()
        self.assertEqual((st.text, st.cursor), ("", 0))

    def test_unsupported_keys_unfocused_and_bounds(self):
        st = TextInputState("hi", cursor=99)
        self.assertEqual(st.cursor, 2)
        for key in ("enter", "esc", "tab", "up", "down", "\n", "", "ctrl+c"):
            self.assertFalse(st.handle_key(key))
        self.assertEqual(st.text, "hi")
        st.focused = False
        self.assertFalse(st.handle_key("a"))
        self.assertFalse(st.handle_key("backspace"))
        self.assertEqual(st.text, "hi")
        st = TextInputState("hi", cursor=-5)
        self.assertEqual(st.cursor, 0)


class TestTextInput(unittest.TestCase):
    def test_placeholder_and_focus_cursor(self):
        st = TextInputState(focused=True)
        w = TextInput(st, placeholder="Ara...")
        b = render(w, 10, 1)
        self.assertEqual(b.to_lines()[0], "Ara...    ")
        self.assertEqual(b.get(0, 0).bg, Color(255, 215, 80))
        self.assertEqual(b.get(0, 0).fg, Color(10, 8, 22))
        self.assertTrue(b.get(0, 0).style.bold)
        self.assertEqual(b.get(1, 0).fg, Color(130, 125, 160))
        self.assertTrue(b.get(1, 0).style.dim)

        st.focused = False
        b2 = render(w, 10, 1)
        self.assertIsNone(b2.get(0, 0).bg)
        self.assertEqual(b2.get(0, 0).fg, Color(130, 125, 160))

    def test_horizontal_scroll_keeps_cursor_visible(self):
        st = TextInputState("abcdefghij", cursor=10, focused=True)
        w = TextInput(st)
        b = render(w, 5, 1)
        self.assertEqual(b.to_lines()[0], "ghij ")
        self.assertEqual(b.get(4, 0).bg, Color(255, 215, 80))
        for _ in range(5):
            st.handle_key("left")
        self.assertEqual(st.cursor, 5)
        b2 = render(w, 5, 1)
        self.assertEqual(b2.to_lines()[0], "fghij")
        self.assertEqual(b2.get(0, 0).char, "f")
        self.assertEqual(b2.get(0, 0).bg, Color(255, 215, 80))

    def test_block_clip_and_empty_area(self):
        st = TextInputState("hello", cursor=2, focused=True)
        w = TextInput(st, block=Block(ROUNDED, "Ad"))
        b = Buffer(12, 5)
        b.fill(b.area, ".")
        w.render(Rect(1, 1, 9, 3), b)
        lines = b.to_lines()
        self.assertEqual(lines[0], "." * 12)
        self.assertEqual(lines[1], ".╭ Ad ───╮..")
        self.assertEqual(lines[2], ".│hello  │..")
        self.assertEqual(lines[3], ".╰───────╯..")
        self.assertEqual(b.get(4, 2).char, "l")
        self.assertEqual(b.get(4, 2).bg, Color(255, 215, 80))

        before = b.to_lines()
        w.render(Rect(0, 0, 0, 3), b)
        w.render(Rect(0, 0, 3, 0), b)
        self.assertEqual(b.to_lines(), before)


class TestScrollbar(unittest.TestCase):
    def test_vertical_positions_and_clip(self):
        for off, thumb_rows in ((0, {0, 1}), (40, {4, 5}), (80, {8, 9})):
            b = Buffer(5, 10)
            b.fill(b.area, ".")
            Scrollbar(total=100, offset=off, visible=20).render(b.area, b)
            for y in range(10):
                self.assertEqual(b.get(0, y).char, ".")
                expected = "█" if y in thumb_rows else "│"
                self.assertEqual(b.get(4, y).char, expected)
                if y in thumb_rows:
                    self.assertEqual(b.get(4, y).fg, Color(255, 215, 80))
                else:
                    self.assertEqual(b.get(4, y).fg, Color(90, 80, 140))

    def test_horizontal_orientation(self):
        b = Buffer(10, 3)
        b.fill(b.area, ".")
        Scrollbar(total=100, offset=80, visible=20, orientation="horizontal",
                  track_char="─").render(b.area, b)
        self.assertEqual(b.to_lines()[0], "." * 10)
        self.assertEqual(b.to_lines()[1], "." * 10)
        self.assertEqual(b.to_lines()[2], "────────██")

    def test_edge_cases(self):
        b = render(Scrollbar(total=5, offset=0, visible=10), 2, 4)
        self.assertEqual([b.get(1, y).char for y in range(4)], ["█"] * 4)

        b_zero = render(Scrollbar(total=0, offset=0, visible=5), 2, 4)
        self.assertEqual([b_zero.get(1, y).char for y in range(4)], ["│"] * 4)

        b_empty = Buffer(4, 4)
        Scrollbar(10, 0, 2).render(Rect(0, 0, 0, 4), b_empty)
        self.assertEqual(b_empty.to_lines(), ["    "] * 4)


if __name__ == "__main__":
    unittest.main()
