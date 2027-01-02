"""Fungsi desktop Windows: notifikasi, lokasi unduhan, jalan saat startup, dan ukuran folder."""
import os
import re
import subprocess
from pathlib import Path

import webview

from core import store

APP = Path(__file__).resolve().parents[3]
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
# teks dikirim lewat variabel lingkungan, tidak pernah disisipkan ke skrip
TOAST = """Add-Type -AssemblyName System.Windows.Forms,System.Drawing
$n=New-Object System.Windows.Forms.NotifyIcon
$n.Icon=New-Object System.Drawing.Icon($env:ONOAI_ICON)
$n.Visible=$true
$n.ShowBalloonTip(5000,$env:ONOAI_TITLE,$env:ONOAI_BODY,'Info')
Start-Sleep 6
$n.Dispose()"""


def notify(title, body):
    """Notifikasi Windows; di sistem lain tidak melakukan apa-apa."""
    if os.name != "nt":
        return False
    env = {**os.environ, "ONOAI_TITLE": str(title)[:60] or "OnoAI", "ONOAI_BODY": str(body)[:200] or " ",
           "ONOAI_ICON": str(APP / "desktop_ui" / "web" / "assets" / "brand" / "onoai.ico")}
    try:
        subprocess.Popen(["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-Command", TOAST], env=env,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:
        return False
    return True


def download_dir():
    """Folder pilihan pengguna, atau folder Downloads milik Windows."""
    chosen = store.load().get("download_dir")
    if chosen and Path(chosen).is_dir():
        return Path(chosen)
    if os.name == "nt" and Path("F:/Downloads").is_dir():
        return Path("F:/Downloads")
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
                value = winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")[0]
            return Path(os.path.expandvars(value))
        except OSError:
            pass
    return Path.home() / "Downloads"


def choose_path(window, name):
    """Tujuan penyimpanan file; None bila dibatalkan."""
    if store.load().get("ask_download", True):
        path = window.create_file_dialog(webview.SAVE_DIALOG, save_filename=name)
        if not path:
            return None
        return Path(path if isinstance(path, str) else path[0])
    folder = download_dir()
    folder.mkdir(parents=True, exist_ok=True)
    clean = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", str(name)).strip(" .") or "file"
    target, number = folder / clean, 1
    while target.exists():
        target = folder / f"{Path(clean).stem} ({number}){Path(clean).suffix}"
        number += 1
    notify("Tersimpan", str(target))
    return target


def startup_command():
    python = APP / "agent" / ".venv" / "Scripts" / "pythonw.exe"
    return f'"{python}" "{APP / "desktop_ui" / "app_ui.py"}"'


def startup_enabled():
    if os.name != "nt":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, "OnoAI")[0] == startup_command()
    except OSError:
        return False


def set_startup(on):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if on:
            winreg.SetValueEx(key, "OnoAI", 0, winreg.REG_SZ, startup_command())
        else:
            try:
                winreg.DeleteValue(key, "OnoAI")
            except FileNotFoundError:
                pass


def folder_size(folder):
    total = 0
    for root, _, names in os.walk(folder):
        for name in names:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                pass
    return total
