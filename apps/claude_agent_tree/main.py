"""Claude Code Agent Tree TUI — ana döngü (GraviTUI Terminal + DiffWriter, 30 FPS)."""
from __future__ import annotations

import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _HERE]
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

FPS = 30
MIN_RENDER_W = 40
MIN_RENDER_H = 14


def handle_key(store, key: str) -> bool:
    """İşlenen tuşa göre AppStore durumunu günceller; False dönerse çıkar."""
    if key in ("q", "Q", "esc", "ctrl+c"):
        return False
    if key in ("space", " "):
        store.toggle_pause()
    elif key in ("a", "A"):
        store.cycle_advisor_phase()
    elif key in ("f", "F", "r", "R"):
        store.refresh_live_state(force=True)
    return True


def run() -> int:
    from gravitui import Buffer, Color, DiffWriter, Style, Terminal
    from apps.claude_agent_tree.config import CURSOR_BLINK_SEC, TICK_INTERVAL_SEC
    from apps.claude_agent_tree.state.store import AppStore
    from apps.claude_agent_tree.tui.dashboard import render_dashboard

    store = AppStore()
    term = Terminal()
    writer = DiffWriter(sys.stdout)
    buf = None
    last_tick = time.perf_counter()
    last_cursor = last_tick

    with term:
        try:
            while True:
                now = time.perf_counter()
                w, h = term.size()
                if buf is None or (buf.width, buf.height) != (w, h):
                    buf = Buffer(w, h)
                    writer.invalidate()

                while (k := term.poll_key()) is not None:
                    if not handle_key(store, k):
                        return 0

                if now - last_cursor >= CURSOR_BLINK_SEC:
                    store.toggle_cursor()
                    last_cursor = now

                if now - last_tick >= TICK_INTERVAL_SEC:
                    store.tick_pulse()
                    last_tick = now

                buf.clear()
                if w < MIN_RENDER_W or h < MIN_RENDER_H:
                    msg = f"Terminal cok kucuk: {w}x{h} (en az {MIN_RENDER_W}x{MIN_RENDER_H})"
                    buf.put_str(0, 0, msg[:w], Style(fg=Color(255, 120, 100)))
                else:
                    render_dashboard(store, buf)

                writer.flush(buf)
                spare = 1.0 / FPS - (time.perf_counter() - now)
                if spare > 0:
                    time.sleep(spare)
        except KeyboardInterrupt:
            return 0


def main() -> int:
    try:
        return run()
    except KeyboardInterrupt:
        return 0
    except Exception as e:
        sys.stderr.write(f"\n[Error] {e}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
