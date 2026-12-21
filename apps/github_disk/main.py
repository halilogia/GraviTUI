"""GitHub Disk Analizi & Temizleyici — Saf GraviTUI (sifir bagimlilikli) arayuz.

Textual yerine GraviTUI ortak motoru (`App`, `Buffer`, `Layout`, `Block`,
`Tabs`, `TableWidget`, `Gauge`, `TextInput`, `Modal`) uzerinde calisir.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

try:
    from .deleter import delete_folder
    from .scanner import (
        BYTES_PER_GB,
        BYTES_PER_MB,
        FolderNode,
        JunkEntry,
        ScanResult,
        format_gb,
        format_gb_short,
        scan_directory,
    )
except ImportError:
    from deleter import delete_folder
    from scanner import (
        BYTES_PER_GB,
        BYTES_PER_MB,
        FolderNode,
        JunkEntry,
        ScanResult,
        format_gb,
        format_gb_short,
        scan_directory,
    )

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
    Modal,
    Paragraph,
    ROUNDED,
    Rect,
    Scrollbar,
    Span,
    Style,
    TableWidget,
    Tabs,
    TextInput,
    TextInputState,
    VERTICAL,
)

DEFAULT_TARGET = Path.home() / "Desktop" / "GitHub"

# Renk paleti (GraviTUI koyu tema)
C_BG = Color(10, 8, 22)
C_PANEL = Color(18, 16, 36)
C_BORDER = Color(90, 80, 140)
C_GOLD = Color(255, 215, 80)
C_CYAN = Color(80, 225, 250)
C_GREEN = Color(95, 235, 155)
C_YELLOW = Color(255, 200, 90)
C_RED = Color(255, 95, 115)
C_TEXT = Color(230, 230, 245)
C_MUTED = Color(135, 130, 165)
C_SEL_BG = Color(42, 36, 78)

TAB_NAMES = ["1: Klasor Agaci", "2: Gereksiz Klasorler", "3: En Buyukler"]


def _size_bar(ratio: float, width: int = 12) -> str:
    ratio = max(0.0, min(1.0, ratio))
    filled = int(round(ratio * width))
    return f"{'█' * filled}{'░' * (width - filled)} {ratio * 100:5.1f}%"


def _matches_filter(query: str, *fields: str) -> bool:
    if not query:
        return True
    q = query.casefold()
    return any(q in f.casefold() for f in fields if f)


class GitHubDiskApp:
    """Terminalden bagimsiz GitHub Disk TUI durum ve cizim motoru."""

    def __init__(self, target_path: Path, auto_scan: bool = True):
        self.target_path = target_path.resolve()
        self.result: Optional[ScanResult] = None
        self.current_node: Optional[FolderNode] = None
        self.tab_idx = 0
        self.list_states = [ListState(0), ListState(0), ListState(0)]
        self.selected_junk: set[Path] = set()

        self.filter_state = TextInputState("", focused=False)
        self.filter_active = False

        # Tarama durumu
        self._lock = threading.Lock()
        self.scanning = False
        self.scan_done = 0
        self.scan_total = 0
        self.scan_label = ""
        self._cancel_event: Optional[threading.Event] = None
        self._scan_thread: Optional[threading.Thread] = None

        # Silme onay modali
        self.modal_targets: Optional[List[Tuple[Path, int]]] = None
        self.status_msg = "Hazir."
        self.status_color = C_MUTED

        if auto_scan:
            self.start_scan()

    def start_scan(self) -> None:
        with self._lock:
            if self.scanning:
                return
            self.scanning = True
            self.scan_done = 0
            self.scan_total = 0
            self.scan_label = str(self.target_path)
            cancel_ev = threading.Event()
            self._cancel_event = cancel_ev
            self.status_msg = f"Taraniyor: {self.target_path}"
            self.status_color = C_CYAN

        def on_prog(done: int, total: int, name: str) -> None:
            with self._lock:
                self.scan_done = done
                self.scan_total = total
                self.scan_label = name

        def worker() -> None:
            try:
                res = scan_directory(
                    self.target_path,
                    cancel_event=cancel_ev,
                    on_progress=on_prog,
                )
            except Exception as exc:
                with self._lock:
                    self.scanning = False
                    self.status_msg = f"Tarama hatasi: {exc}"
                    self.status_color = C_RED
                return
            self.apply_result(res)

        self._scan_thread = threading.Thread(target=worker, daemon=True)
        self._scan_thread.start()

    def apply_result(self, res: ScanResult) -> None:
        """Tarama sonucunu atomik olarak uygular (headless testte de kullanilir)."""
        with self._lock:
            self.result = res
            self.current_node = res.root
            self.scanning = False
            self.selected_junk.clear()
            for st in self.list_states:
                st.selected = 0
                st.offset = 0
            if res.cancelled:
                self.status_msg = f"Tarama iptal edildi ({res.duration_seconds:.1f} sn)."
                self.status_color = C_YELLOW
            else:
                junk_bytes = sum(j.size_bytes for j in res.junk_entries)
                self.status_msg = (
                    f"Tamamlandi ({res.duration_seconds:.1f} sn) — "
                    f"{len(res.junk_entries)} gereksiz klasor ({format_gb(junk_bytes)})"
                )
                self.status_color = C_GREEN

    def _query(self) -> str:
        return self.filter_state.text.strip()

    def _visible_children(self) -> List[FolderNode]:
        node = self.current_node
        if node is None:
            return []
        q = self._query()
        items = sorted(node.children.values(), key=lambda n: n.size_bytes, reverse=True)
        return [n for n in items if _matches_filter(q, n.name, n.junk_category)]

    def _visible_junk(self) -> List[JunkEntry]:
        if self.result is None:
            return []
        q = self._query()
        items = sorted(self.result.junk_entries, key=lambda j: j.size_bytes, reverse=True)
        return [j for j in items if _matches_filter(q, j.name, j.category, str(j.path))]

    def _visible_all(self) -> List[FolderNode]:
        if self.result is None:
            return []
        q = self._query()
        items = sorted(self.result.all_folders, key=lambda n: n.size_bytes, reverse=True)
        filtered = [n for n in items if _matches_filter(q, n.name, str(n.path), n.junk_category)]
        return filtered[:300]

    def _current_count(self) -> int:
        if self.tab_idx == 0:
            return len(self._visible_children())
        if self.tab_idx == 1:
            return len(self._visible_junk())
        return len(self._visible_all())

    def _selected_target_path(self) -> Optional[Path]:
        st = self.list_states[self.tab_idx]
        idx = st.selected or 0
        if self.tab_idx == 0:
            items = self._visible_children()
            return items[idx].path if 0 <= idx < len(items) else None
        if self.tab_idx == 1:
            items = self._visible_junk()
            return items[idx].path if 0 <= idx < len(items) else None
        items = self._visible_all()
        return items[idx].path if 0 <= idx < len(items) else None

    def _open_delete_modal(self) -> None:
        targets: List[Tuple[Path, int]] = []
        if self.tab_idx == 1:
            junk_map = {j.path: j.size_bytes for j in self._visible_junk()}
            if self.selected_junk:
                for p in self.selected_junk:
                    if p in junk_map:
                        targets.append((p, junk_map[p]))
            else:
                st = self.list_states[1]
                items = self._visible_junk()
                idx = st.selected or 0
                if 0 <= idx < len(items):
                    targets.append((items[idx].path, items[idx].size_bytes))
        elif self.tab_idx == 0:
            items = self._visible_children()
            idx = self.list_states[0].selected or 0
            if 0 <= idx < len(items):
                targets.append((items[idx].path, items[idx].size_bytes))
        elif self.tab_idx == 2:
            items = self._visible_all()
            idx = self.list_states[2].selected or 0
            if 0 <= idx < len(items):
                targets.append((items[idx].path, items[idx].size_bytes))
        if targets:
            self.modal_targets = targets

    def _execute_delete(self, use_recycle_bin: bool) -> None:
        targets = self.modal_targets or []
        self.modal_targets = None
        if not targets:
            return
        freed = 0
        failed = 0
        for path, size_bytes in targets:
            res = delete_folder(path, allowed_root=self.target_path, use_recycle_bin=use_recycle_bin)
            if res.success:
                freed += size_bytes
                self.selected_junk.discard(path)
            else:
                failed += 1
                self.status_msg = f"Hata: {res.error}"
                self.status_color = C_RED
        mode_lbl = "Cop Kutusuna tasindi" if use_recycle_bin else "Kalici silindi"
        if failed == 0:
            self.status_msg = f"{len(targets)} klasor {mode_lbl}: {format_gb(freed)}"
            self.status_color = C_GREEN
        else:
            self.status_msg = f"{len(targets) - failed} silindi, {failed} basarisiz."
            self.status_color = C_YELLOW
        self.start_scan()

    def _open_in_explorer(self) -> None:
        path = self._selected_target_path() or (self.current_node.path if self.current_node else self.target_path)
        if not path.exists():
            return
        try:
            if os.name == "nt":
                os.startfile(str(path))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
            self.status_msg = f"Acildi: {path.name}"
            self.status_color = C_CYAN
        except Exception as exc:
            self.status_msg = f"Acilamadi: {exc}"
            self.status_color = C_RED

    def on_key(self, key: str) -> bool:
        """Klavye olayini isler; True donerse uygulamadan cikilir."""
        # Modal aciksa yalnizca modal tuslarini isle
        if self.modal_targets is not None:
            if key in ("esc", "escape", "n", "N"):
                self.modal_targets = None
                self.status_msg = "Silme iptal edildi."
                self.status_color = C_MUTED
            elif key in ("r", "R", "enter"):
                self._execute_delete(use_recycle_bin=True)
            elif key in ("p", "P"):
                self._execute_delete(use_recycle_bin=False)
            return False

        # Filtre giris modu
        if self.filter_active:
            if key in ("esc", "escape", "enter"):
                self.filter_active = False
                self.filter_state.focused = False
                self.list_states[self.tab_idx].selected = 0
                return False
            self.filter_state.handle_key(key)
            self.list_states[self.tab_idx].selected = 0
            return False

        if key in ("q", "Q", "ctrl+c"):
            if self._cancel_event:
                self._cancel_event.set()
            return True
        if key == "/":
            self.filter_active = True
            self.filter_state.focused = True
            return False
        if key == "1":
            self.tab_idx = 0
        elif key == "2":
            self.tab_idx = 1
        elif key == "3":
            self.tab_idx = 2
        elif key == "tab":
            self.tab_idx = (self.tab_idx + 1) % 3
        elif key in ("up", "k"):
            self.list_states[self.tab_idx].move(-1, self._current_count())
        elif key in ("down", "j"):
            self.list_states[self.tab_idx].move(1, self._current_count())
        elif key in ("pageup", "page_up"):
            self.list_states[self.tab_idx].move(-12, self._current_count())
        elif key in ("pagedown", "page_down"):
            self.list_states[self.tab_idx].move(12, self._current_count())
        elif key == "home":
            self.list_states[self.tab_idx].selected = 0
        elif key == "end":
            cnt = self._current_count()
            self.list_states[self.tab_idx].selected = max(0, cnt - 1) if cnt else 0
        elif key in ("enter", "right", "l") and self.tab_idx == 0:
            items = self._visible_children()
            idx = self.list_states[0].selected or 0
            if 0 <= idx < len(items) and items[idx].children:
                self.current_node = items[idx]
                self.list_states[0].selected = 0
                self.list_states[0].offset = 0
        elif key in ("backspace", "left", "h") and self.tab_idx == 0:
            if self.current_node and self.current_node.parent is not None:
                self.current_node = self.current_node.parent
                self.list_states[0].selected = 0
                self.list_states[0].offset = 0
        elif key == "space" and self.tab_idx == 1:
            items = self._visible_junk()
            idx = self.list_states[1].selected or 0
            if 0 <= idx < len(items):
                p = items[idx].path
                if p in self.selected_junk:
                    self.selected_junk.discard(p)
                else:
                    self.selected_junk.add(p)
                self.list_states[1].move(1, len(items))
        elif key in ("a", "A") and self.tab_idx == 1:
            items = self._visible_junk()
            if len(self.selected_junk) >= len(items) and items:
                self.selected_junk.clear()
            else:
                self.selected_junk = {j.path for j in items}
        elif key in ("d", "D", "delete"):
            self._open_delete_modal()
        elif key in ("r", "R"):
            self.start_scan()
        elif key in ("c", "C") and self.scanning and self._cancel_event:
            self._cancel_event.set()
            self.status_msg = "Tarama iptal ediliyor..."
            self.status_color = C_YELLOW
        elif key in ("o", "O"):
            self._open_in_explorer()
        elif key in ("esc", "escape") and self.filter_state.text:
            self.filter_state.clear()
        return False

    def draw(self, buf: Buffer, _dt: float) -> None:
        area = buf.area
        buf.fill(area, " ", Style(fg=C_TEXT, bg=C_BG))

        rows = Layout.split(area, VERTICAL, [Length(3), Length(3), Length(3), Fill(), Length(2)])

        # 1. Baslik
        hdr = Block(
            borders=DOUBLE,
            title="GitHub Disk Analizi & Temizleyici (GraviTUI)",
            border_style=Style(fg=C_GOLD, bg=C_PANEL),
            title_style=Style(fg=C_GOLD, bg=C_PANEL, bold=True),
        )
        hdr.render(rows[0], buf)
        if self.result is not None:
            total_s = format_gb(self.result.root.size_bytes)
            junk_s = format_gb(sum(j.size_bytes for j in self.result.junk_entries))
            summary = f"Hedef: {self.target_path.name}  |  Toplam: {total_s}  |  Gereksiz: {len(self.result.junk_entries)} ({junk_s})"
        else:
            summary = f"Hedef: {self.target_path}"
        Paragraph(summary, Style(fg=C_CYAN, bg=C_PANEL), align=CENTER).render(hdr.inner(rows[0]), buf)

        # 2. Sekmeler + Filtre
        bar_cols = Layout.split(rows[1], HORIZONTAL, [Fill(), Length(34)], spacing=1)
        Tabs(
            TAB_NAMES,
            selected=self.tab_idx,
            style=Style(fg=C_MUTED, bg=C_BG),
            highlight_style=Style(fg=C_GOLD, bg=C_SEL_BG, bold=True, underline=True),
            block=Block(borders=ROUNDED, border_style=Style(fg=C_BORDER, bg=C_BG)),
        ).render(bar_cols[0], buf)
        f_title = "Filtre (yaziyor...)" if self.filter_active else "Filtre [/]"
        TextInput(
            self.filter_state,
            placeholder="klasor veya kategori...",
            block=Block(
                borders=ROUNDED,
                title=f_title,
                border_style=Style(fg=C_GOLD if self.filter_active else C_BORDER, bg=C_BG),
            ),
            style=Style(fg=C_TEXT, bg=C_BG),
        ).render(bar_cols[1], buf)

        # 3. Tarama cubugu / konum cubugu
        if self.scanning:
            ratio = (self.scan_done / self.scan_total) if self.scan_total > 0 else 0.0
            Gauge(
                ratio=ratio,
                label=f"Taraniyor {self.scan_done}/{self.scan_total}: {self.scan_label}"[: max(1, rows[2].width - 4)],
                block=Block(borders=ROUNDED, title="Ilerleme [c: Iptal]", border_style=Style(fg=C_CYAN, bg=C_BG)),
                bar_style=Style(fg=C_CYAN, bg=C_PANEL),
            ).render(rows[2], buf)
        else:
            loc = str(self.current_node.path) if (self.tab_idx == 0 and self.current_node) else str(self.target_path)
            Paragraph(
                f"Konum: {loc}",
                Style(fg=self.status_color, bg=C_BG),
                block=Block(borders=ROUNDED, title=self.status_msg[: max(1, rows[2].width - 6)], border_style=Style(fg=C_BORDER, bg=C_BG)),
            ).render(rows[2], buf)

        # 4. Ana tablo
        self._render_table(rows[3], buf)

        # 5. Alt kisayol cubugu
        if self.tab_idx == 1:
            keys_txt = "[1/2/3] Sekme  [↑/↓] Sec  [Space] Isaretle  [a] Tumu  [d] Sil  [/] Filtre  [r] Yenile  [o] Ac  [q] Cikis"
        elif self.tab_idx == 0:
            keys_txt = "[1/2/3] Sekme  [↑/↓] Sec  [Enter/→] Gir  [←/Bksp] Ust  [d] Sil  [/] Filtre  [r] Yenile  [o] Ac  [q] Cikis"
        else:
            keys_txt = "[1/2/3] Sekme  [↑/↓] Sec  [d] Sil  [/] Filtre  [r] Yenile  [o] Ac  [q] Cikis"
        Paragraph(keys_txt, Style(fg=C_MUTED, bg=C_PANEL), align=LEFT).render(rows[4], buf)

        # 6. Modal
        if self.modal_targets is not None:
            self._render_delete_modal(area, buf)

    def _render_table(self, area: Rect, buf: Buffer) -> None:
        st = self.list_states[self.tab_idx]
        if self.tab_idx == 0:
            items = self._visible_children()
            parent_size = max(1, self.current_node.size_bytes if self.current_node else 1)
            rows = [
                [
                    ("[DIR] " if n.children else "      ") + n.name + (f" [{n.junk_category}]" if n.is_junk else ""),
                    format_gb_short(n.size_bytes),
                    _size_bar(n.size_bytes / parent_size, 10),
                    str(n.file_count),
                ]
                for n in items
            ]
            header = ["Klasor", "Boyut", "Oran", "Dosya"]
            widths = [Fill(), Length(10), Length(19), Length(8)]
            title = f"Alt Klasorler ({len(items)})"
        elif self.tab_idx == 1:
            items = self._visible_junk()
            total_b = max(1, sum(j.size_bytes for j in items))
            rows = [
                [
                    "[x]" if j.path in self.selected_junk else "[ ]",
                    j.category,
                    j.name,
                    format_gb_short(j.size_bytes),
                    str(j.path),
                ]
                for j in items
            ]
            header = ["Sec", "Kategori", "Klasor", "Boyut", "Yol"]
            widths = [Length(4), Length(14), Length(22), Length(10), Fill()]
            sel_b = sum(j.size_bytes for j in items if j.path in self.selected_junk)
            title = f"Gereksiz Klasorler ({len(items)}) — Secili: {len(self.selected_junk)} ({format_gb(sel_b)})"
            _ = total_b
        else:
            items = self._visible_all()
            rows = [
                [
                    n.name,
                    format_gb_short(n.size_bytes),
                    n.junk_category or "-",
                    str(n.path),
                ]
                for n in items
            ]
            header = ["Klasor", "Boyut", "Kategori", "Yol"]
            widths = [Length(24), Length(10), Length(14), Fill()]
            title = f"En Buyuk Klasorler (ilk {len(items)})"

        block = Block(borders=ROUNDED, title=title, border_style=Style(fg=C_BORDER, bg=C_BG))
        tbl = TableWidget(
            rows=rows,
            widths=widths,
            header=header,
            state=st,
            block=block,
            style=Style(fg=C_TEXT, bg=C_BG),
            header_style=Style(fg=C_GOLD, bg=C_PANEL, bold=True),
            highlight_style=Style(fg=C_GOLD, bg=C_SEL_BG, bold=True),
        )
        tbl.render(area, buf)
        inner = block.inner(area)
        vis = max(0, inner.height - 1)
        if len(rows) > vis and vis > 0:
            Scrollbar(len(rows), st.offset, vis).render(Rect(inner.right - 1, inner.y + 1, 1, vis), buf)

    def _render_delete_modal(self, area: Rect, buf: Buffer) -> None:
        targets = self.modal_targets or []
        total_b = sum(s for _, s in targets)
        lines = [
            Line([Span(f"{len(targets)} klasor silinecek — Alan: {format_gb(total_b)}", Style(fg=C_GOLD, bold=True))]),
            Line([Span("")]),
        ]
        for p, s in targets[:8]:
            lines.append(Line([Span(f"• {p} ({format_gb_short(s)})", Style(fg=C_TEXT))]))
        if len(targets) > 8:
            lines.append(Line([Span(f"... ve {len(targets) - 8} klasor daha", Style(fg=C_MUTED))]))
        lines.append(Line([Span("")]))
        lines.append(Line([Span("[r / Enter] Cop Kutusuna Tasi (Onerilen)", Style(fg=C_GREEN, bold=True))]))
        lines.append(Line([Span("[p] Kalici Sil   [Esc / n] Iptal", Style(fg=C_RED))]))
        modal = Modal(
            Paragraph(lines, Style(fg=C_TEXT, bg=C_PANEL)),
            width=min(76, max(30, area.width - 6)),
            height=min(16, max(10, area.height - 4)),
            title="Silme Onayi",
            style=Style(fg=C_TEXT, bg=C_PANEL),
            border_style=Style(fg=C_RED, bg=C_PANEL),
        )
        modal.render(area, buf)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="github-disk",
        description="GitHub klasorundeki en buyuk dizinleri (GB) ve gereksiz klasorleri yonetir (GraviTUI).",
    )
    parser.add_argument("target", nargs="?", default=str(DEFAULT_TARGET))
    parser.add_argument("--clean-all-junk", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--min-size-mb", type=float, default=0.0)
    args = parser.parse_args(argv)

    if args.min_size_mb < 0:
        parser.error("--min-size-mb negatif olamaz.")
    if args.dry_run and not args.clean_all_junk:
        parser.error("--dry-run yalnizca --clean-all-junk ile kullanilabilir.")

    target = Path(args.target)
    if not target.exists() or not target.is_dir():
        print(f"Hata: Hedef klasor bulunamadi: {target}", file=sys.stderr)
        return 1

    if args.clean_all_junk:
        res = scan_directory(target)
        min_bytes = args.min_size_mb * BYTES_PER_MB
        entries = [j for j in res.junk_entries if j.size_bytes >= min_bytes] if args.min_size_mb > 0 else res.junk_entries
        if not entries:
            print("Silinecek gereksiz klasor bulunamadi.")
            return 0
        total_bytes = sum(j.size_bytes for j in entries)
        print(f"{len(entries)} gereksiz klasor bulundu (Toplam: {format_gb(total_bytes)}):")
        for entry in entries:
            print(f"  - {entry.path}  [{entry.category}]  ({format_gb(entry.size_bytes)})")
        if args.dry_run:
            return 0
        ans = input("\nHepsi Cop Kutusuna tasinsin mi? [e/H]: ").strip().lower()
        if ans not in ("e", "evet", "y", "yes"):
            print("Iptal edildi.")
            return 0
        freed = 0
        for entry in entries:
            d = delete_folder(entry.path, allowed_root=target, use_recycle_bin=True)
            if d.success:
                freed += entry.size_bytes
        print(f"Tamamlandi! Kazanilan alan: {format_gb(freed)}")
        return 0

    disk_app = GitHubDiskApp(target_path=target, auto_scan=True)
    App(draw=disk_app.draw, on_key=disk_app.on_key, fps=20).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
