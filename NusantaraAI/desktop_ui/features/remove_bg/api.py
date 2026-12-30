"""Jembatan panel Remove BG ke skill backend `remove_bg` lewat /api/chat."""
import bridge

# Perintah tetap agar skill selalu menghasilkan PNG transparan; warna diatur di panel.
PROMPT = "hapus background transparan"


class RemoveBgApi:
    def remove_bg(self, name, data_url):
        if bridge.MOCK:
            return {"ok": True, "image": data_url, "note": "Mode simulasi: latar tidak dihapus."}
        if not self._server.ready.wait(60):
            return {"ok": False, "error": self._server.error or "Server belum siap."}
        try:
            result = bridge._call("/api/chat", {"message": PROMPT, "images": [{"name": name, "data": data_url}]})
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        artifacts = result.get("artifacts") or []
        if not artifacts:
            return {"ok": False, "error": result.get("answer") or "Backend tidak mengembalikan gambar."}
        return {"ok": True, "image": artifacts[0]["image"]}
