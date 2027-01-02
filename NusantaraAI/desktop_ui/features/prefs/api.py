"""Jembatan tampilan ke features/prefs/desktop.py."""
import os
import threading
import time

import webview

from core import store, updater

from . import desktop


def _stay_awake():
    """Menahan komputer agar tidak tidur selama OnoAI terbuka, bila diaktifkan."""
    import ctypes
    while True:
        if store.load().get("keep_awake"):
            ctypes.windll.kernel32.SetThreadExecutionState(1)  # ES_SYSTEM_REQUIRED
        time.sleep(30)


class PrefsApi:
    def __init__(self):
        super().__init__()
        if os.name == "nt":
            threading.Thread(target=_stay_awake, daemon=True).start()

    def app_info(self):
        windows = os.name == "nt"
        return {"version": updater.version(), "installed": store.INSTALLED, "windows": windows,
                "startup": desktop.startup_enabled(), "download_dir": str(desktop.download_dir())}

    def set_startup(self, on):
        if os.name != "nt" or not store.INSTALLED:
            return {"ok": False, "error": "Hanya untuk aplikasi Windows yang dipasang lewat setup."}
        try:
            desktop.set_startup(bool(on))
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True}

    def choose_folder(self):
        path = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        if not path:
            return ""
        return path if isinstance(path, str) else path[0]

    def disk_usage(self):
        return {"app": desktop.folder_size(desktop.APP), "data": desktop.folder_size(store.DIR)}

    def notify(self, title, body):
        return desktop.notify(title, body)
