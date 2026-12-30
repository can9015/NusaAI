"""Cek versi terbaru di branch `stable` GitHub; pemasangan dikerjakan installer/update.ps1."""
import os
import re
import subprocess
import urllib.request
from pathlib import Path

from . import store

APP = Path(__file__).resolve().parents[2]
API = "https://api.github.com/repos/can9015/NusaAI/commits/stable"


def _read(name):
    try:
        return (APP / name).read_text("utf-8-sig").strip()
    except OSError:
        return ""


def start_if_needed():
    """True bila update dimulai dan aplikasi harus menutup diri."""
    if not store.INSTALLED or os.getenv("ONOAI_SKIP_UPDATE") or not store.load()["auto_update"]:
        return False
    try:
        request = urllib.request.Request(API, headers={"Accept": "application/vnd.github.sha", "User-Agent": "OnoAI"})
        with urllib.request.urlopen(request, timeout=4) as response:
            latest = response.read().decode().strip()
    except (OSError, ValueError):
        return False  # offline: lanjut pakai versi yang ada
    if not re.fullmatch(r"[0-9a-f]{40}", latest) or latest in (_read("version.txt"), _read("failed.txt")):
        return False
    subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
                      "-File", str(APP / "installer" / "update.ps1"), "-Sha", latest],
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return True
