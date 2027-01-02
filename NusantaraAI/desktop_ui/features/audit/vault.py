"""Token GitHub disimpan terenkripsi (Windows DPAPI, hanya bisa dibuka akun Windows ini)."""
import ctypes
import os

from core import store

_memory = ""  # di luar Windows token hanya ada selama aplikasi terbuka


def _path():
    return store.DIR / "github.bin"


def _crypt(data: bytes, protect: bool) -> bytes:
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]

    buffer = ctypes.create_string_buffer(data, len(data))
    source, result = Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char))), Blob()
    call = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not call(ctypes.byref(source), None, None, None, None, 0, ctypes.byref(result)):
        raise OSError("Windows tidak bisa memproses token.")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        ctypes.windll.kernel32.LocalFree(result.data)


def save(token: str) -> None:
    global _memory
    _memory = token
    if os.name == "nt":
        store.DIR.mkdir(parents=True, exist_ok=True)
        _path().write_bytes(_crypt(token.encode(), True))


def load() -> str:
    if _memory or os.name != "nt":
        return _memory
    try:
        return _crypt(_path().read_bytes(), False).decode()
    except (OSError, ValueError):
        return ""


def clear() -> None:
    global _memory
    _memory = ""
    _path().unlink(missing_ok=True)
