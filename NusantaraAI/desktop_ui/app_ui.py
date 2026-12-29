"""Launcher NusantaraAI Desktop."""
import json
import os
import threading
from pathlib import Path

import webview

import bridge

DATA = Path(os.getenv("APPDATA", str(Path.home()))) / "NusantaraAI" / "ui_history.json"


class Api:
    def __init__(self):
        self._window = None
        self._stop = threading.Event()
        self._lock = threading.Lock()

    def load(self):
        try:
            return json.loads(DATA.read_text("utf-8"))
        except (OSError, ValueError):
            return []

    def save(self, chats):
        with self._lock:
            DATA.parent.mkdir(parents=True, exist_ok=True)
            tmp = DATA.with_suffix(".tmp")
            tmp.write_text(json.dumps(chats, ensure_ascii=False), "utf-8")
            tmp.replace(DATA)

    def plugins(self):
        try:
            return {"ok": True, "items": bridge.plugins()}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def send(self, run_id, payload):
        self._stop = threading.Event()
        threading.Thread(target=self._run, args=(run_id, payload, self._stop), daemon=True).start()

    def stop(self):
        self._stop.set()

    def _emit(self, run_id, event):
        self._window.evaluate_js(f"onEvent({json.dumps(run_id)},{json.dumps(event)})")

    def _run(self, run_id, payload, stop):
        try:
            for event in bridge.stream(payload):
                if stop.is_set():
                    break
                self._emit(run_id, event)
                if event.get("type") == "done":
                    return
        except Exception as e:
            self._emit(run_id, {"type": "error", "message": str(e)})
        self._emit(run_id, {"type": "done"})

    def export(self, name, text):
        path = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename=name)
        if path:
            target = path if isinstance(path, str) else path[0]
            Path(target).write_text(text, "utf-8")


if __name__ == "__main__":
    api = Api()
    api._window = webview.create_window(
        "NusantaraAI",
        str(Path(__file__).parent / "index.html"),
        js_api=api, width=1200, height=800, min_size=(760, 560),
    )
    webview.start()
