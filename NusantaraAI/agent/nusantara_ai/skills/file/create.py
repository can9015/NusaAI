"""Membuat file baru (atau merevisi hasil sebelumnya) dari instruksi teks."""
from __future__ import annotations

import ast
import json
import re
import xml.etree.ElementTree as ET
from typing import Any

from .intent import CODE_EXT, normalize

_GUIDE = {
    "docx": "Tulis dokumen lengkap dalam markdown: '#' judul, '- ' butir, tabel dengan '|'.",
    "xlsx": "Tulis HANYA judul '#' dan tabel markdown dengan '|'. Baris pertama adalah nama kolom.",
    "pptx": "Tulis slide dalam markdown: setiap slide diawali '## Judul', lalu butir '- ' yang singkat.",
    "svg": "Balas HANYA satu kode SVG valid dengan xmlns dan viewBox=\"0 0 800 800\". Gambar rapi, teks terbaca, "
           "tanpa script, tanpa gambar atau font dari luar.",
    "zip": "Tulis beberapa file. Awali setiap file dengan baris '=== FILE: nama.ext ===' lalu isinya.",
}
_GUIDE["pdf"] = _GUIDE["txt"] = _GUIDE["docx"]
_NAMES = {"docx": "Word", "pdf": "PDF", "xlsx": "Excel", "pptx": "PowerPoint", "svg": "gambar", "zip": "ZIP",
          "txt": "teks"}
_STOP = {"buat", "tolong", "saya", "aku", "file", "dong", "ya", "yang", "untuk", "dengan", "dalam", "ke", "sebuah",
         "gambar", "dokumen", "word", "pdf", "excel", "zip", "powerpoint", "coba", "bisa"}


def _strip_fence(text: str) -> str:
    found = re.search(r"```[\w+-]*[ \t]*\n(.*?)\n?```", text, re.DOTALL)
    return (found[1] if found else text).strip()


def clean_svg(text: str) -> str:
    """SVG yang aman dan valid; ValueError bila bukan SVG."""
    found = re.search(r"<svg\b.*</svg>", text, re.DOTALL | re.IGNORECASE)
    if not found or "<!ENTITY" in text.upper():
        raise ValueError("Hasil bukan SVG.")
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    try:
        root = ET.fromstring(found[0])
    except ET.ParseError as exc:
        raise ValueError(f"SVG tidak valid: {exc}") from exc
    if not root.tag.startswith("{"):
        root.set("xmlns", "http://www.w3.org/2000/svg")
    for parent in list(root.iter()):
        for child in list(parent):
            if child.tag.rsplit("}", 1)[-1].lower() in {"script", "foreignobject"}:
                parent.remove(child)
        for key, value in list(parent.attrib.items()):
            attr = key.rsplit("}", 1)[-1].lower()
            if attr.startswith("on") or (attr == "href" and not value.startswith("#")):
                del parent.attrib[key]
    return ET.tostring(root, encoding="unicode")


def _title(prompt: str, fmt: str) -> str:
    named = re.search(r"\b([\w-]+)\." + re.escape(fmt) + r"\b", prompt, re.IGNORECASE)
    if named:
        return named[1]
    words = [w for w in re.findall(r"[a-z0-9]+", normalize(prompt)) if w not in _STOP]
    return "-".join(words[:4]) or "hasil"


def _check(document: str, fmt: str) -> str:
    """Catatan hasil pemeriksaan sintaks; kosong bila tidak diperiksa."""
    try:
        if fmt == "py":
            ast.parse(document)
        elif fmt == "json":
            json.loads(document)
        else:
            return ""
    except (SyntaxError, ValueError) as exc:
        return f"**Perhatian:** pemeriksaan sintaks menemukan kesalahan: {exc}"
    return "Sintaks sudah diperiksa. Isinya belum dijalankan."


async def create(model: Any, prompt: str, fmt: str, *, history=None, current: str = "", title: str = "") -> dict:
    guide = _GUIDE.get(fmt) or f"Balas HANYA isi file .{fmt}, tanpa penjelasan dan tanpa pagar kode."
    system = ("Anda asisten Nusantara AI yang membuat file sesuai permintaan. Pahami bahasa sehari-hari dan "
              "konteks percakapan. Gunakan Bahasa Indonesia yang baku tanpa salah ketik, kecuali diminta lain. "
              "Jangan mengarang data pribadi; beri isian seperti [Nama] bila tidak diketahui.\n" + guide)
    past = [{"role": h["role"], "content": h["content"][:1500]} for h in (history or [])[-4:]
            if h.get("role") in ("user", "assistant") and h.get("content")]
    request = prompt if not current else (
        f"Ubah file berikut sesuai instruksi. Balas file LENGKAP.\nInstruksi: {prompt}\n\nFILE:\n{current}")
    messages = [{"role": "system", "content": system}, *past, {"role": "user", "content": request}]
    document = ""
    for attempt in range(2):
        answer = await model.chat(messages, num_predict=4096)
        if fmt == "svg":
            try:
                document = clean_svg(answer)
                break
            except ValueError as exc:
                if attempt:
                    return {"kind": "answer", "skill": "file", "answer":
                            "Model belum berhasil membuat gambar yang valid. Coba uraikan bentuk dan warnanya."}
                messages += [{"role": "assistant", "content": answer},
                             {"role": "user", "content": f"{exc} Kirim ulang hanya kode SVG yang valid."}]
                continue
        # pagar kode hanya dibuang untuk file tunggal; dokumen boleh berisi blok kode
        document = _strip_fence(answer) if fmt in CODE_EXT and fmt not in ("md", "txt") else answer.strip()
        break
    if not document:
        return {"kind": "answer", "skill": "file", "answer": "Model tidak menghasilkan isi. Coba ulangi."}
    lines = [f"Sudah saya {'perbarui' if current else 'buatkan'} file {_NAMES.get(fmt, '.' + fmt)}-nya. "
             "Preview ada di sisi kanan, lengkap dengan tombol unduh."]
    if note := _check(document, fmt):
        lines.append(note)
    if fmt == "svg":
        lines.append("Gambar dibuat sebagai ilustrasi vektor (bukan foto). Bisa diunduh sebagai SVG atau PNG.")
    else:
        lines.append("**Saran:** periksa isinya, terutama bagian dalam [kurung siku] bila ada.")
    if (getattr(model, "last_metadata", None) or {}).get("done_reason") == "length":
        lines.append("**Perhatian:** hasil terpotong karena terlalu panjang.")
    return {"kind": "answer", "skill": "file", "source": "file_skill", "answer": "\n\n".join(lines),
            "artifacts": [{"title": title or _title(prompt, fmt), "document": document, "format": fmt}]}
