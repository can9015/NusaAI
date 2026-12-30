from __future__ import annotations

import base64
import io
import os
import re

COLORS = {
    "biru muda": "#87ceeb", "biru tua": "#0b2a6f", "biru": "#1e5bd8", "merah": "#d61f1f", "putih": "#ffffff",
    "hitam": "#000000", "hijau": "#1f9d45", "kuning": "#ffd400", "abu": "#9a9a9a", "pink": "#ff8fc0",
    "ungu": "#7b3fbf", "oranye": "#ff8c1a", "orange": "#ff8c1a", "coklat": "#7a4a21",
}
BACKGROUND = r"back\s*ground|\bba[ck]*gro?u?n?d\b|bagro|latar|\bbg\b|belakang"
HELP = "Tulis misalnya: `hapus background transparan` atau `ubah background warna biru` (boleh kode warna #00aaff)."
_session = None


def parse(prompt: str) -> str | None:
    """'transparent', kode warna, atau None bila maksudnya bukan soal latar."""
    text = prompt.casefold()
    if not re.search(BACKGROUND + r"|transparan|tranfaran|transfaran", text):
        return None
    if code := re.search(r"#[0-9a-f]{6}\b", text):
        return code[0]
    for name, value in COLORS.items():
        if re.search(rf"\b{name}\b", text):
            return value
    if re.search(r"hapus|buang|hilangkan|remove|transparan|tranfaran|transfaran", text):
        return "transparent"
    return None


def _process(data_url: str, target: str) -> str:
    global _session
    from PIL import Image, ImageOps
    from rembg import new_session, remove

    if _session is None:
        _session = new_session(os.getenv("NUSA_BG_MODEL", "isnet-general-use"))
    raw = base64.b64decode(data_url.split(",", 1)[-1])
    source = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGBA")
    result = remove(source, session=_session, post_process_mask=False)
    if target != "transparent":
        result = Image.alpha_composite(Image.new("RGBA", result.size, target), result)
    buffer = io.BytesIO()
    result.save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def run(prompt: str, images: list[dict[str, str]]) -> dict:
    target = parse(prompt)
    if target is None:
        return {"kind": "answer", "skill": "remove_bg",
                "answer": "Saat ini saya baru bisa menghapus atau mengganti latar gambar. " + HELP}
    try:
        artifacts = [
            {"title": os.path.splitext(item["name"])[0] + "-hasil.png", "image": _process(item["data"], target)}
            for item in images
        ]
    except ImportError:
        return {"kind": "error", "skill": "remove_bg",
                "answer": 'rembg belum terpasang. Jalankan aplikasi dengan `--with "rembg[cpu]" --with pillow`.'}
    done = "dihapus (transparan)" if target == "transparent" else f"diganti dengan warna {target}"
    return {"kind": "answer", "skill": "remove_bg", "answer": f"Latar {len(artifacts)} gambar sudah {done}.",
            "artifacts": artifacts}
