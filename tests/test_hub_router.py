"""Headless unit tests for single-process GraviTUI Hub router (run_hub.py)."""
from __future__ import annotations

import ast
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import run_hub


class TestHubRouter(unittest.TestCase):
    def _make_item(self, tmpdir: str, filename: str, source: str, item_id: str = "dummy"):
        path = os.path.join(tmpdir, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(source)
        return {
            "id": item_id,
            "num": "99",
            "category": "apps",
            "title": "Dummy App",
            "path": path,
            "cwd": tmpdir,
            "desc": "Temporary test module",
        }

    def test_no_subprocess_import(self):
        hub_path = os.path.join(ROOT, "run_hub.py")
        with open(hub_path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=hub_path)

        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])

        self.assertNotIn("subprocess", imported)
        self.assertNotIn("subprocess", vars(run_hub))

    def test_run_target_executes_in_process_and_restores_state(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            marker = os.path.join(tmpdir, "marker.json")
            item = self._make_item(
                tmpdir,
                "dummy_main.py",
                f"""
import json, os, sys

def main():
    os.chdir({tmpdir!r})
    sys.path.insert(0, "C:/__dummy_hub_test_path__")
    sys.argv.append("--mutated-by-app")
    with open({marker!r}, "w", encoding="utf-8") as f:
        json.dump({{"pid": os.getpid(), "cwd": os.getcwd(), "argv0": sys.argv[0]}}, f)
""",
                item_id="dummy_main",
            )

            orig_cwd = os.getcwd()
            orig_path = list(sys.path)
            orig_argv = list(sys.argv)

            buf = io.StringIO()
            with redirect_stdout(buf):
                ok = run_hub.run_target(item)

            self.assertTrue(ok)
            self.assertEqual(os.getcwd(), orig_cwd)
            self.assertEqual(sys.path, orig_path)
            self.assertEqual(sys.argv, orig_argv)
            self.assertNotIn("_gravitui_hub_dummy_main", sys.modules)

            with open(marker, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["pid"], os.getpid())
            self.assertEqual(os.path.normcase(os.path.abspath(data["cwd"])),
                             os.path.normcase(os.path.abspath(tmpdir)))
            self.assertEqual(os.path.normcase(os.path.abspath(data["argv0"])),
                             os.path.normcase(os.path.abspath(item["path"])))

    def test_run_target_supports_main_with_argv_and_run_entrypoint(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            marker_argv = os.path.join(tmpdir, "argv.txt")
            item_argv = self._make_item(
                tmpdir,
                "dummy_argv.py",
                f"""
def main(argv):
    with open({marker_argv!r}, "w", encoding="utf-8") as f:
        f.write(f"argv={{argv!r}}")
""",
                item_id="dummy_argv",
            )
            with redirect_stdout(io.StringIO()):
                self.assertTrue(run_hub.run_target(item_argv))
            with open(marker_argv, "r", encoding="utf-8") as f:
                self.assertEqual(f.read(), "argv=[]")

            marker_run = os.path.join(tmpdir, "run.txt")
            item_run = self._make_item(
                tmpdir,
                "dummy_run.py",
                f"""
def run():
    with open({marker_run!r}, "w", encoding="utf-8") as f:
        f.write("ran")
""",
                item_id="dummy_run",
            )
            with redirect_stdout(io.StringIO()):
                self.assertTrue(run_hub.run_target(item_run))
            with open(marker_run, "r", encoding="utf-8") as f:
                self.assertEqual(f.read(), "ran")

    def test_run_target_catches_exceptions_and_returns_false(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            item = self._make_item(
                tmpdir,
                "dummy_boom.py",
                """
def main():
    raise RuntimeError("boom inside app")
""",
                item_id="dummy_boom",
            )

            orig_cwd = os.getcwd()
            orig_path = list(sys.path)
            orig_argv = list(sys.argv)

            buf = io.StringIO()
            with redirect_stdout(buf):
                ok = run_hub.run_target(item)

            self.assertFalse(ok)
            self.assertIn("boom inside app", buf.getvalue())
            self.assertEqual(os.getcwd(), orig_cwd)
            self.assertEqual(sys.path, orig_path)
            self.assertEqual(sys.argv, orig_argv)

    def test_run_target_handles_keyboard_interrupt_and_system_exit(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            item_kb = self._make_item(
                tmpdir,
                "dummy_kb.py",
                """
def main():
    raise KeyboardInterrupt()
""",
                item_id="dummy_kb",
            )
            with redirect_stdout(io.StringIO()):
                self.assertTrue(run_hub.run_target(item_kb))

            item_exit0 = self._make_item(
                tmpdir,
                "dummy_exit0.py",
                """
import sys
def main():
    sys.exit(0)
""",
                item_id="dummy_exit0",
            )
            with redirect_stdout(io.StringIO()):
                self.assertTrue(run_hub.run_target(item_exit0))

            item_exit1 = self._make_item(
                tmpdir,
                "dummy_exit1.py",
                """
import sys
def main():
    sys.exit(1)
""",
                item_id="dummy_exit1",
            )
            with redirect_stdout(io.StringIO()):
                self.assertFalse(run_hub.run_target(item_exit1))

    def test_disk_then_guard_no_scanner_collision(self):
        from unittest.mock import patch

        items_by_id = {it["id"]: it for it in run_hub.ITEMS}
        disk_item = items_by_id["disk"]
        guard_item = items_by_id["guard"]
        called = []

        def fake_invoke(module, path):
            called.append(module.__name__)
            return True

        with patch.object(run_hub, "_invoke_entrypoint", side_effect=fake_invoke):
            with redirect_stdout(io.StringIO()):
                self.assertTrue(run_hub.run_target(disk_item))
                self.assertNotIn("scanner", sys.modules)
                self.assertTrue(run_hub.run_target(guard_item))
                self.assertNotIn("scanner", sys.modules)

        self.assertEqual(called, ["apps.github_disk.main", "apps.repo_guard.main"])

    def test_items_all_exist_on_disk(self):
        self.assertGreater(len(run_hub.ITEMS), 0)
        for it in run_hub.ITEMS:
            self.assertTrue(os.path.exists(it["path"]), f"Missing item path: {it['path']}")

    def test_cli_list_flag(self):
        orig_argv = list(sys.argv)
        buf = io.StringIO()
        try:
            sys.argv = ["run_hub.py", "--list"]
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    run_hub.main()
            self.assertEqual(ctx.exception.code, 0)
            out = buf.getvalue()
            self.assertIn("UYGULAMALAR (apps/)", out)
            self.assertIn("DEMOLAR (examples/)", out)
        finally:
            sys.argv[:] = orig_argv


if __name__ == "__main__":
    unittest.main()
