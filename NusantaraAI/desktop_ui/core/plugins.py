"""Deteksi Blender dan Blender MCP."""
import glob
import os
import shutil
import socket
import subprocess

from .server import AGENT


def mcp_running():
    try:
        with socket.create_connection((os.getenv("NUSA_MCP_HOST", "127.0.0.1"),
                                       int(os.getenv("NUSA_MCP_PORT", "9876"))), 1):
            return True
    except OSError:
        return False


def ensure_blender(status, stop):
    """Buka Blender bila perlu. Mengembalikan pesan error, atau string kosong."""
    if mcp_running():
        return ""
    exe = blender_status()["blender"]
    if not exe:
        return "Blender tidak ditemukan di komputer ini."
    tasks = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe"], capture_output=True, text=True,
                           errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    if "blender.exe" not in tasks.lower():
        status("Membuka Blender…")
        subprocess.Popen([exe])
    status("Menunggu server MCP di Blender…")
    for _ in range(45):
        if mcp_running():
            return ""
        if stop.wait(1):
            return "Dibatalkan."
    return "Blender terbuka, tetapi server MCP belum aktif. Jalankan server dari panel add-on MCP, lalu Try again."


def blender_status():
    exe = shutil.which("blender") or next(iter(sorted(glob.glob(
        r"C:\Program Files\Blender Foundation\*\blender.exe"), reverse=True)), "")
    mcp = os.path.isdir(os.getenv("NUSA_MCP_DIRECTORY", str(AGENT.parent / "blender_mcp" / "mcp")))
    running = mcp_running()
    state = "Running" if running else "Ready" if exe and mcp else "Tidak terpasang"
    return {"blender": exe, "mcp": mcp, "state": state}
