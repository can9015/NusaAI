"""Menjalankan backend otomatis dengan token baru di port kosong."""
import atexit
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import bridge

from .store import DIR, INSTALLED

AGENT = Path(__file__).resolve().parents[2] / "agent"


class Server:
    def __init__(self):
        self.ready = threading.Event()
        self.error = ""
        self.token = secrets.token_urlsafe(32)
        self.proc = None

    def start(self):
        if bridge.MOCK:
            return self.ready.set()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        bridge.URL, bridge.TOKEN = f"http://127.0.0.1:{port}", self.token
        env = {**os.environ, "NUSA_API_HOST": "127.0.0.1", "NUSA_API_PORT": str(port), "NUSA_API_TOKEN": self.token}
        if INSTALLED:
            data = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "OnoAI"
            env.setdefault("NUSA_RUNTIME_DIR", str(data / "runtime"))
            env.setdefault("NUSA_KNOWLEDGE_DIR", str(data / "knowledge_sources"))
        DIR.mkdir(parents=True, exist_ok=True)
        with open(DIR / "server.log", "w", encoding="utf-8") as log:
            self.proc = subprocess.Popen(
                [sys.executable, "-m", "nusantara_ai", "serve"], cwd=AGENT, env=env,
                stdout=subprocess.DEVNULL, stderr=log,  # token tidak masuk log
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        atexit.register(self.stop)
        threading.Thread(target=self._wait, daemon=True).start()

    def _wait(self):
        for _ in range(120):
            if self.proc.poll() is not None:
                break
            try:
                with bridge.HTTP.open(bridge.URL + "/health", timeout=1):
                    return self.ready.set()
            except OSError:
                time.sleep(0.5)
        self.error = f"Server gagal berjalan. Lihat {DIR / 'server.log'}"

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
