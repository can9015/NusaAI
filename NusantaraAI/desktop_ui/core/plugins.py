"""Deteksi Blender dan Blender MCP."""
import glob
import os
import shutil
import socket

from .server import AGENT


def blender_status():
    exe = shutil.which("blender") or next(iter(sorted(glob.glob(
        r"C:\Program Files\Blender Foundation\*\blender.exe"), reverse=True)), "")
    mcp = os.path.isdir(os.getenv("NUSA_MCP_DIRECTORY", str(AGENT.parent / "blender_mcp" / "mcp")))
    try:
        with socket.create_connection((os.getenv("NUSA_MCP_HOST", "127.0.0.1"),
                                       int(os.getenv("NUSA_MCP_PORT", "9876"))), 1):
            running = True
    except OSError:
        running = False
    state = "Running" if running else "Ready" if exe and mcp else "Tidak terpasang"
    return {"blender": exe, "mcp": mcp, "state": state}
