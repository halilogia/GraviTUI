"""Headless testler: yeni tasinan TUI uygulamalari ve ortak motor uyumu."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from gravitui import Buffer
from apps.github_disk.main import GitHubDiskApp
from apps.github_disk.scanner import FolderNode, JunkEntry, ScanResult
from apps.repo_guard.main import RepoGuardApp, export_markdown
from apps.repo_guard.scanner import Finding, RepoReport

ROOT = Path(__file__).resolve().parent.parent


def _row(buf: Buffer, y: int) -> str:
    return "".join(buf.get(x, y).char for x in range(buf.width))


class TestGitHubDiskApp(unittest.TestCase):
    def _sample_result(self, root_path: Path) -> ScanResult:
        root = FolderNode(name="GitHub", path=root_path, size_bytes=2000, file_count=10)
        child = FolderNode(
            name="node_modules",
            path=root_path / "node_modules",
            size_bytes=1500,
            file_count=8,
            parent=root,
            is_junk=True,
            junk_category="node",
        )
        root.children["node_modules"] = child
        junk = [
            JunkEntry(
                name="node_modules",
                category="node",
                path=child.path,
                size_bytes=1500,
                file_count=8,
                node=child,
            )
        ]
        return ScanResult(root=root, junk_entries=junk, all_folders=[root, child], duration_seconds=0.1)

    def test_render_and_tabs_and_modal(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            app = GitHubDiskApp(p, auto_scan=False)
            app.apply_result(self._sample_result(p))
            buf = Buffer(100, 30)
            app.draw(buf, 0.016)
            self.assertIn("GitHub Disk", _row(buf, 0))
            # Gereksiz sekmesi + secim + modal
            app.on_key("2")
            app.on_key("space")
            self.assertEqual(len(app.selected_junk), 1)
            app.on_key("d")
            self.assertIsNotNone(app.modal_targets)
            app.draw(buf, 0.016)
            app.on_key("esc")
            self.assertIsNone(app.modal_targets)
            # Filtre modu
            app.on_key("/")
            self.assertTrue(app.filter_active)
            app.on_key("n")
            app.on_key("esc")
            self.assertFalse(app.filter_active)
            # Cikis
            self.assertTrue(app.on_key("q"))


class TestRepoGuardApp(unittest.TestCase):
    def _sample_reports(self, root_path: Path):
        f1 = Finding(severity="CRIT", category="SECRET", rule="api_key", path="a.py", line=3, snippet="sk-***", source="wt")
        return [
            RepoReport(name="demo-crit", path=root_path / "demo-crit", files_scanned=5, findings=[f1]),
            RepoReport(name="demo-clean", path=root_path / "demo-clean", files_scanned=2, findings=[]),
        ]

    def test_render_filter_and_export(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            app = RepoGuardApp(p, auto_scan=False)
            app.apply_reports(self._sample_reports(p))
            buf = Buffer(100, 30)
            app.draw(buf, 0.016)
            self.assertIn("RepoGuard", _row(buf, 0))
            app.on_key("f")  # CRIT/WARN
            self.assertEqual(len(app._visible_reports()), 1)
            out_md = p / "out.md"
            export_markdown(app.reports, out_md)
            self.assertTrue(out_md.exists())
            self.assertIn("demo-crit", out_md.read_text(encoding="utf-8"))
            self.assertTrue(app.on_key("q"))


class TestSharedEngineMigration(unittest.TestCase):
    def test_legacy_apps_use_gravitui_terminal(self) -> None:
        for rel in ("apps/monopoly/main.py", "apps/office_manager/main.py", "apps/rpg_dice/main.py"):
            src = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("from gravitui import", src, f"{rel} should import gravitui")
            self.assertNotIn("import msvcrt", src, f"{rel} should not import raw msvcrt")


if __name__ == "__main__":
    unittest.main()
