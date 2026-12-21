"""App: alt-screen + 60 FPS dongu (draw/key/update) yardimcisi."""
from __future__ import annotations

import sys
import time
from typing import Callable, Optional

from .core.buffer import Buffer
from .core.diff import DiffWriter
from .core.terminal import Terminal, parse_sgr_mouse


class App:
    def __init__(self, draw: Callable[[Buffer, float], None],
                 on_key: Optional[Callable[[str], bool]] = None, fps: int = 60,
                 on_mouse: Optional[Callable[[str, int, int], bool]] = None,
                 on_resize: Optional[Callable[[int, int], None]] = None,
                 mouse: bool = False):
        """`draw(buf, dt)` her karede cagrilir; `on_key(key)` veya `on_mouse(ev, x, y)` True donerse cikilir."""
        self.draw = draw
        self.on_key = on_key
        self.on_mouse = on_mouse
        self.on_resize = on_resize
        self.mouse = mouse
        self.frame_time = 1.0 / fps

    def dispatch_event(self, key: str) -> bool:
        """Tek bir giris olayini yonlendirir; cikis isteniyorsa True doner."""
        if key == "ctrl+c":
            return True
        if key.startswith("\x1b[<"):
            parsed = parse_sgr_mouse(key)
            if parsed is not None and self.on_mouse is not None:
                event, x, y = parsed
                return bool(self.on_mouse(event, x, y))
            return False
        return bool(self.on_key(key)) if self.on_key else False

    def run(self) -> None:
        term = Terminal(mouse=self.mouse or (self.on_mouse is not None))
        writer = DiffWriter(sys.stdout)
        last = time.perf_counter()
        buf: Optional[Buffer] = None
        with term:
            try:
                while True:
                    w, h = term.size()
                    if buf is None or (buf.width, buf.height) != (w, h):
                        buf = Buffer(w, h)
                        writer.invalidate()
                        if self.on_resize is not None:
                            self.on_resize(w, h)
                    while (k := term.poll_key()) is not None:
                        if self.dispatch_event(k):
                            return
                    now = time.perf_counter()
                    dt, last = now - last, now
                    buf.clear()
                    self.draw(buf, dt)
                    writer.flush(buf)
                    spare = self.frame_time - (time.perf_counter() - now)
                    if spare > 0:
                        time.sleep(spare)
            except KeyboardInterrupt:
                return
