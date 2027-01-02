"""API lengkap untuk jendela: chat + pengaturan."""
import base64
import re

import bridge
from features.audit import AuditApi
from features.files import FilesApi
from features.memory import build_archive
from features.prefs import PrefsApi
from features.prefs.desktop import choose_path
from features.remove_bg import RemoveBgApi
from features.thinking import status_text
from features.update import UpdateApi

from . import chat_api, plugins, store


def needs_blender(payload):
    """Mode Blender, atau prompt Blender live saat plugin Blender aktif."""
    if payload.get("kind") == "blender":
        return True
    text = str(payload.get("message", "")).casefold()
    return bool(store.load()["plugins"].get("blender") and re.search(r"\bblender\b", text)
                and re.search(r"\b(mcp|live|scene|cube|object|objek|collection|mesh)\b", text))
from features.studio.api import StudioApi
from features.prefs.desktop import download_dir
import uuid
from pathlib import Path

def autosave(title, data_url):
    """Setiap gambar hasil (remove BG dan lainnya) langsung tersimpan di folder unduhan."""
    try:
        folder = download_dir() / "OnoAI"
        folder.mkdir(parents=True, exist_ok=True)
        name = Path(str(title or "gambar")).stem[:60] or "gambar"
        kind = data_url[11:data_url.index(";")].replace("jpeg", "jpg")
        (folder / f"{name}_{uuid.uuid4().hex[:6]}.{kind}").write_bytes(base64.b64decode(data_url.split(",", 1)[1]))
    except (OSError, ValueError):
        pass  # gambar tetap tampil di chat


class Api(UpdateApi, FilesApi, RemoveBgApi, AuditApi, PrefsApi, StudioApi, chat_api.Api):
    def __init__(self, server):
        super().__init__()
        self._server = server

    def save(self, chats):
        if store.load()["history"]:
            super().save(chats)

    def clear_history(self):
        chat_api.DATA.unlink(missing_ok=True)

    def get_settings(self):
        return store.load()

    def set_settings(self, data):
        store.save(data)

    def server_info(self):
        s = self._server
        return {"ready": s.ready.is_set(), "error": s.error, "url": bridge.URL, "token": s.token}

    def blender_status(self):
        return plugins.blender_status()

    def save_image(self, name, data_url):
        target = choose_path(self._window, name)
        if target:
            target.write_bytes(base64.b64decode(data_url.split(",", 1)[1]))

    def _emit(self, run_id, event):
        if event.get("type") == "error" and "Cannot connect to Blender" in str(event.get("message")):
            event = {"type": "error", "message": "Belum bisa terhubung ke Blender. Buka Blender, jalankan server MCP, lalu Try again."}
        image = str(event.get("image", ""))
        if event.get("type") == "artifact" and image.startswith("data:image/"):
            autosave(event.get("title"), image)
        super()._emit(run_id, event)

    def _run(self, run_id, payload, stop):
        def status(text):
            self._emit(run_id, {"type": "status", "text": text})

        error = ""
        if not self._server.ready.is_set():
            status("Menunggu server…")
            if not self._server.ready.wait(60):
                error = self._server.error or "Server belum siap."
        kind = payload.get("kind")
        blender = needs_blender(payload)
        if not error and blender and not bridge.MOCK:
            error = plugins.ensure_blender(status, stop)
        if error:
            self._emit(run_id, {"type": "error", "message": error})
            self._emit(run_id, {"type": "done"})
            return
        status(status_text(payload, blender))
        settings = store.load()
        payload = {**payload, "web": bool(settings["web"]), "memory": []}
        if settings["memory"] and settings["history"] and not blender:
            payload["memory"] = build_archive(self.load(), payload.get("history") or [])
        super()._run(run_id, payload, stop)
