"""Simpan isi preview menjadi file lewat skill backend `file`."""
import base64
from pathlib import Path

import webview

import bridge


class FilesApi:
    def export_document(self, name, content, fmt):
        if bridge.MOCK:
            return {"ok": False, "error": "Mode simulasi: ekspor tidak tersedia."}
        try:
            data = base64.b64decode(bridge._call("/api/export", {"content": content, "format": fmt})["data"])
            path = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename=f"{name}.{fmt}")
            if not path:
                return {"ok": True, "saved": False}
            target = Path(path if isinstance(path, str) else path[0])
            if target.suffix.lower() != f".{fmt}":
                target = target.with_name(f"{target.name}.{fmt}")
            target.write_bytes(data)
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "saved": True}
