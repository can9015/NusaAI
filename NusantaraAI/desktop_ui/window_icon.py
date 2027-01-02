"""Ikon OnoAI pada title bar dan taskbar Windows."""
import ctypes
import os
from pathlib import Path

ICON = str(Path(__file__).parent / "web" / "assets" / "brand" / "onoai.ico")


def apply(window):
    if os.name != "nt":
        return
    from ctypes import wintypes
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("NusaAI.OnoAI")
    user32 = ctypes.WinDLL("user32")
    user32.FindWindowW.restype = wintypes.HWND
    user32.LoadImageW.restype = wintypes.HANDLE
    user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                  ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

    def shown():
        hwnd = user32.FindWindowW(None, "OnoAI")
        for kind, size in ((0, 16), (1, 32)):
            handle = user32.LoadImageW(None, ICON, 1, size, size, 0x10)
            if hwnd and handle:
                user32.SendMessageW(hwnd, 0x80, kind, handle)

    window.events.shown += shown
