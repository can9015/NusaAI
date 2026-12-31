"""Cek versi terbaru di branch `stable` GitHub; pemasangan dikerjakan installer/update.ps1."""
import json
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


def _latest():
    """(sha, judul commit) di branch stable; ("", "") bila offline atau jawaban tidak dikenali."""
    try:
        request = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json", "User-Agent": "OnoAI"})
        with urllib.request.urlopen(request, timeout=4) as response:
            data = json.load(response)
        sha, message = str(data["sha"]), str(data["commit"]["message"])
    except (OSError, ValueError, KeyError, TypeError):
        return "", ""
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        return "", ""
    return sha, (message.strip().splitlines() or [""])[0][:80]


def status():
    """Keadaan versi untuk ditampilkan di sidebar."""
    result = {"installed": store.INSTALLED, "version": _read("version.txt")[:7], "available": False}
    if not store.INSTALLED:
        return result
    sha, title = _latest()
    if sha and sha != _read("version.txt"):
        result.update(available=True, latest=sha, title=title, failed=sha == _read("failed.txt"))
    return result


def start(sha):
    subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
                      "-File", str(APP / "installer" / "update.ps1"), "-Sha", sha],
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def start_if_needed():
    """True bila update otomatis dimulai dan aplikasi harus menutup diri."""
    if not store.INSTALLED or os.getenv("ONOAI_SKIP_UPDATE") or not store.load()["update_auto"]:
        return False
    sha, _ = _latest()
    if not sha or sha in (_read("version.txt"), _read("failed.txt")):
        return False
    start(sha)
    return True
