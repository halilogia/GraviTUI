import io
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from gravitui.core import MOUSE_OFF, MOUSE_ON, parse_sgr_mouse
from gravitui.core.terminal import Terminal, terminal_size, translate_key, enable_windows_vt


class _FakeStdin:
    def __init__(self, data):
        self._data = data
        self._pos = 0

    def has_data(self):
        return self._pos < len(self._data)

    def read(self, n=1):
        if self._pos >= len(self._data):
            return ""
        ch = self._data[self._pos]
        self._pos += 1
        return ch


class TestTerminal(unittest.TestCase):
    def test_terminal_properties(self):
        term = Terminal()
        w, h = term.size()
        self.assertIsInstance(w, int)
        self.assertIsInstance(h, int)
        self.assertGreater(w, 0)
        self.assertGreater(h, 0)
        self.assertEqual(term.width, w)
        self.assertEqual(term.height, h)

    def test_mocked_terminal_size(self):
        with patch("gravitui.core.terminal.terminal_size", return_value=(120, 40)):
            term = Terminal()
            self.assertEqual(term.width, 120)
            self.assertEqual(term.height, 40)
            self.assertEqual(term.size(), (120, 40))

    def test_terminal_write(self):
        stream = io.StringIO()
        term = Terminal(out=stream)
        term.write("test_output")
        self.assertEqual(stream.getvalue(), "test_output")

    def test_terminal_enter_leave(self):
        stream = io.StringIO()
        term = Terminal(out=stream)
        term.enter()
        self.assertTrue(term._active)
        term.leave()
        self.assertFalse(term._active)
        output = stream.getvalue()
        self.assertIn("\x1b[?1049h", output)  # ALT_ON
        self.assertIn("\x1b[?1049l", output)  # ALT_OFF

    def test_poll_key_no_input(self):
        term = Terminal()
        # Non-blocking poll when no key is pressed returns None
        key = term.poll_key(timeout_ms=5)
        self.assertIsNone(key)

    def test_translate_key(self):
        self.assertEqual(translate_key("\r"), "enter")
        self.assertEqual(translate_key("\x1b"), "esc")
        self.assertEqual(translate_key("\x00", "H"), "up")
        self.assertEqual(translate_key("\xe0", "P"), "down")
        self.assertEqual(translate_key("a"), "a")
        self.assertEqual(translate_key("\x1b[A"), "up")
        self.assertEqual(translate_key("\x1b[3~"), "delete")
        self.assertEqual(translate_key("\x1b[<0;12;5M"), "\x1b[<0;12;5M")

    def test_poll_key_posix_reads_complete_csi_and_sgr_sequences(self):
        cases = [
            ("\x1b[A", "up"),
            ("\x1b[B", "down"),
            ("\x1b[C", "right"),
            ("\x1b[D", "left"),
            ("\x1b[H", "home"),
            ("\x1b[F", "end"),
            ("\x1b[3~", "delete"),
            ("\x1b[5~", "pageup"),
            ("\x1b[6~", "pagedown"),
            ("\x1b[<0;12;5M", "\x1b[<0;12;5M"),
            ("\x1b[<0;12;5m", "\x1b[<0;12;5m"),
            ("\x1b", "esc"),
        ]
        for raw, expected in cases:
            fake_stdin = _FakeStdin(raw)

            def fake_select(rlist, wlist, xlist, timeout=None, _stdin=fake_stdin):
                return ([rlist[0]] if _stdin.has_data() else [], [], [])

            with (patch("gravitui.core.terminal.os.name", "posix"),
                  patch("gravitui.core.terminal.sys.stdin", fake_stdin),
                  patch("select.select", side_effect=fake_select)):
                term = Terminal()
                self.assertEqual(term.poll_key(), expected)

    def test_poll_key_windows_vt_sequences(self):
        class _FakeMsvcrt:
            def __init__(self, data):
                self._data = data
                self._pos = 0

            def kbhit(self):
                return self._pos < len(self._data)

            def getwch(self):
                ch = self._data[self._pos]
                self._pos += 1
                return ch

        for raw, expected in (
            ("\x1b[A", "up"),
            ("\x1b[<0;12;5M", "\x1b[<0;12;5M"),
            ("\xe0H", "up"),
        ):
            fake_msvcrt = _FakeMsvcrt(raw)
            with (patch("gravitui.core.terminal.os.name", "nt"),
                  patch.dict("sys.modules", {"msvcrt": fake_msvcrt})):
                self.assertEqual(Terminal().poll_key(), expected)

    def test_sgr_mouse_sequences_on_terminal(self):
        self.assertEqual(MOUSE_ON, "\x1b[?1000h\x1b[?1006h")
        self.assertEqual(MOUSE_OFF, "\x1b[?1006l\x1b[?1000l")

        stream_no_mouse = io.StringIO()
        term_no_mouse = Terminal(out=stream_no_mouse, mouse=False)
        term_no_mouse.enter()
        term_no_mouse.leave()
        self.assertNotIn(MOUSE_ON, stream_no_mouse.getvalue())
        self.assertNotIn(MOUSE_OFF, stream_no_mouse.getvalue())

        stream = io.StringIO()
        term = Terminal(out=stream, mouse=True)
        term.enter()
        self.assertIn(MOUSE_ON, stream.getvalue())
        term.leave()
        self.assertIn(MOUSE_OFF, stream.getvalue())

    def test_parse_sgr_mouse(self):
        self.assertEqual(parse_sgr_mouse("\x1b[<0;1;1M"), ("mouse:left", 0, 0))
        self.assertEqual(parse_sgr_mouse("\x1b[<1;5;3M"), ("mouse:middle", 4, 2))
        self.assertEqual(parse_sgr_mouse("\x1b[<2;12;8M"), ("mouse:right", 11, 7))
        self.assertEqual(parse_sgr_mouse("\x1b[<0;10;20m"), ("mouse:release", 9, 19))
        self.assertEqual(parse_sgr_mouse("\x1b[<2;10;20m"), ("mouse:release", 9, 19))
        self.assertEqual(parse_sgr_mouse("\x1b[<3;4;5M"), ("mouse:release", 3, 4))
        self.assertEqual(parse_sgr_mouse("\x1b[<64;15;6M"), ("mouse:scroll_up", 14, 5))
        self.assertEqual(parse_sgr_mouse("\x1b[<65;15;6M"), ("mouse:scroll_down", 14, 5))
        self.assertEqual(parse_sgr_mouse("\x1b[<4;2;3M"), ("mouse:left", 1, 2))
        self.assertEqual(parse_sgr_mouse("\x1b[<80;2;3M"), ("mouse:scroll_up", 1, 2))
        self.assertEqual(parse_sgr_mouse("\x1b[<35;7;9M"), ("mouse:move", 6, 8))
        for bad in ("", "a", "\x1b[A", "\x1b[<0;1;1", "\x1b[<x;1;1M", "\x1b[<0;1;1Mextra"):
            self.assertIsNone(parse_sgr_mouse(bad))

    def test_posix_termios_save_and_restore(self):
        saved_attrs = ["orig_termios"]
        mock_termios = MagicMock()
        mock_termios.TCSADRAIN = 1
        mock_termios.tcgetattr.return_value = saved_attrs
        mock_tty = MagicMock()
        fake_stdin = SimpleNamespace(isatty=lambda: True, fileno=lambda: 7)
        stream = io.StringIO()

        with (patch("gravitui.core.terminal.os.name", "posix"),
              patch("gravitui.core.terminal.sys.stdin", fake_stdin),
              patch("gravitui.core.terminal.termios", mock_termios),
              patch("gravitui.core.terminal.tty", mock_tty)):
            term = Terminal(out=stream)
            term.enter()
            term.enter()  # idempotent save: should not overwrite saved_attrs
            mock_termios.tcgetattr.assert_called_once_with(7)
            self.assertEqual(mock_tty.setraw.call_count, 2)
            term.leave()
            term.leave()  # idempotent restore
            mock_termios.tcsetattr.assert_called_once_with(7, 1, saved_attrs)

    def test_posix_headless_and_error_safe(self):
        mock_termios = MagicMock()
        mock_tty = MagicMock()
        headless_stdin = SimpleNamespace(isatty=lambda: False, fileno=lambda: 0)
        with (patch("gravitui.core.terminal.os.name", "posix"),
              patch("gravitui.core.terminal.sys.stdin", headless_stdin),
              patch("gravitui.core.terminal.termios", mock_termios),
              patch("gravitui.core.terminal.tty", mock_tty)):
            term = Terminal(out=io.StringIO())
            term.enter()
            term.leave()
            mock_termios.tcgetattr.assert_not_called()
            mock_tty.setraw.assert_not_called()

        broken_termios = MagicMock()
        broken_termios.tcgetattr.side_effect = OSError("not a tty")
        tty_stdin = SimpleNamespace(isatty=lambda: True, fileno=lambda: 0)
        with (patch("gravitui.core.terminal.os.name", "posix"),
              patch("gravitui.core.terminal.sys.stdin", tty_stdin),
              patch("gravitui.core.terminal.termios", broken_termios),
              patch("gravitui.core.terminal.tty", mock_tty)):
            term = Terminal(out=io.StringIO())
            term.enter()
            term.leave()
            self.assertFalse(term._active)


if __name__ == "__main__":
    unittest.main()
