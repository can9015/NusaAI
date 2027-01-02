"""Mencari, memeriksa, dan membuka Blender."""
from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
from pathlib import Path


def blender_exe() -> str:
    found = os.environ.get("ONOAI_BLENDER") or shutil.which("blender")
    if found:
        return found
    base = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
    # versi terbaru dulu: "Blender 5.10" harus di atas "Blender 5.9"
    exes = sorted(base.glob("*/blender.exe"), key=lambda p: [int(n) for n in re.findall(r"\d+", p.parent.name)])
    return str(exes[-1]) if exes else ""


def port_open(port: int = 9876) -> bool:
    try:
        with socket.create_connection(("localhost", port), timeout=1):
            return True
    except OSError:
        return False


def blender_running() -> bool:
    if os.name != "nt":
        return False
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe", "/NH"], capture_output=True,
                         text=True, errors="ignore", creationflags=0x08000000).stdout
    return "blender.exe" in out.lower()


def start_if_closed() -> str:
    """Kosong bila Blender sudah/berhasil dijalankan, selain itu alasan gagalnya."""
    if port_open() or blender_running():
        return ""
    exe = blender_exe()
    if not exe:
        return "blender.exe tidak ditemukan. Isi variabel ONOAI_BLENDER."
    subprocess.Popen([exe])
    return ""
