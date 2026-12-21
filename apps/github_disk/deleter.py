"""Safe folder deletion utilities (Recycle Bin via Win32 API or permanent rmtree)."""

from __future__ import annotations

import ctypes
import errno
import os
import shutil
import stat
import sys
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DeleteResult:
    """Outcome of deleting a single folder."""

    path: Path
    success: bool
    error: str = ""


_SHFILEOP_ERRORS: dict[int, str] = {
    0x02: "Hedef klasör veya dosya bulunamadı (kod: 0x02).",
    0x03: "Hedef yol bulunamadı (kod: 0x03).",
    0x05: (
        "Çöp Kutusuna taşıma için erişim engellendi (kod: 0x05). "
        "Başka bir uygulama, terminal veya IDE dosyaları kilitliyor olabilir."
    ),
    0x20: (
        "Dosya başka bir işlem tarafından kullanılıyor (kod: 0x20). "
        "Açık bir terminal, editör/IDE veya arka plan süreci dosyaları kilitliyor olabilir."
    ),
    0x21: (
        "Dosya kilidi nedeniyle Çöp Kutusuna taşınamadı (kod: 0x21). "
        "Başka bir uygulama, terminal veya IDE dosyaları kilitliyor olabilir."
    ),
    0x71: "Kaynak ve hedef aynı olduğu için işlem yapılamadı (kod: 0x71).",
    0x74: "Kök dizin Çöp Kutusuna taşınamaz (kod: 0x74).",
    0x75: "Çöp Kutusu işlemi iptal edildi (kod: 0x75).",
    0x78: (
        "Kaynak dosyaya veya klasöre erişim engellendi (kod: 0x78). "
        "Başka bir uygulama, terminal veya IDE dosyaları kilitliyor olabilir."
    ),
    0x79: (
        "Klasör yolu Windows sınırını aşıyor / çok derin (kod: 0x79). "
        "Çöp Kutusu yerine kalıcı silmeyi deneyebilirsiniz."
    ),
    0x7B: "Geçersiz dosya veya klasör adı (kod: 0x7B).",
    0x7C: (
        "Geçersiz veya çok uzun yol nedeniyle Çöp Kutusuna taşınamadı (kod: 0x7C). "
        "Yol 260 karakteri aşıyorsa kalıcı silmeyi deneyebilirsiniz."
    ),
    0x81: (
        "Dosya veya klasör adı Windows uzunluk sınırını aşıyor (kod: 0x81). "
        "Kalıcı silmeyi deneyebilirsiniz."
    ),
    0x87: (
        "Dosya Çöp Kutusu için çok büyük (kod: 0x87). "
        "Kalıcı silmeyi deneyebilirsiniz."
    ),
    0xCE: (
        "Dosya veya klasör yolu MAX_PATH (260 karakter) sınırını aşıyor (kod: 0xCE). "
        "Kalıcı silmeyi deneyebilirsiniz."
    ),
    0x402: (
        "Windows Çöp Kutusu işlemi başarısız oldu (kod: 0x402). "
        "Yol çok uzun olabilir veya başka bir uygulama/terminal/IDE dosyaları kilitliyor olabilir."
    ),
    0x4C7: "Çöp Kutusu işlemi kullanıcı veya sistem tarafından iptal edildi (kod: 0x4C7).",
    0x10000: "Çöp Kutusu hedefinde hata oluştu (kod: 0x10000).",
}


def _is_reparse_or_symlink(path: Path, st: os.stat_result | None = None) -> bool:
    """Return True if path itself is a symlink or Windows reparse point (e.g. NTFS junction)."""
    try:
        if path.is_symlink():
            return True
        if st is None:
            st = os.lstat(path)
    except OSError:
        return False

    if stat.S_ISLNK(st.st_mode):
        return True

    file_attrs = getattr(st, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
    return bool(file_attrs & reparse_flag)


def _is_safe_target(target: Path, allowed_root: Path) -> tuple[bool, str]:
    """Ensure target is strictly inside allowed_root and not a symlink, junction, or root."""
    try:
        target = Path(target)
        allowed_root = Path(allowed_root)
        resolved_root = allowed_root.resolve()
    except (OSError, ValueError) as exc:
        return False, f"Yol çözümlenemedi: {exc}"

    if not resolved_root.exists() or not resolved_root.is_dir():
        return False, "İzin verilen kök klasör mevcut değil veya geçerli bir klasör değil."

    try:
        abs_target = Path(os.path.abspath(target))
    except (OSError, ValueError) as exc:
        return False, f"Yol çözümlenemedi: {exc}"

    # Inspect the link itself before resolve() can follow symlinks or junctions.
    try:
        st = os.lstat(abs_target)
    except FileNotFoundError:
        return False, "Klasör artık mevcut değil."
    except OSError as exc:
        return False, f"Klasör bilgisi okunamadı: {exc}"

    if _is_reparse_or_symlink(abs_target, st):
        return (
            False,
            "Güvenlik nedeniyle sembolik bağlantı veya NTFS junction (reparse point) silinemez.",
        )

    if not stat.S_ISDIR(st.st_mode):
        return False, "Hedef bir klasör değil."

    try:
        if os.path.samefile(abs_target, resolved_root):
            return False, "Kök klasörün kendisi silinemez."
    except OSError:
        pass

    # Ensure no intermediate directory between allowed_root and target is a symlink/junction.
    cur = abs_target.parent
    reached_root = False
    while True:
        try:
            if os.path.samefile(cur, resolved_root):
                reached_root = True
                break
        except OSError:
            break
        if _is_reparse_or_symlink(cur):
            return (
                False,
                "Hedef yol üzerinde sembolik bağlantı veya NTFS junction tespit edildi; güvenlik nedeniyle silinemez.",
            )
        if cur.parent == cur:
            break
        cur = cur.parent

    try:
        resolved_target = abs_target.resolve()
    except OSError as exc:
        return False, f"Yol çözümlenemedi: {exc}"

    if resolved_target == resolved_root:
        return False, "Kök klasörün kendisi silinemez."
    if not reached_root or resolved_root not in resolved_target.parents:
        return False, "Hedef klasör izin verilen kök dizinin dışında."
    if not resolved_target.exists():
        return False, "Klasör artık mevcut değil."
    return True, ""


def _handle_remove_readonly(func, path: str, exc_info) -> None:
    """Clear read-only attribute on files/directories and retry deletion."""
    orig_exc = exc_info[1] if exc_info and len(exc_info) > 1 else None
    try:
        parent = os.path.dirname(path)
        if parent:
            try:
                p_mode = os.lstat(parent).st_mode
                os.chmod(parent, p_mode | stat.S_IWUSR | stat.S_IRUSR | stat.S_IXUSR)
            except OSError:
                pass

        st_mode = os.lstat(path).st_mode
        if stat.S_ISDIR(st_mode):
            os.chmod(path, st_mode | stat.S_IWUSR | stat.S_IRUSR | stat.S_IXUSR)
        else:
            os.chmod(path, st_mode | stat.S_IWUSR | stat.S_IRUSR)
        func(path)
    except OSError:
        if orig_exc is not None:
            raise orig_exc
        raise


def _format_shfileop_error(code: int, aborted: bool) -> str:
    """Return a clear Turkish error message for a Win32 SHFileOperationW failure."""
    if code == 0 and aborted:
        return "Windows Çöp Kutusu işlemi iptal edildi veya yarıda kesildi."

    msg = _SHFILEOP_ERRORS.get(code)
    if msg is None:
        msg = (
            f"Windows Çöp Kutusu hatası (kod: 0x{code:X} / {code}). "
            "Başka bir uygulama, terminal veya IDE dosyaları kilitliyor olabilir."
        )

    if aborted and code not in (0x75, 0x4C7):
        msg = f"{msg} (İşlem yarıda kesildi.)"
    return msg


def _send_to_recycle_bin_windows(path: Path) -> tuple[bool, str]:
    """Send a folder to the Windows Recycle Bin using SHFileOperationW."""
    shell32 = getattr(getattr(ctypes, "windll", None), "shell32", None)
    if shell32 is None:
        return False, "Windows Shell API (shell32) kullanılamıyor."

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("wFunc", wintypes.UINT),
            ("pFrom", wintypes.LPCWSTR),
            ("pTo", wintypes.LPCWSTR),
            ("fFlags", ctypes.c_uint16),
            ("fAnyOperationsAborted", wintypes.BOOL),
            ("hNameMappings", ctypes.c_void_p),
            ("lpszProgressTitle", wintypes.LPCWSTR),
        ]

    FO_DELETE = 0x0003
    FOF_SILENT = 0x0004
    FOF_NOCONFIRMATION = 0x0010
    FOF_ALLOWUNDO = 0x0040
    FOF_NOERRORUI = 0x0400

    p_from = str(path) + "\0\0"
    op = SHFILEOPSTRUCTW(
        hwnd=None,
        wFunc=FO_DELETE,
        pFrom=p_from,
        pTo=None,
        fFlags=FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI,
        fAnyOperationsAborted=False,
        hNameMappings=None,
        lpszProgressTitle=None,
    )
    try:
        res = int(shell32.SHFileOperationW(ctypes.byref(op)))
    except OSError as exc:
        return False, f"Windows Çöp Kutusu çağrısı başarısız oldu: {exc}"

    aborted = bool(op.fAnyOperationsAborted)
    if res != 0 or aborted:
        return False, _format_shfileop_error(res, aborted)
    return True, ""


def _to_long_path(path: Path) -> str:
    """Add Windows \\\\?\\ prefix to bypass MAX_PATH (260 char) limit."""
    s = os.path.abspath(path)
    if sys.platform == "win32" and not s.startswith("\\\\?\\"):
        if s.startswith("\\\\"):
            return "\\\\?\\UNC\\" + s[2:]
        return "\\\\?\\" + s
    return s


def _strip_long_path_prefix(path_str: str) -> str:
    """Strip Windows \\\\?\\ prefix for readable error messages."""
    if path_str.startswith("\\\\?\\UNC\\"):
        return "\\\\" + path_str[8:]
    if path_str.startswith("\\\\?\\"):
        return path_str[4:]
    return path_str


def _format_permanent_delete_error(exc: OSError) -> str:
    """Translate OSError/PermissionError from rmtree into clear Turkish guidance."""
    winerror = getattr(exc, "winerror", None)
    filename = _strip_long_path_prefix(str(exc.filename)) if getattr(exc, "filename", None) else ""
    target_hint = f" ({filename})" if filename else ""

    if winerror in (32, 33):
        return (
            f"Dosya başka bir işlem tarafından kullanılıyor veya kilitli{target_hint}. "
            "Açık bir terminal, editör/IDE (VS Code vb.) veya arka plan süreci dosyaları kilitliyor olabilir."
        )
    if isinstance(exc, PermissionError) or winerror == 5 or exc.errno in (errno.EACCES, errno.EPERM):
        return (
            f"Erişim engellendi{target_hint}. "
            "Yetki yetersiz olabilir veya başka bir uygulama, terminal ya da IDE dosyaları kilitliyor olabilir."
        )
    if winerror == 145 or exc.errno == errno.ENOTEMPTY:
        return (
            f"Klasör boşaltılamadığı için silinemedi{target_hint}. "
            "Başka bir uygulama, terminal veya IDE içindeki dosyaları kullanıyor olabilir."
        )
    if winerror == 206 or exc.errno == errno.ENAMETOOLONG:
        return f"Dosya veya klasör yolu sistem uzunluk sınırını aşıyor{target_hint}."
    if isinstance(exc, FileNotFoundError):
        return f"Silme sırasında hedef bulunamadı (zaten silinmiş olabilir){target_hint}."
    return f"Kalıcı silme hatası{target_hint}: {exc}"


def delete_folder(
    path: Path,
    allowed_root: Path,
    use_recycle_bin: bool = True,
) -> DeleteResult:
    """Delete a folder safely (to Recycle Bin on Windows by default, or permanently)."""
    path_obj = Path(path)
    root_obj = Path(allowed_root)

    safe, reason = _is_safe_target(path_obj, root_obj)
    if not safe:
        return DeleteResult(path=path_obj, success=False, error=reason)

    try:
        canonical_target = Path(os.path.abspath(path_obj)).resolve()
    except OSError as exc:
        return DeleteResult(path=path_obj, success=False, error=f"Yol çözümlenemedi: {exc}")

    if use_recycle_bin and sys.platform == "win32":
        ok, err = _send_to_recycle_bin_windows(canonical_target)
        return DeleteResult(path=path_obj, success=ok, error=err)

    try:
        shutil.rmtree(_to_long_path(canonical_target), onerror=_handle_remove_readonly)
        return DeleteResult(path=path_obj, success=True)
    except OSError as exc:
        return DeleteResult(
            path=path_obj,
            success=False,
            error=_format_permanent_delete_error(exc),
        )
