"""Headless unit tests for apps/claude_agent_tree (zero pip dependencies)."""
import ast
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from gravitui import Buffer, DiffWriter, Rect
from apps.claude_agent_tree.main import handle_key
from apps.claude_agent_tree.state.store import AppStore
from apps.claude_agent_tree.tui.advisor_view import render_advisor
from apps.claude_agent_tree.tui.dashboard import build_dashboard_layout, render_dashboard
from apps.claude_agent_tree.tui.flow_view import render_flow_tree
from apps.claude_agent_tree.tui.header import render_header
from apps.claude_agent_tree.tui.log_view import render_session_logs
from apps.claude_agent_tree.tui.prompt_view import render_prompt_bar

APP_DIR = os.path.dirname(os.path.abspath(__file__))


def _imports_in_file(path: str):
    with open(path, "r", encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    mods = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.append(node.module)
    return mods


class TestZeroDependencies(unittest.TestCase):
    def test_no_rich_imports_in_main_and_tui(self):
        tui_dir = os.path.join(APP_DIR, "tui")
        targets = [os.path.join(APP_DIR, "main.py")]
        for name in sorted(os.listdir(tui_dir)):
            if name.endswith(".py"):
                targets.append(os.path.join(tui_dir, name))

        for path in targets:
            for mod in _imports_in_file(path):
                self.assertFalse(
                    mod == "rich" or mod.startswith("rich."),
                    f"Forbidden rich import {mod!r} found in {path}",
                )

    def test_no_random_in_store(self):
        store_path = os.path.join(APP_DIR, "state", "store.py")
        mods = _imports_in_file(store_path)
        self.assertNotIn("random", mods)


class TestAppStoreLiveState(unittest.TestCase):
    def test_loads_real_antigravity_state_json(self):
        store = AppStore()
        self.assertEqual(store.agent_state.model_name, "Gemini 3.8 Flash High")
        self.assertEqual(store.agent_state.session_title, "Antigravity")
        self.assertEqual(store.agent_state.status, "ONLINE")
        self.assertIn("ONLINE", store.agent_state.role_description)

    def test_tails_last_8_lines_and_refreshes_on_tick(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_path = os.path.join(tmp, "antigravity_state.json")
            log_path = os.path.join(tmp, "live_feed.log")

            with open(state_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "host_name": "TestHost",
                        "host_model": "Claude Opus 5.5",
                        "status": "DISPATCHING",
                        "last_updated": "2026-11-21 01:00:00",
                    },
                    f,
                )

            with open(log_path, "w", encoding="utf-8") as f:
                for i in range(1, 13):
                    f.write(f"[10:00:{i:02d}] [worker] message {i}\n")

            store = AppStore(state_file=state_path, log_file=log_path)
            self.assertEqual(store.agent_state.model_name, "Claude Opus 5.5")
            self.assertEqual(store.agent_state.session_title, "TestHost")
            self.assertEqual(store.agent_state.status, "DISPATCHING")
            self.assertEqual(len(store.logs), 8)
            self.assertEqual([e.message for e in store.logs], [f"message {i}" for i in range(5, 13)])
            self.assertEqual(store.logs[-1].time, "10:00:12")
            self.assertEqual(store.logs[-1].source, "worker")

            # Append a new line and update JSON, then tick_pulse()
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "host_name": "TestHost",
                        "host_model": "Gemini 4 Argon",
                        "status": "ONLINE",
                        "last_updated": "2026-11-21 01:05:00",
                    },
                    f,
                )
            with open(log_path, "a", encoding="utf-8") as f:
                f.write("[10:00:13] [jev] fork batch complete\n")

            store.tick_pulse()
            self.assertEqual(store.agent_state.model_name, "Gemini 4 Argon")
            self.assertEqual(store.agent_state.status, "ONLINE")
            self.assertEqual(len(store.logs), 8)
            self.assertEqual(store.logs[-1].source, "jev")
            self.assertEqual(store.logs[-1].message, "fork batch complete")

    def test_deterministic_trigger_mock_fork(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = AppStore(
                state_file=os.path.join(tmp, "missing.json"),
                log_file=os.path.join(tmp, "missing.log"),
            )
            store.trigger_mock_fork()
            self.assertEqual(store.fork_metrics.forks_count, "1,323")
            self.assertEqual(store.status_pills["jev"], "1,323 forks")
            self.assertEqual(store.logs[-1].source, "jev")


class TestDashboardRendering(unittest.TestCase):
    def test_render_dashboard_populates_120x38_buffer(self):
        store = AppStore()
        buf = Buffer(120, 38)
        render_dashboard(store, buf)

        lines = buf.to_lines()
        full_text = "\n".join(lines)
        self.assertIn("CLAUDE CODE AGENT TREE", full_text)
        self.assertIn("[GraviTUI]", full_text)
        self.assertIn("Advisor", full_text)
        self.assertIn("FABLE 5.1", full_text)
        self.assertIn("before done", full_text)
        self.assertIn("Gemini 3.8 Flash High", full_text)
        self.assertIn("Antigravity", full_text)
        self.assertIn("JEV", full_text)
        self.assertIn("worker", full_text)
        self.assertIn("explorer", full_text)
        self.assertIn("researcher", full_text)
        self.assertIn("session log", full_text)
        self.assertIn("claude --advisor fable", full_text)
        self.assertIn("1,320 forks", full_text)

        # Ensure cells carry 24-bit TrueColor styling and DiffWriter emits valid ANSI
        styled_cells = sum(
            1 for row in buf.cells for c in row if c.bg is not None or c.fg is not None
        )
        self.assertGreater(styled_cells, 1000)
        ansi = DiffWriter().render(buf)
        self.assertIn(";38;2;", ansi)
        self.assertIn(";48;2;", ansi)

    def test_build_dashboard_layout_returns_buffer(self):
        store = AppStore()
        buf = build_dashboard_layout(store, 120, 38)
        self.assertIsInstance(buf, Buffer)
        self.assertEqual((buf.width, buf.height), (120, 38))
        self.assertIn("FABLE 5.1", "\n".join(buf.to_lines()))

    def test_compact_and_empty_buffers_are_safe(self):
        store = AppStore()
        for w, h in ((80, 28), (50, 18), (10, 5), (0, 0)):
            buf = Buffer(w, h)
            render_dashboard(store, buf)

        empty_buf = Buffer(20, 10)
        empty_rect = Rect(0, 0, 0, 0)
        render_header(store, empty_rect, empty_buf)
        render_advisor(store.advisor_state, empty_rect, empty_buf)
        render_flow_tree(store, empty_rect, empty_buf)
        render_session_logs(store.logs, empty_rect, empty_buf)
        render_prompt_bar(store, empty_rect, empty_buf)

    def test_handle_key_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_path = os.path.join(tmp, "state.json")
            log_path = os.path.join(tmp, "feed.log")
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump({"host_model": "Model-A", "status": "ONLINE"}, f)
            with open(log_path, "w", encoding="utf-8") as f:
                f.write("[12:00:00] [fable] initial\n")

            store = AppStore(state_file=state_path, log_file=log_path)
            self.assertFalse(handle_key(store, "q"))
            self.assertFalse(handle_key(store, "Q"))
            self.assertFalse(handle_key(store, "esc"))

            self.assertFalse(store.paused)
            self.assertTrue(handle_key(store, "space"))
            self.assertTrue(store.paused)
            self.assertEqual(store.subagents[0].status, "paused")

            first_phase = store.advisor_state.active_phase
            self.assertTrue(handle_key(store, "a"))
            self.assertNotEqual(store.advisor_state.active_phase, first_phase)

            with open(log_path, "a", encoding="utf-8") as f:
                f.write("[12:00:05] [worker] refreshed line\n")
            self.assertTrue(handle_key(store, "r"))
            self.assertEqual(store.logs[-1].message, "refreshed line")


if __name__ == "__main__":
    unittest.main()
