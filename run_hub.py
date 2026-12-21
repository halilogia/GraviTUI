"""GraviTUI Uygulama ve Ekosistem Hub'i (run_hub.py).
Tek merkezden tum apps/ ve examples/ uygulamalarini 24-bit TrueColor arayuzle calistirir.
"""
from __future__ import annotations

import importlib.util
import inspect
import os
import runpy
import sys
import time

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from gravitui import (
    Buffer, Color, Style, Rect,
    Layout, VERTICAL, HORIZONTAL, Length, Fill, Percentage,
    Block, DOUBLE, ROUNDED,
    Paragraph, Span, Line, CENTER,
    Terminal, DiffWriter
)

ITEMS = [
    # --- 1..5: UYGULAMALAR (apps/) ---
    {
        "id": "dice",
        "num": "1",
        "category": "apps",
        "title": "🎲 RPG Dice Roller",
        "path": os.path.join(ROOT_DIR, "apps", "rpg_dice", "main.py"),
        "cwd": os.path.join(ROOT_DIR, "apps", "rpg_dice"),
        "desc": "3D cokyuzlu zarlar (d4-d100), Euler rotasyonu, DC/Zorluk kontrolleri ve kritik efektler."
    },
    {
        "id": "office",
        "num": "2",
        "category": "apps",
        "title": "🏢 Office Manager Tycoon",
        "path": os.path.join(ROOT_DIR, "apps", "office_manager", "main.py"),
        "cwd": os.path.join(ROOT_DIR, "apps", "office_manager"),
        "desc": "24-bit TrueColor ofis yonetim simulatöru: otonom calisanlar, kahve molalari, projeler ve yükseltmeler."
    },
    {
        "id": "monopoly",
        "num": "3",
        "category": "apps",
        "title": "🎩 Monopoly & Monte Carlo",
        "path": os.path.join(ROOT_DIR, "apps", "monopoly", "main.py"),
        "cwd": os.path.join(ROOT_DIR, "apps", "monopoly"),
        "desc": "Klasik Monopoly tahtasi, cok oyunculu mod ve 100,000 zar simulasyonlu Monte Carlo olasilik analizi."
    },
    {
        "id": "stardew",
        "num": "4",
        "category": "apps",
        "title": "🌾 Stardew Valley TUI",
        "path": os.path.join(ROOT_DIR, "apps", "stardew_valley", "main.py"),
        "cwd": os.path.join(ROOT_DIR, "apps", "stardew_valley"),
        "desc": "Ciftlik simulasyonu: mevsimler, ekinler, Pelican Town, balikcilik mini oyunu ve JSON kayit sistemi."
    },
    {
        "id": "tree",
        "num": "5",
        "category": "apps",
        "title": "🌲 Claude Agent Tree TUI",
        "path": os.path.join(ROOT_DIR, "apps", "claude_agent_tree", "main.py"),
        "cwd": os.path.join(ROOT_DIR, "apps", "claude_agent_tree"),
        "desc": "Antigravity/Claude Code gorev agaci, subagent hiyerarsisi ve oturum telemetrisi izleme."
    },
    {
        "id": "disk",
        "num": "6",
        "category": "apps",
        "title": "🧹 GitHub Disk Analyzer",
        "path": os.path.join(ROOT_DIR, "apps", "github_disk", "main.py"),
        "cwd": ROOT_DIR,
        "desc": "En buyuk klasorler (GB), gereksiz klasor temizligi (Cop Kutusu guvenli) — saf GraviTUI motoru."
    },
    {
        "id": "guard",
        "num": "7",
        "category": "apps",
        "title": "🛡 RepoGuard Scanner",
        "path": os.path.join(ROOT_DIR, "apps", "repo_guard", "main.py"),
        "cwd": ROOT_DIR,
        "desc": "Secret, PII ve repo hijyeni tarayici (filtre, git gecmisi, Markdown rapor) — saf GraviTUI motoru."
    },

    # --- 8..13: DEMOLAR VE GORSEL EFEKTLER (examples/) ---
    {
        "id": "pennywise",
        "num": "8",
        "category": "examples",
        "title": "🤡 Pennywise ASCII",
        "path": os.path.join(ROOT_DIR, "examples", "08_pennywise.py"),
        "cwd": ROOT_DIR,
        "desc": "Codex tarafindan gelistirilen prosedurel karakter matrisi Pennywise palyanco portresi ve kirmizi balon."
    },
    {
        "id": "blackhole",
        "num": "9",
        "category": "examples",
        "title": "🕳️ Interstellar Black Hole",
        "path": os.path.join(ROOT_DIR, "examples", "07_interstellar_black_hole.py"),
        "cwd": ROOT_DIR,
        "desc": "Aerum/Aurum kalitesinde Schwarzschild genel gorelilik isin izleme, foton kuresi ve Doppler isimasli Gargantua."
    },
    {
        "id": "flower",
        "num": "10",
        "category": "examples",
        "title": "🌸 Procedural Lily Flower",
        "path": os.path.join(ROOT_DIR, "examples", "05_procedural_flower.py"),
        "cwd": ROOT_DIR,
        "desc": "Matematiksel kanvas uzerinde acan parametrik zambak cicegi: polar koordinatlar, yaprak evreleri ve polenler."
    },
    {
        "id": "eye",
        "num": "11",
        "category": "examples",
        "title": "👁️ CyberEye Matrix",
        "path": os.path.join(ROOT_DIR, "examples", "06_cyber_eye.py"),
        "cwd": ROOT_DIR,
        "desc": "ASCII karakter matrisi tabanli gozbebegi, dinamik goz kirpma ve otonom saccade bakis motoru."
    },
    {
        "id": "3d",
        "num": "12",
        "category": "examples",
        "title": "💠 3D Polyhedrons Demo",
        "path": os.path.join(ROOT_DIR, "examples", "02_3d_polyhedron.py"),
        "cwd": ROOT_DIR,
        "desc": "Pure Python Z-buffer yazilim rasterizer'i, flat shading ve d20/d12/kup donme fizigi."
    },
    {
        "id": "dashboard",
        "num": "13",
        "category": "examples",
        "title": "📊 Universal Dashboard",
        "path": os.path.join(ROOT_DIR, "examples", "03_dashboard.py"),
        "cwd": ROOT_DIR,
        "desc": "GraviTUI bilesenleri: flexbox layout, gauge gostergeleri, tablolar ve sistem telemetrisi."
    }
]

COLOR_BG = Color(10, 8, 22)
COLOR_PANEL = Color(16, 14, 32)
COLOR_BORDER = Color(90, 80, 140)
COLOR_BORDER_SEL = Color(255, 200, 60)
COLOR_TEXT = Color(230, 230, 245)
COLOR_MUTED = Color(130, 125, 160)
COLOR_GOLD = Color(255, 215, 80)
COLOR_CYAN = Color(50, 230, 255)
COLOR_GREEN = Color(90, 240, 150)
COLOR_MAGENTA = Color(230, 90, 220)


def _invoke_entrypoint(module, path):
    """Modulun main()/run() giris noktasini cagirir; yoksa __main__ olarak calistirir."""
    main_fn = getattr(module, "main", None)
    if callable(main_fn):
        sig = inspect.signature(main_fn)
        required_pos = [
            p for p in sig.parameters.values()
            if p.kind in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
            and p.default is inspect.Parameter.empty
        ]
        if len(required_pos) == 1:
            main_fn([])
        else:
            main_fn()
        return True

    run_fn = getattr(module, "run", None)
    if callable(run_fn):
        run_fn()
        return True

    runpy.run_path(path, run_name="__main__")
    return True


def _resolve_module_name(item, path: str) -> tuple[str, bool]:
    """apps/<pkg>/main.py icin gercek paket adini dondurur; yoksa gecici ad uretir."""
    apps_dir = os.path.normcase(os.path.join(ROOT_DIR, "apps"))
    parent_dir = os.path.dirname(path)
    if (
        os.path.basename(path) == "main.py"
        and os.path.normcase(os.path.dirname(parent_dir)) == apps_dir
        and os.path.isfile(os.path.join(parent_dir, "__init__.py"))
    ):
        pkg_name = os.path.basename(parent_dir)
        return f"apps.{pkg_name}.main", True
    return f"_gravitui_hub_{item.get('id', 'app')}", False


def run_in_process(item) -> bool:
    """Hedef uygulamayi ayni Python sureci icinde calistirir ve ortami geri yukler."""
    path = os.path.abspath(item["path"])
    target_cwd = os.path.abspath(item["cwd"]) if item.get("cwd") else os.path.dirname(path)
    target_dir = os.path.dirname(path)
    mod_name, is_pkg_mod = _resolve_module_name(item, path)

    orig_cwd = os.getcwd()
    orig_sys_path = list(sys.path)
    orig_sys_argv = list(sys.argv)
    pre_modules = set(sys.modules.keys())
    had_prev_mod = mod_name in sys.modules
    prev_mod = sys.modules.get(mod_name)

    try:
        if target_cwd and os.path.isdir(target_cwd):
            os.chdir(target_cwd)
        if ROOT_DIR not in sys.path:
            sys.path.insert(0, ROOT_DIR)
        if not is_pkg_mod and target_dir and target_dir not in sys.path:
            sys.path.insert(0, target_dir)
        if not is_pkg_mod and target_cwd and target_cwd not in sys.path:
            sys.path.insert(0, target_cwd)
        sys.argv = [path]

        if is_pkg_mod:
            pkg_name = mod_name.rsplit(".", 1)[0]
            importlib.import_module(pkg_name)

        spec = importlib.util.spec_from_file_location(mod_name, path)
        if spec is None or spec.loader is None:
            runpy.run_path(path, run_name="__main__")
            return True

        module = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = module
        spec.loader.exec_module(module)
        return _invoke_entrypoint(module, path)
    except KeyboardInterrupt:
        return True
    except SystemExit as e:
        return e.code in (None, 0)
    finally:
        for name in list(sys.modules.keys()):
            if name not in pre_modules and name != "gravitui" and not name.startswith("gravitui."):
                sys.modules.pop(name, None)
        if had_prev_mod:
            sys.modules[mod_name] = prev_mod
        else:
            sys.modules.pop(mod_name, None)
        sys.path[:] = orig_sys_path
        sys.argv[:] = orig_sys_argv
        try:
            os.chdir(orig_cwd)
        except OSError:
            pass


from gravitui.core.terminal import CURSOR_SHOW


def run_target(item) -> bool:
    """Hedef uygulamayi mevcut terminalde tek surecte calistirir ve bitince geri doner."""
    sys.stdout.write(f"\x1b[2J\x1b[H{CURSOR_SHOW}Baslatiliyor: {item['title']} ...\n")
    sys.stdout.flush()
    try:
        return bool(run_in_process(item))
    except KeyboardInterrupt:
        return True
    except Exception as e:
        print(f"\nHata olustu: {e}\nDevam etmek icin Enter'a basin...")
        if sys.stdin is not None and sys.stdin.isatty():
            try:
                input()
            except Exception:
                pass
        return False


def main():
    # Komut satiri argumanlarini kontrol et
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower().strip()
        if arg in ("--list", "-l", "list"):
            print("GraviTUI Uygulama ve Demo Listesi:\n")
            print("  --- 🎮 UYGULAMALAR (apps/) ---")
            for it in [x for x in ITEMS if x["category"] == "apps"]:
                print(f"  [{it['num']:>2}] {it['title']:<28} (id: {it['id']:<10})")
            print("\n  --- 🧪 DEMOLAR (examples/) ---")
            for it in [x for x in ITEMS if x["category"] == "examples"]:
                print(f"  [{it['num']:>2}] {it['title']:<28} (id: {it['id']:<10})")
            sys.exit(0)

        # Dogrudan ID / numara veya takma ad ile baslatma
        aliases = {
            "clown": "pennywise",
            "palyanço": "pennywise",
            "palyanco": "pennywise",
            "it": "pennywise",
            "aurum": "blackhole",
            "aerum": "blackhole",
            "gargantua": "blackhole",
            "lily": "flower",
            "poly": "3d",
            "polyhedron": "3d",
            "cleaner": "disk",
            "github-disk": "disk",
            "repoguard": "guard",
            "repo-guard": "guard",
            "security": "guard",
        }
        mapped_arg = aliases.get(arg, arg)

        for it in ITEMS:
            if it["id"] == mapped_arg or it["num"] == mapped_arg:
                run_target(it)
                sys.exit(0)

        print(f"Bilinmeyen uygulama ID'si: '{arg}'")
        print("Mevcut secenekler icin: python run_hub.py --list")
        sys.exit(1)

    # Etkilesimli Hub Arayuzu
    term = Terminal()
    writer = DiffWriter(term.out or sys.stdout)
    buf = Buffer(term.width, term.height)
    term.enter()

    selected_idx = 0

    try:
        while True:
            # 1. Boyut degisimi kontrolu
            w, h = term.width, term.height
            if buf.width != w or buf.height != h:
                buf = Buffer(w, h)
                writer.invalidate()

            buf.clear()

            # 2. Ana yerlesim: Baslik, Govde (Liste + Detay), Alt Bilgi
            rows = Layout.split(buf.area, VERTICAL, [Length(4), Fill(), Length(3)])

            # Baslik Alani
            header_block = Block(
                borders=DOUBLE,
                title="🪐 GraviTUI Uygulama ve Ekosistem Merkezi",
                border_style=Style(fg=COLOR_GOLD, bg=COLOR_PANEL),
                title_style=Style(fg=COLOR_GOLD, bg=COLOR_PANEL, bold=True)
            )
            header_block.render(rows[0], buf)
            inner_h = header_block.inner(rows[0])
            sub_title = "Evrensel 24-Bit TrueColor Python TUI Cercevesi — Birlesik Uygulama Monoreposu"
            Paragraph(sub_title, Style(fg=COLOR_CYAN, bg=COLOR_PANEL), align=CENTER).render(inner_h, buf)

            # Govde: Sol Menu (%58), Sag Bilgi Paneli (%42)
            cols = Layout.split(rows[1], HORIZONTAL, [Percentage(58), Fill()])

            # Sol Menu
            menu_block = Block(
                borders=ROUNDED,
                title="📋 Uygulama & Demo Listesi",
                border_style=Style(fg=COLOR_BORDER, bg=COLOR_BG),
                title_style=Style(fg=COLOR_CYAN, bold=True)
            )
            menu_block.render(cols[0], buf)
            inner_menu = menu_block.inner(cols[0])

            # Liste elemanlarini kategori bloklari halinde ciz
            y = inner_menu.y
            current_category = None

            for i, it in enumerate(ITEMS):
                if y >= inner_menu.y + inner_menu.h:
                    break

                # Kategori basligi
                if it["category"] != current_category:
                    current_category = it["category"]
                    if i > 0:
                        # Ayirici cizgi
                        if y < inner_menu.y + inner_menu.h:
                            buf.put_str(inner_menu.x + 2, y, "─" * (inner_menu.w - 4), Style(fg=COLOR_BORDER, bg=COLOR_BG))
                            y += 1
                    
                    if y < inner_menu.y + inner_menu.h:
                        if current_category == "apps":
                            cat_label = " ── 🎮 UYGULAMALAR (APPS) ───────────────────"
                            cat_style = Style(fg=COLOR_GREEN, bg=COLOR_BG, bold=True)
                        else:
                            cat_label = " ── 🧪 DEMOLAR & EFEKTLER (DEMOS) ───────────"
                            cat_style = Style(fg=COLOR_MAGENTA, bg=COLOR_BG, bold=True)
                        buf.put_str(inner_menu.x + 2, y, cat_label[:inner_menu.w - 4], cat_style)
                        y += 1

                if y >= inner_menu.y + inner_menu.h:
                    break

                is_sel = (i == selected_idx)
                prefix = "  ▶ " if is_sel else "    "
                tag = "[APP]" if it["category"] == "apps" else "[DEMO]"
                tag_fg = COLOR_GREEN if it["category"] == "apps" else COLOR_MAGENTA
                num_badge = f"[{it['num']:>2}] "

                fg = COLOR_GOLD if is_sel else COLOR_TEXT
                bg = Color(35, 30, 60) if is_sel else COLOR_BG

                line = Line([
                    Span(prefix, Style(fg=COLOR_GOLD if is_sel else COLOR_MUTED, bg=bg, bold=is_sel)),
                    Span(num_badge, Style(fg=COLOR_CYAN, bg=bg, bold=True)),
                    Span(f"{tag} ", Style(fg=tag_fg, bg=bg, bold=True)),
                    Span(f"{it['title']:<26}", Style(fg=fg, bg=bg, bold=is_sel)),
                ])
                line.render(Rect(inner_menu.x, y, inner_menu.w, 1), buf)
                y += 1

            # Sag Bilgi & Detay Paneli
            sel_item = ITEMS[selected_idx]
            info_block = Block(
                borders=ROUNDED,
                title=f"🔍 Detay: {sel_item['title']}",
                border_style=Style(fg=COLOR_BORDER_SEL, bg=COLOR_BG),
                title_style=Style(fg=COLOR_GOLD, bold=True)
            )
            info_block.render(cols[1], buf)
            inner_info = info_block.inner(cols[1])

            info_lines = [
                Line([Span("Kategori: ", Style(fg=COLOR_MUTED)),
                      Span("Uygulama (apps/)" if sel_item["category"] == "apps" else "Prosedurel Demo (examples/)",
                           Style(fg=COLOR_GREEN if sel_item["category"] == "apps" else COLOR_MAGENTA, bold=True))]),
                Line([Span("Konum:    ", Style(fg=COLOR_MUTED)),
                      Span(os.path.relpath(sel_item["path"], ROOT_DIR), Style(fg=COLOR_CYAN))]),
                Line([]),
                Line([Span("Aciklama:", Style(fg=COLOR_GOLD, bold=True))]),
            ]

            # Aciklamayi satirlara bol
            words = sel_item["desc"].split()
            cur = ""
            for w in words:
                if len(cur) + len(w) + 1 <= inner_info.w - 2:
                    cur = f"{cur} {w}" if cur else w
                else:
                    info_lines.append(Line([Span(f"  {cur}", Style(fg=COLOR_TEXT))]))
                    cur = w
            if cur:
                info_lines.append(Line([Span(f"  {cur}", Style(fg=COLOR_TEXT))]))

            info_lines.append(Line([]))
            info_lines.append(Line([Span("Calistirmak icin: ", Style(fg=COLOR_MUTED)), Span("[ENTER]", Style(fg=COLOR_GOLD, bold=True))]))
            info_lines.append(Line([Span("CLI ile: ", Style(fg=COLOR_MUTED)), Span(f"python run_hub.py {sel_item['id']}", Style(fg=COLOR_CYAN))]))

            for row_idx, il in enumerate(info_lines):
                if inner_info.y + row_idx < inner_info.y + inner_info.h:
                    il.render(Rect(inner_info.x, inner_info.y + row_idx, inner_info.w, 1), buf)

            # Alt Yardim Bar
            help_block = Block(
                borders=ROUNDED,
                border_style=Style(fg=COLOR_BORDER, bg=COLOR_PANEL)
            )
            help_block.render(rows[2], buf)
            inner_help = help_block.inner(rows[2])
            help_text = " [↑/↓/W/S] Menude Gezin   [ENTER/Bosluk] Calistir   [1-9/0/-/=/]] Hizli Baslat   [Q/Esc] Cikis"
            Paragraph(help_text, Style(fg=COLOR_TEXT, bg=COLOR_PANEL), align=CENTER).render(inner_help, buf)

            # 3. Aninda Ekrana Bas (0ms gecikmeli cizim)
            writer.flush(buf)

            # 4. Klavye Dinleme (30ms timeout ile hem throttle hem duyarlilik)
            key = term.poll_key(timeout_ms=30)
            if key:
                k_low = key.lower()
                if k_low in ("q", "esc"):
                    break
                elif k_low in ("up", "w"):
                    selected_idx = (selected_idx - 1) % len(ITEMS)
                elif k_low in ("down", "s"):
                    selected_idx = (selected_idx + 1) % len(ITEMS)
                elif k_low in ("enter", "space"):
                    term.leave()
                    run_target(ITEMS[selected_idx])
                    term.enter()
                    writer.invalidate()
                elif len(k_low) == 1 and k_low in "1234567890-=]":
                    # Hizli tuslar: 1-9 -> 1-9, 0 -> 10, - -> 11, = -> 12, ] -> 13
                    quick_map = {"0": 9, "-": 10, "=": 11, "]": 12}
                    target_idx = quick_map[k_low] if k_low in quick_map else int(k_low) - 1
                    if 0 <= target_idx < len(ITEMS):
                        selected_idx = target_idx
                        term.leave()
                        run_target(ITEMS[selected_idx])
                        term.enter()
                        writer.invalidate()

    finally:
        term.leave()


if __name__ == "__main__":
    main()
