"""RepoGuard TUI — Saf GraviTUI ortak motoru uzerinde calisan guvenlik tarayici.

Ham msvcrt/ANSI dongusu yerine `App`, `Buffer`, `Layout`, `Block`,
`ListWidget`, `Paragraph`, `Gauge` ve `Scrollbar` kullanir.
"""
from __future__ import annotations

import argparse
import os
import sys
import threading
from pathlib import Path
from typing import List, Optional, Sequence

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

try:
    from .scanner import Finding, RepoReport, scan_all
except ImportError:
    from scanner import Finding, RepoReport, scan_all

from gravitui import (
    App,
    Block,
    Buffer,
    CENTER,
    Color,
    DOUBLE,
    Fill,
    Gauge,
    HORIZONTAL,
    LEFT,
    Layout,
    Length,
    Line,
    ListState,
    ListWidget,
    Paragraph,
    Percentage,
    ROUNDED,
    Rect,
    Scrollbar,
    Span,
    Style,
    VERTICAL,
)

FILTERS = ["ALL", "CRIT/WARN", "SECRET", "PII", "HYGIENE"]
DEFAULT_ROOT = Path.home() / "Desktop" / "GitHub"

C_BG = Color(10, 8, 22)
C_PANEL = Color(18, 16, 36)
C_BORDER = Color(90, 80, 140)
C_GOLD = Color(255, 215, 80)
C_CYAN = Color(114, 224, 209)
C_BLUE = Color(124, 140, 255)
C_RED = Color(255, 92, 112)
C_YELLOW = Color(255, 196, 87)
C_GREEN = Color(115, 226, 167)
C_TEXT = Color(230, 230, 245)
C_MUTED = Color(140, 150, 170)
C_SEL_BG = Color(36, 45, 68)


def _filter_findings(findings: List[Finding], mode: str) -> List[Finding]:
    if mode == "ALL":
        return findings
    if mode == "CRIT/WARN":
        return [f for f in findings if f.severity in ("CRIT", "WARN")]
    return [f for f in findings if f.category == mode]


def export_markdown(reports: Sequence[RepoReport], out_path: Path) -> None:
    lines = ["# RepoGuard Security & Hygiene Report", ""]
    crit = sum(1 for r in reports if r.status == "CRIT")
    warn = sum(1 for r in reports if r.status == "WARN")
    clean = sum(1 for r in reports if r.status == "CLEAN")
    lines.append(f"- **Repos scanned:** {len(reports)} | **CRIT:** {crit} | **WARN:** {warn} | **CLEAN:** {clean}")
    lines.append("")
    for r in reports:
        if not r.findings:
            continue
        lines.append(f"## {r.name} (`{r.status}`)")
        for f in r.findings:
            loc = f"{f.path}:{f.line}" if f.line else f.path
            lines.append(f"- **[{f.severity}/{f.category}]** `{f.rule}` — `{loc}` ({f.source}): `{f.snippet}`")
        lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


class RepoGuardApp:
    """Terminalden bagimsiz RepoGuard durum ve cizim motoru."""

    def __init__(
        self,
        root: Path,
        include_history: bool = False,
        extra_names: Optional[List[str]] = None,
        auto_scan: bool = True,
    ):
        self.root = root.resolve()
        self.include_history = include_history
        self.extra_names = list(extra_names or [])
        self.reports: List[RepoReport] = []
        self.filter_idx = 0
        self.list_state = ListState(0)
        self.detail_scroll = 0
        self.status_msg = "Hazir."
        self.status_color = C_MUTED

        self._lock = threading.Lock()
        self.scanning = False
        self.scan_done = 0
        self.scan_total = 0
        self.scan_name = ""

        if auto_scan:
            self.start_scan()

    def start_scan(self) -> None:
        with self._lock:
            if self.scanning:
                return
            self.scanning = True
            self.scan_done = 0
            self.scan_total = 0
            self.scan_name = ""
            self.status_msg = f"Taraniyor (history={'ON' if self.include_history else 'OFF'})..."
            self.status_color = C_CYAN

        def on_prog(done: int, total: int, rep: RepoReport) -> None:
            with self._lock:
                self.scan_done = done
                self.scan_total = total
                self.scan_name = rep.name

        def worker() -> None:
            try:
                reps = scan_all(
                    self.root,
                    include_history=self.include_history,
                    extra_names=self.extra_names,
                    on_progress=on_prog,
                )
            except Exception as exc:
                with self._lock:
                    self.scanning = False
                    self.status_msg = f"Tarama hatasi: {exc}"
                    self.status_color = C_RED
                return
            self.apply_reports(reps)

        threading.Thread(target=worker, daemon=True).start()

    def apply_reports(self, reps: List[RepoReport]) -> None:
        crit = sum(1 for r in reps if r.status == "CRIT")
        warn = sum(1 for r in reps if r.status == "WARN")
        with self._lock:
            self.reports = reps
            self.scanning = False
            self.list_state.selected = 0
            self.list_state.offset = 0
            self.detail_scroll = 0
            self.status_msg = f"{len(reps)} repo tarandi | CRIT:{crit} WARN:{warn}"
            self.status_color = C_RED if crit else (C_YELLOW if warn else C_GREEN)

    def _visible_reports(self) -> List[RepoReport]:
        mode = FILTERS[self.filter_idx]
        return [r for r in self.reports if mode == "ALL" or _filter_findings(r.findings, mode)]

    def on_key(self, key: str) -> bool:
        if key in ("q", "Q", "ctrl+c"):
            return True
        vis = self._visible_reports()
        if key in ("up", "k"):
            self.list_state.move(-1, len(vis))
            self.detail_scroll = 0
        elif key in ("down", "j"):
            self.list_state.move(1, len(vis))
            self.detail_scroll = 0
        elif key in ("right", "pagedown", "page_down"):
            self.detail_scroll += 5
        elif key in ("left", "pageup", "page_up"):
            self.detail_scroll = max(0, self.detail_scroll - 5)
        elif key in ("f", "F"):
            self.filter_idx = (self.filter_idx + 1) % len(FILTERS)
            self.list_state.selected = 0
            self.list_state.offset = 0
            self.detail_scroll = 0
        elif key in ("h", "H"):
            self.include_history = not self.include_history
            self.start_scan()
        elif key in ("r", "R"):
            self.start_scan()
        elif key in ("e", "E") and self.reports:
            out = Path.cwd() / "repoguard-report.md"
            try:
                export_markdown(self.reports, out)
                self.status_msg = f"Rapor kaydedildi: {out.name}"
                self.status_color = C_GREEN
            except OSError as exc:
                self.status_msg = f"Rapor kaydedilemedi: {exc}"
                self.status_color = C_RED
        return False

    def draw(self, buf: Buffer, _dt: float) -> None:
        area = buf.area
        buf.fill(area, " ", Style(fg=C_TEXT, bg=C_BG))

        rows = Layout.split(area, VERTICAL, [Length(3), Fill(), Length(2)])

        # Baslik
        crit_n = sum(1 for r in self.reports if r.status == "CRIT")
        warn_n = sum(1 for r in self.reports if r.status == "WARN")
        clean_n = sum(1 for r in self.reports if r.status == "CLEAN")
        mode = FILTERS[self.filter_idx]
        hdr_block = Block(
            borders=DOUBLE,
            title="RepoGuard — Guvenlik & Hijyen Tarayici (GraviTUI)",
            border_style=Style(fg=C_CYAN, bg=C_PANEL),
            title_style=Style(fg=C_CYAN, bg=C_PANEL, bold=True),
        )
        hdr_block.render(rows[0], buf)
        if self.scanning:
            ratio = (self.scan_done / self.scan_total) if self.scan_total > 0 else 0.0
            Gauge(
                ratio=ratio,
                label=f"Taraniyor {self.scan_done}/{self.scan_total}: {self.scan_name}",
                bar_style=Style(fg=C_CYAN, bg=C_PANEL),
            ).render(hdr_block.inner(rows[0]), buf)
        else:
            hdr_line = Line([
                Span(f"Repos: {len(self.reports)}  ", Style(fg=C_TEXT, bg=C_PANEL, bold=True)),
                Span(f"CRIT: {crit_n}  ", Style(fg=C_RED, bg=C_PANEL, bold=True)),
                Span(f"WARN: {warn_n}  ", Style(fg=C_YELLOW, bg=C_PANEL, bold=True)),
                Span(f"CLEAN: {clean_n}  ", Style(fg=C_GREEN, bg=C_PANEL, bold=True)),
                Span(f"Filtre: {mode}  ", Style(fg=C_BLUE, bg=C_PANEL, bold=True)),
                Span(f"History: {'ON' if self.include_history else 'OFF'}", Style(fg=C_GOLD, bg=C_PANEL)),
            ])
            Paragraph([hdr_line], Style(fg=C_TEXT, bg=C_PANEL), align=CENTER).render(hdr_block.inner(rows[0]), buf)

        # Govde: Sol repo listesi, Sag bulgular
        cols = Layout.split(rows[1], HORIZONTAL, [Percentage(38), Fill()], spacing=1)
        vis = self._visible_reports()
        left_items = []
        for r in vis:
            sec, pii, hyg = r.counts()
            badge = f"{r.status:<5}"
            left_items.append(f"{badge} {r.name[:24]:<24} {sec}/{pii}/{hyg}")

        left_block = Block(
            borders=ROUNDED,
            title=f"Repolar ({len(vis)})",
            border_style=Style(fg=C_BORDER, bg=C_BG),
        )
        ListWidget(
            left_items,
            state=self.list_state,
            block=left_block,
            style=Style(fg=C_TEXT, bg=C_BG),
            highlight_style=Style(fg=C_GOLD, bg=C_SEL_BG, bold=True),
            highlight_symbol="> ",
        ).render(cols[0], buf)

        right_block = Block(
            borders=ROUNDED,
            title="Bulgular",
            border_style=Style(fg=C_BORDER, bg=C_BG),
        )
        if vis:
            idx = max(0, min(self.list_state.selected or 0, len(vis) - 1))
            cur_repo = vis[idx]
            findings = _filter_findings(cur_repo.findings, mode)
            right_block.title = f"{cur_repo.name} ({cur_repo.files_scanned} dosya, {len(findings)} bulgu)"
            right_block.render(cols[1], buf)
            inner_r = right_block.inner(cols[1])
            vis_h = max(1, inner_r.height)
            self.detail_scroll = max(0, min(self.detail_scroll, max(0, len(findings) - vis_h)))
            if not findings:
                Paragraph(
                    f"'{mode}' filtresine uyan bulgu yok.",
                    Style(fg=C_GREEN, bg=C_BG),
                ).render(inner_r, buf)
            else:
                lines: List[Line] = []
                for f in findings[self.detail_scroll : self.detail_scroll + vis_h]:
                    sc = C_RED if f.severity == "CRIT" else (C_YELLOW if f.severity == "WARN" else C_MUTED)
                    loc = f"{f.path}:{f.line}" if f.line else f.path
                    lines.append(Line([
                        Span(f"[{f.severity}/{f.category}] ", Style(fg=sc, bg=C_BG, bold=True)),
                        Span(f"{f.rule} | {loc} -> {f.snippet}", Style(fg=C_TEXT, bg=C_BG)),
                    ]))
                Paragraph(lines, Style(fg=C_TEXT, bg=C_BG)).render(inner_r, buf)
                if len(findings) > vis_h:
                    Scrollbar(len(findings), self.detail_scroll, vis_h).render(
                        Rect(inner_r.right - 1, inner_r.y, 1, vis_h), buf
                    )
        else:
            right_block.render(cols[1], buf)
            Paragraph("Taranan repo yok.", Style(fg=C_MUTED, bg=C_BG)).render(right_block.inner(cols[1]), buf)

        # Alt bilgi
        footer = f"[↑/↓] Repo  [←/→] Kaydir  [f] Filtre  [h] History  [r] Yenile  [e] MD Rapor  [q] Cikis  |  {self.status_msg}"
        Paragraph(footer, Style(fg=self.status_color, bg=C_PANEL), align=LEFT).render(rows[2], buf)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="repo-guard", description="Secret/PII/Hygiene tarayici (GraviTUI).")
    parser.add_argument("path", nargs="?", default=str(DEFAULT_ROOT))
    parser.add_argument("--history", action="store_true")
    parser.add_argument("--name", action="append", default=[])
    args = parser.parse_args(argv)
    root = Path(args.path)
    if not root.exists():
        print(f"Hata: Yol bulunamadi: {root}", file=sys.stderr)
        return 2
    app = RepoGuardApp(root=root, include_history=args.history, extra_names=args.name, auto_scan=True)
    App(draw=app.draw, on_key=app.on_key, fps=20).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
