"""API lengkap untuk jendela: chat + pengaturan."""
import bridge

from . import chat_api, plugins, store


class Api(chat_api.Api):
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

    def _run(self, run_id, payload, stop):
        if not self._server.ready.wait(60):
            self._emit(run_id, {"type": "error", "message": self._server.error or "Server belum siap."})
            self._emit(run_id, {"type": "done"})
            return
        super()._run(run_id, payload, stop)
