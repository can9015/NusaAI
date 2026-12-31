"""Jembatan tampilan ke core/updater.py."""
import re
import threading

from core import updater


class UpdateApi:
    def update_status(self):
        return updater.status()

    def update_notes(self, sha=""):
        return updater.notes(sha if re.fullmatch(r"[0-9a-f]{40}", str(sha)) else "")

    def start_update(self):
        latest = updater.status()
        if not latest.get("available"):
            return {"ok": False, "error": "Tidak ada update, atau GitHub tidak terjangkau."}
        try:
            # server dimatikan dulu agar file bisa diganti
            self._server.stop()
            updater.start(latest["latest"])
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
        threading.Timer(0.5, self._window.destroy).start()
        return {"ok": True}
