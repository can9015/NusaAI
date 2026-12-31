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
RAW = "https://raw.githubusercontent.com/can9015/NusaAI/{}/NusantaraAI/desktop_ui/{}"
NUMBER = re.compile(r"\d+(\.\d+){1,4}")


def _read(name):
    try:
        return (APP / name).read_text("utf-8-sig").strip()
    except OSError:
        return ""


def _number(text):
    text = text.strip()
    return text if NUMBER.fullmatch(text) else ""


def version():
    """Nomor versi aplikasi (desktop_ui/VERSION), mis. 0.1.1.1."""
    return _number(_read("desktop_ui/VERSION"))


def _remote(sha, name):
    """Isi teks desktop_ui/<name> pada commit tertentu; "" bila tidak bisa diambil."""
    try:
        with urllib.request.urlopen(RAW.format(sha, name), timeout=4) as response:
            return response.read(20000).decode("utf-8-sig", "replace").replace("\r\n", "\n").strip()
    except (OSError, ValueError):
        return ""


def notes(sha=""):
    """Catatan rilis dan readme: milik versi `sha` di GitHub, atau yang terpasang bila sha kosong."""
    read = (lambda name: _remote(sha, name)) if sha else (lambda name: _read("desktop_ui/" + name))
    return {"notes": read("UPDATE.md"), "readme": read("BACA_SAYA.md")}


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
    """Keadaan versi untuk ditampilkan di bawah kotak input."""
    result = {"installed": store.INSTALLED, "version": version(), "available": False, "checked": False}
    if not store.INSTALLED:
        return result
    sha, title = _latest()
    result["checked"] = bool(sha)
    if sha and sha != _read("version.txt"):
        result.update(available=True, latest=sha, title=title, failed=sha == _read("failed.txt"),
                      latest_version=_number(_remote(sha, "VERSION")))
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
