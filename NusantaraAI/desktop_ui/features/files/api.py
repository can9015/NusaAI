"""Simpan isi preview menjadi file lewat skill backend `file`."""
import base64

import bridge
from features.prefs.desktop import choose_path


class FilesApi:
    def export_document(self, name, content, fmt):
        if bridge.MOCK:
            return {"ok": False, "error": "Mode simulasi: ekspor tidak tersedia."}
        try:
            data = base64.b64decode(bridge._call("/api/export", {"content": content, "format": fmt})["data"])
            target = choose_path(self._window, f"{name}.{fmt}")
            if not target:
                return {"ok": True, "saved": False}
            if target.suffix.lower() != f".{fmt}":
                target = target.with_name(f"{target.name}.{fmt}")
            target.write_bytes(data)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "saved": True}
