"""Jembatan Studio Blender. Pilihan 'Selalu izinkan' disimpan di pengaturan."""
from core import store


class StudioApi:
    def studio_allowed(self):
        return bool(store.load().get("blender_always"))

    def studio_allow(self, always):
        data = store.load()
        data["blender_always"] = bool(always)
        store.save(data)
        return True

    def studio_run(self, action, value):
        import bridge
        self._server.ready.wait(60)
        try:
            data = bridge._call("/api/blender/studio", {"action": str(action), "value": str(value)[:4000],
                                                        "model": store.load().get("model", "")})
            return {"ok": True, **data}
        except Exception as exc:
            return {"ok": False, "error": str(exc)[:600]}
