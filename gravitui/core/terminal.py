"""Terminal: boyut, VT100/UTF-8 modu, alt-screen, SGR fare ve ham klavye."""
from __future__ import annotations

import os
import re
import shutil
import sys
from typing import Optional, Tuple

try:
    import termios
    import tty
except ImportError:  # Windows
    termios = None  # type: ignore[assignment]
    tty = None  # type: ignore[assignment]

ALT_ON = "\x1b[?1049h"
ALT_OFF = "\x1b[?1049l"
CURSOR_HIDE = "\x1b[?25l"
CURSOR_SHOW = "\x1b[?25h"
MOUSE_ON = "\x1b[?1000h\x1b[?1006h"
MOUSE_OFF = "\x1b[?1006l\x1b[?1000l"

_SGR_MOUSE_RE = re.compile(r"^\x1b\[<(\d+);(\d+);(\d+)([Mm])$")

_ESC_TIMEOUT = 0.03

_CSI_KEYS = {
    "A": "up", "B": "down", "C": "right", "D": "left",
    "H": "home", "F": "end",
}
_CSI_TILDE = {
    "1": "home", "2": "insert", "3": "delete", "4": "end",
    "5": "pageup", "6": "pagedown", "7": "home", "8": "end",
}
_SS3_KEYS = {"A": "up", "B": "down", "C": "right", "D": "left",
             "H": "home", "F": "end"}

_SPECIAL = {
    # msvcrt: 0x00/0xE0 oneki + kod
    "H": "up", "P": "down", "K": "left", "M": "right",
    "G": "home", "O": "end", "I": "pageup", "Q": "pagedown",
    "S": "delete", "R": "insert",
}
_PLAIN = {"\r": "enter", "\n": "enter", "\t": "tab", "\x1b": "esc",
          "\x08": "backspace", "\x7f": "backspace", " ": "space"}


def enable_windows_vt() -> bool:
    """Windows konsolunda ANSI/VT isleme + UTF-8 cikis. Diger OS'te True."""
    if os.name != "nt":
        return True
    ok = False
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        k32.SetConsoleOutputCP(65001)
        k32.SetConsoleCP(65001)
        handle = k32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        if k32.GetConsoleMode(handle, ctypes.byref(mode)):
            # ENABLE_PROCESSED_OUTPUT | ENABLE_VIRTUAL_TERMINAL_PROCESSING
            ok = bool(k32.SetConsoleMode(handle, mode.value | 0x0001 | 0x0004))
    except Exception:
        ok = False
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    return ok


def terminal_size() -> Tuple[int, int]:
    s = shutil.get_terminal_size((80, 24))
    return s.columns, s.lines


def _translate_escape(seq: str) -> str:
    """Tam ESC/CSI/SS3 dizisini okunur ada cevirir; SGR fare dizisini aynen dondurur."""
    if seq == "\x1b":
        return "esc"
    if seq.startswith("\x1b[<"):
        return seq
    if seq.startswith("\x1b[") and len(seq) >= 3:
        params, final = seq[2:-1], seq[-1]
        if final == "~":
            return _CSI_TILDE.get(params.split(";")[0], seq)
        key = _CSI_KEYS.get(final)
        return key if key is not None else seq
    if seq.startswith("\x1bO") and len(seq) >= 3:
        return _SS3_KEYS.get(seq[2], seq)
    return seq


def translate_key(first: str, second: Optional[str] = None) -> str:
    """msvcrt tus kodunu okunur ada cevirir (test edilebilir saf fonksiyon)."""
    if first in ("\x00", "\xe0"):
        return _SPECIAL.get(second or "", f"key:{ord(second) if second else 0}")
    if first.startswith("\x1b") and len(first) > 1:
        return _translate_escape(first)
    if first in _PLAIN:
        return _PLAIN[first]
    if first == "\x03":
        return "ctrl+c"
    if len(first) == 1 and ord(first) < 32:
        return "ctrl+" + chr(ord(first) + 96)
    return first


def parse_sgr_mouse(seq: str) -> Optional[Tuple[str, int, int]]:
    """SGR 1006 fare dizisini (olay_adi, x, y) 0-tabanli koordinatlara cozer."""
    if not seq:
        return None
    m = _SGR_MOUSE_RE.match(seq)
    if not m:
        return None
    btn = int(m.group(1))
    x = max(0, int(m.group(2)) - 1)
    y = max(0, int(m.group(3)) - 1)
    if m.group(4) == "m":
        return ("mouse:release", x, y)
    if btn & 64:
        sub = btn & 3
        if sub == 0:
            return ("mouse:scroll_up", x, y)
        if sub == 1:
            return ("mouse:scroll_down", x, y)
        return None
    base = btn & 3
    if (btn & 32) and base == 3:
        return ("mouse:move", x, y)
    if base == 0:
        return ("mouse:left", x, y)
    if base == 1:
        return ("mouse:middle", x, y)
    if base == 2:
        return ("mouse:right", x, y)
    return ("mouse:release", x, y)


def _posix_termios():
    if termios is not None and tty is not None:
        return termios, tty
    import termios as _termios
    import tty as _tty
    return _termios, _tty


class Terminal:
    def __init__(self, out=None, mouse: bool = False):
        self.out = out or sys.stdout
        self.mouse = mouse
        self._active = False
        self._posix_attrs = None
        self._posix_fd: Optional[int] = None

    def size(self) -> Tuple[int, int]:
        return terminal_size()

    @property
    def width(self) -> int:
        return terminal_size()[0]

    @property
    def height(self) -> int:
        return terminal_size()[1]

    def write(self, data: str) -> None:
        self.out.write(data)
        self.out.flush()

    def enter(self) -> None:
        enable_windows_vt()
        if os.name != "nt":
            try:
                if sys.stdin is not None and sys.stdin.isatty():
                    _termios, _tty = _posix_termios()
                    fd = sys.stdin.fileno()
                    if self._posix_attrs is None:
                        self._posix_attrs = _termios.tcgetattr(fd)
                        self._posix_fd = fd
                    _tty.setraw(fd)
            except Exception:
                self._posix_attrs = None
                self._posix_fd = None
        self._active = True
        seq = ALT_ON + CURSOR_HIDE + "\x1b[2J\x1b[H"
        if self.mouse:
            seq += MOUSE_ON
        self.write(seq)

    def leave(self) -> None:
        if self._active:
            self._active = False
            try:
                seq = (MOUSE_OFF if self.mouse else "") + "\x1b[0m" + CURSOR_SHOW + ALT_OFF
                self.write(seq)
            except OSError:
                pass  # stdout kapandi (boru koptu); geri yuklenecek bir sey yok
            if os.name != "nt" and self._posix_attrs is not None:
                try:
                    _termios, _ = _posix_termios()
                    fd = self._posix_fd if self._posix_fd is not None else sys.stdin.fileno()
                    _termios.tcsetattr(fd, _termios.TCSADRAIN, self._posix_attrs)
                except Exception:
                    pass
                finally:
                    self._posix_attrs = None
                    self._posix_fd = None

    def disable_raw_mode(self) -> None:
        self.leave()

    def enable_raw_mode(self) -> None:
        self.enter()

    def move_cursor(self, x: int, y: int) -> None:
        self.write(f"\x1b[{y + 1};{x + 1}H")

    def show_cursor(self, visible: bool = True) -> None:
        self.write(CURSOR_SHOW if visible else CURSOR_HIDE)

    def __enter__(self) -> "Terminal":
        self.enter()
        return self

    def __exit__(self, *exc) -> None:
        self.leave()

    def _read_posix_char(self, timeout_sec: float) -> Optional[str]:
        import select
        try:
            if not select.select([sys.stdin], [], [], max(0.0, timeout_sec))[0]:
                return None
            return sys.stdin.read(1) or None
        except Exception:
            return None

    def _read_posix_escape(self) -> str:
        seq = "\x1b"
        nxt = self._read_posix_char(_ESC_TIMEOUT)
        if nxt is None:
            return seq
        seq += nxt
        if nxt == "[":
            while True:
                c = self._read_posix_char(_ESC_TIMEOUT)
                if c is None:
                    break
                seq += c
                if 0x40 <= ord(c) <= 0x7E:
                    break
        elif nxt == "O":
            c = self._read_posix_char(_ESC_TIMEOUT)
            if c is not None:
                seq += c
        return seq

    def _read_windows_escape(self, msvcrt) -> str:
        import time
        seq = "\x1b"
        deadline = time.perf_counter() + _ESC_TIMEOUT
        while True:
            if msvcrt.kbhit():
                c = msvcrt.getwch()
                seq += c
                if len(seq) == 2 and c not in ("[", "O"):
                    break
                if (seq.startswith("\x1b[") and len(seq) >= 3
                        and 0x40 <= ord(seq[-1]) <= 0x7E):
                    break
                if seq.startswith("\x1bO") and len(seq) >= 3:
                    break
                deadline = time.perf_counter() + _ESC_TIMEOUT
            elif time.perf_counter() >= deadline:
                break
            else:
                time.sleep(0.005)
        return seq

    def poll_key(self, timeout_ms: int = 0) -> Optional[str]:
        """Bloklamadan veya timeout_ms kadar bekleyerek tek tus okur; yoksa None."""
        if os.name == "nt":
            import msvcrt
            import time
            if timeout_ms > 0:
                end = time.perf_counter() + (timeout_ms / 1000.0)
                while not msvcrt.kbhit():
                    if time.perf_counter() >= end:
                        return None
                    time.sleep(0.005)
            elif not msvcrt.kbhit():
                return None
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):
                return translate_key(ch, msvcrt.getwch())
            if ch == "\x1b":
                return _translate_escape(self._read_windows_escape(msvcrt))
            return translate_key(ch)
        timeout_sec = max(0.0, timeout_ms / 1000.0)
        ch = self._read_posix_char(timeout_sec)
        if not ch:
            return None
        if ch == "\x1b":
            return _translate_escape(self._read_posix_escape())
        return translate_key(ch)
