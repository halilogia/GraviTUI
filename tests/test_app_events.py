"""Headless unit tests for gravitui.App event loop (Phase 2)."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from gravitui.app import App
from gravitui.core.terminal import Terminal


class _FakeTerminal:
    def __init__(self, sizes, keys, mouse=False):
        self._sizes = list(sizes)
        self._size_idx = 0
        self._keys = list(keys)
        self.mouse = mouse
        self.entered = False
        self.left = False

    def __enter__(self):
        self.entered = True
        return self

    def __exit__(self, *exc):
        self.left = True

    def size(self):
        if self._size_idx < len(self._sizes):
            sz = self._sizes[self._size_idx]
            self._size_idx += 1
            return sz
        return self._sizes[-1]

    def poll_key(self):
        if self._keys:
            return self._keys.pop(0)
        return None


class _FakeDiffWriter:
    def __init__(self, out):
        self.out = out
        self.invalidated = 0
        self.flushed = 0

    def invalidate(self):
        self.invalidated += 1

    def flush(self, buf):
        self.flushed += 1


class TestAppEvents(unittest.TestCase):
    def test_backwards_compatible_init(self):
        calls = []
        app = App(lambda buf, dt: None, lambda k: calls.append(k) or False)
        self.assertIsNone(app.on_mouse)
        self.assertIsNone(app.on_resize)
        self.assertFalse(app.mouse)
        self.assertAlmostEqual(app.frame_time, 1.0 / 60)
        self.assertFalse(app.dispatch_event("a"))
        self.assertEqual(calls, ["a"])

    def test_dispatch_normal_keys_and_ctrl_c(self):
        seen = []

        def on_key(k):
            seen.append(k)
            return k == "q"

        app = App(lambda buf, dt: None, on_key=on_key)
        self.assertFalse(app.dispatch_event("x"))
        self.assertTrue(app.dispatch_event("q"))
        self.assertTrue(app.dispatch_event("ctrl+c"))
        # ctrl+c should short-circuit before calling on_key
        self.assertEqual(seen, ["x", "q"])

    def test_dispatch_sgr_mouse_event(self):
        mouse_events = []
        key_events = []

        def on_mouse(event, x, y):
            mouse_events.append((event, x, y))
            return event == "mouse:right"

        app = App(
            lambda buf, dt: None,
            on_key=lambda k: key_events.append(k) or False,
            on_mouse=on_mouse,
        )
        self.assertFalse(app.dispatch_event("\x1b[<0;12;5M"))
        self.assertEqual(mouse_events, [("mouse:left", 11, 4)])
        self.assertEqual(key_events, [])

        # Returning True from on_mouse signals exit
        self.assertTrue(app.dispatch_event("\x1b[<2;3;4M"))
        self.assertEqual(mouse_events[-1], ("mouse:right", 2, 3))

    def test_dispatch_csi_arrow_keys(self):
        seen = []

        def on_key(k):
            seen.append(k)
            return k == "q"

        app = App(lambda buf, dt: None, on_key=on_key)
        self.assertFalse(app.dispatch_event("up"))
        self.assertFalse(app.dispatch_event("down"))
        self.assertFalse(app.dispatch_event("left"))
        self.assertFalse(app.dispatch_event("right"))
        self.assertTrue(app.dispatch_event("q"))
        self.assertEqual(seen, ["up", "down", "left", "right", "q"])

    def test_poll_key_sequences_dispatch_without_fragmentation(self):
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

        keys, mouse = [], []
        app = App(
            lambda buf, dt: None,
            on_key=lambda k: keys.append(k) or False,
            on_mouse=lambda ev, x, y: mouse.append((ev, x, y)) or False,
        )

        for raw in ("\x1b[A", "\x1b[<0;12;5M"):
            fake_stdin = _FakeStdin(raw)

            def fake_select(rlist, wlist, xlist, timeout=None, _stdin=fake_stdin):
                return ([rlist[0]] if _stdin.has_data() else [], [], [])

            with (patch("gravitui.core.terminal.os.name", "posix"),
                  patch("gravitui.core.terminal.sys.stdin", fake_stdin),
                  patch("select.select", side_effect=fake_select)):
                key = Terminal().poll_key()
            app.dispatch_event(key)

        self.assertEqual(keys, ["up"])
        self.assertEqual(mouse, [("mouse:left", 11, 4)])

    def test_dispatch_unparsed_or_unhandled_mouse_ignored_not_leaked_to_on_key(self):
        keys = []
        app_no_mouse = App(lambda buf, dt: None, on_key=lambda k: keys.append(k) or False)
        self.assertFalse(app_no_mouse.dispatch_event("\x1b[<0;12;5M"))
        self.assertEqual(keys, [])

        mouse_events = []
        app_with_mouse = App(
            lambda buf, dt: None,
            on_key=lambda k: keys.append(k) or False,
            on_mouse=lambda ev, x, y: mouse_events.append((ev, x, y)) or False,
        )
        self.assertFalse(app_with_mouse.dispatch_event("\x1b[<bad"))
        self.assertEqual(mouse_events, [])
        self.assertEqual(keys, [])

    def test_run_on_resize_and_mouse_flag(self):
        resizes = []
        writers = []
        terminals = []

        def make_term(mouse=False):
            # Frame 1: (80, 24), poll_key returns None -> draw frame 1
            # Frame 2: (100, 30), poll_key returns "ctrl+c" -> exit after resize
            t = _FakeTerminal(sizes=[(80, 24), (100, 30)], keys=[None, "ctrl+c"], mouse=mouse)
            terminals.append(t)
            return t

        def make_writer(out):
            w = _FakeDiffWriter(out)
            writers.append(w)
            return w

        app = App(
            lambda buf, dt: None,
            on_mouse=lambda ev, x, y: False,
            on_resize=lambda w, h: resizes.append((w, h)),
            fps=1000,
        )
        with patch("gravitui.app.Terminal", side_effect=make_term), \
             patch("gravitui.app.DiffWriter", side_effect=make_writer), \
             patch("gravitui.app.time.sleep"):
            app.run()

        self.assertEqual(len(terminals), 1)
        self.assertTrue(terminals[0].mouse)
        self.assertTrue(terminals[0].entered)
        self.assertTrue(terminals[0].left)
        self.assertEqual(resizes, [(80, 24), (100, 30)])
        self.assertEqual(writers[0].invalidated, 2)
        self.assertEqual(writers[0].flushed, 1)

    def test_run_explicit_mouse_flag_without_callback(self):
        terminals = []

        def make_term(mouse=False):
            t = _FakeTerminal(sizes=[(80, 24)], keys=["ctrl+c"], mouse=mouse)
            terminals.append(t)
            return t

        app = App(lambda buf, dt: None, mouse=True)
        with patch("gravitui.app.Terminal", side_effect=make_term), \
             patch("gravitui.app.DiffWriter", side_effect=_FakeDiffWriter), \
             patch("gravitui.app.time.sleep"):
            app.run()

        self.assertTrue(terminals[0].mouse)


if __name__ == "__main__":
    unittest.main()
