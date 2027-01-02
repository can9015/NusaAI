"""Memahami permintaan pengguna atas lampiran, lalu membaca atau mengetik ulang."""
from __future__ import annotations

import asyncio
import os
import re
from pathlib import Path
from typing import Any

from ..remove_bg.skill import parse as parse_background
from .create import create
from .intent import normalize
from .reader import Part, ReadError, read

_INSTRUCTIONS = Path(__file__).with_name("instructions") / "SKILL.md"
_FORMATS = {"word": "docx", "docx": "docx", "dokumen": "docx", "documen": "docx", "document": "docx", "doc": "docx",
            "pdf": "pdf", "excel": "xlsx", "exel": "xlsx", "eksel": "xlsx", "xlsx": "xlsx", "spreadsheet": "xlsx",
            "txt": "txt"}
_NAMES = {"docx": "Word", "pdf": "PDF", "xlsx": "Excel", "txt": "teks"}
_FORMAT_WORD = r"(word|docx|dokumen|documen|document|doc|pdf|excel|exel|eksel|xlsx|spreadsheet|txt)\b"
_DOCUMENT = (r"ketik|salin|transkrip|tulis ulang|tuliskan|terjemah|translate|ringkas|rangkum|rapikan|perbaiki|susun|"
             r"konversi|convert|pindahkan|tabelkan")
_TRANSFORM = (r"terjemah|translate|ringkas|rangkum|rapikan|perbaiki|susun|tambah|ganti|hapus|ubah (isi|kata|kalimat)|"
              r"tabelkan|jadikan tabel|buat(kan)? tabel|urutkan")
_CHUNK = 3000
_QUESTION_LIMIT = 12000


def is_background_request(prompt: str) -> bool:
    """Permintaan soal latar tetap ditangani Remove BG, kecuali jelas diminta membaca."""
    reading = re.search(r"\b(baca|ketik|salin|transkrip|tulis|tuliskan|tulisan|jelaskan)", normalize(prompt))
    if reading:
        return False
    # "ubah background" tanpa warna tetap ke Remove BG, yang akan menjelaskan caranya
    wants_edit = re.search(r"\b(ubah|ganti|edit)\w*\s+(back\s*ground|bac?k?gro?u?n?d|latar|bg)\b", normalize(prompt))
    return parse_background(prompt) is not None or bool(wants_edit)


def target_format(prompt: str) -> str | None:
    """Format tujuan, misalnya 'ubah pdf ini ke word' menghasilkan docx."""
    text = prompt.casefold()
    patterns = (
        r"\b(?:ke|ke dalam|jadi|jadikan|menjadi|dalam|format)\s+(?:bentuk\s+|format\s+|file\s+)?" + _FORMAT_WORD,
        r"\b(?:muat|muatkan|buat|buatkan|simpan|export|ekspor)\s+(?:ke\s+|di\s+|file\s+)?" + _FORMAT_WORD
        + r"(?!\s+(?:ini|itu|tadi|tersebut))",
    )
    for pattern in patterns:
        if found := re.search(pattern, text):
            return _FORMATS[found[1]]
    return None


def _chunks(text: str):
    current = ""
    for line in text.split("\n"):
        if current and len(current) + len(line) > _CHUNK:
            yield current
            current = ""
        current += line + "\n"
    if current.strip():
        yield current


def _clean(answer: str) -> str:
    """Buang pagar kode yang kadang ditambahkan model di sekeliling dokumen."""
    return re.sub(r"\A```[a-z]*\n|\n```\Z", "", answer.strip()).strip()


class _Reader:
    def __init__(self, model: Any):
        self.model = model
        self.vision_model = os.getenv("NUSA_VISION_MODEL", "").strip() or None
        self.system = _INSTRUCTIONS.read_text(encoding="utf-8").strip()

    async def ask(self, content: str, image: str = "", history=(), use_context: bool = True) -> str:
        message: dict[str, Any] = {"role": "user", "content": content}
        if image:
            message["images"] = [image]
        answer = await self.model.chat(
            [{"role": "system", "content": self.system}, *history, message],
            model=self.vision_model if image else None,
            num_predict=4096,
            temperature=0.0,
            use_context=use_context,
        )
        if (getattr(self.model, "last_metadata", None) or {}).get("done_reason") == "length":
            answer += "\n\n[terpotong: isi terlalu panjang]"
        return answer

    async def transcribe(self, part: Part, prompt: str) -> str:
        draft = _clean(await self.ask(
            "Tugas: ketik ulang SELURUH tulisan pada gambar ini (termasuk tulisan tangan).\n"
            "Balas HANYA isi dokumennya dalam markdown: '#' untuk judul, '- ' untuk butir, "
            "tabel dengan '|'. Tanpa pengantar.\n"
            f"Instruksi pengguna: {prompt}", part.image, use_context=False))
        if not draft or os.getenv("NUSA_OCR_VERIFY", "1") == "0":
            return draft
        checked = _clean(await self.ask(
            "Periksa draf berikut terhadap gambar, kata demi kata dan angka demi angka. Perbaiki hanya "
            "salah baca dan salah ketik, tetap patuhi instruksi pengguna. Balas HANYA dokumen lengkapnya.\n"
            f"Instruksi pengguna: {prompt}\n\nDRAF:\n{draft}", part.image, use_context=False))
        # hasil periksa ulang yang jauh berbeda panjangnya kemungkinan bukan dokumen utuh
        return checked if 0.75 <= len(checked) / len(draft) <= 1.35 else draft

    async def transform(self, text: str, prompt: str) -> str:
        results = []
        for chunk in _chunks(text):
            results.append(_clean(await self.ask(
                "Kerjakan instruksi pengguna pada potongan dokumen di bawah. Balas HANYA hasil dokumennya "
                f"dalam markdown.\nInstruksi pengguna: {prompt}\n\nDOKUMEN:\n{chunk}", use_context=False)))
        return "\n\n".join(results)


def _answer(answer: str, **extra) -> dict:
    return {"kind": "answer", "skill": "file", "source": "file_skill", "answer": answer, **extra}


async def run(model: Any, prompt: str, files: list[dict[str, str]], history=None) -> dict:
    text = normalize(prompt)
    asking = re.match(r"\W*(apa|apakah|jelaskan|kenapa|mengapa|bagaimana|berapa|siapa|kapan)\b", text)
    try:
        parts: list[Part] = []
        for item in files:
            parts += await asyncio.to_thread(read, item["name"], item["data"])
    except ReadError as exc:
        return _answer(str(exc))
    except ImportError as exc:
        return _answer(f"Pustaka `{exc.name}` belum terpasang. Jalankan aplikasi dengan skrip terbaru.")
    if not any(p.text or p.image or p.opaque for p in parts):
        return _answer("File tersebut kosong, tidak ada isi yang bisa dibaca.")

    # revisi hasil buatan asisten (gambar, slide, zip, atau kode) menjaga format aslinya
    if len(files) == 1 and files[0].get("doc") and not asking and not target_format(text):
        name = files[0]["name"]
        kind = re.search(r"\.(pptx|zip)\.md$|\.([a-z0-9]+)$", name)
        fmt = kind and (kind[1] or kind[2])
        if fmt and fmt != "md":
            return await create(model, prompt, fmt, history=history, current=parts[0].text,
                                title=name[:kind.start()])
    if all(p.opaque for p in parts):
        return _answer("\n\n".join(p.info for p in parts))

    reader = _Reader(model)
    if any(p.image for p in parts):
        abilities = await model.capabilities(reader.vision_model)
        if abilities and "vision" not in abilities:
            return _answer("Model yang aktif tidak bisa melihat gambar. Pasang model vision, lalu isi "
                           "`NUSA_VISION_MODEL` di file `.env` agent.")

    fmt = target_format(text)
    transform = not asking and re.search(_TRANSFORM, text)
    if not (fmt or transform or (not asking and re.search(_DOCUMENT, text))):
        result = await _question(reader, prompt, parts, history)
        # isi file teks/tabel/arsip ikut ditampilkan di panel kanan
        shown = "\n\n".join(p.text for p in parts if p.text and not p.opaque)
        if shown and not any(f.get("doc") for f in files):
            result["artifacts"] = [{"title": os.path.splitext(files[0]["name"])[0], "document": shown[:100_000],
                                    "format": "txt", "source": True}]
        return result

    pieces = []
    for part in parts:
        if part.opaque:
            continue
        if part.image:
            pieces.append(await reader.transcribe(part, prompt))
        elif transform:
            pieces.append(await reader.transform(part.text, prompt))
        else:  # disalin langsung dari file: tidak ada risiko salah ketik
            pieces.append(part.text)
    document = "\n\n".join(p for p in pieces if p).strip()
    if not document:
        return _answer("Tidak ada tulisan yang berhasil dibaca. Coba foto yang lebih terang dan tegak lurus.")

    images = sum(bool(p.image) for p in parts)
    lines = []
    if images:
        lines.append(f"Saya sudah mengetik ulang {images} gambar/halaman pindai.")
        lines.append("**Saran:** cocokkan nama, angka, dan tanggal dengan aslinya, terutama untuk tulisan tangan.")
    elif transform:
        lines.append("Dokumen sudah saya olah sesuai instruksi.")
        lines.append("**Saran:** baca sekilas hasilnya sebelum diunduh.")
    else:
        lines.append("Isi file sudah saya salin langsung, tanpa diketik ulang oleh model.")
    if "[tidak terbaca]" in document:
        lines.append("Ada bagian yang ditandai **[tidak terbaca]**; lengkapi lewat tab Edit.")
    if "[terpotong" in document:
        lines.append("**Perhatian:** sebagian hasil terpotong karena terlalu panjang. Kirim per halaman.")
    lines.append(f"Preview ada di sisi kanan. Edit bila perlu, lalu unduh sebagai {_NAMES[fmt] if fmt else 'Word, PDF, atau Excel'}.")
    stem = os.path.splitext(files[0]["name"])[0]
    return _answer("\n\n".join(lines), artifacts=[{"title": stem, "document": document, "format": fmt or "docx"}])


async def _question(reader: _Reader, prompt: str, parts: list[Part], history) -> dict:
    past = [{"role": h["role"], "content": h["content"][:1000]} for h in (history or [])[-4:]
            if h.get("role") in ("user", "assistant") and h.get("content")]
    request = (f"{prompt}\n\nJawab dengan jelas. Jika berguna, akhiri dengan satu saran langkah lanjutan "
               "(misalnya mengetik ulang ke Word, PDF, atau Excel).")
    text = "\n\n".join(f"--- {p.name} ---\n{p.text}" for p in parts if p.text)
    facts = "\n".join(p.info for p in parts if p.info)
    if facts:
        request += f"\n\nFakta yang sudah dihitung program:\n{facts}"
    images = [p for p in parts if p.image]
    note = ""
    if len(text) > _QUESTION_LIMIT:
        text = text[:_QUESTION_LIMIT]
        note = "\n\n_Catatan: file panjang, jawaban ini hanya berdasarkan bagian awalnya._"
    if images:
        # satu gambar per panggilan agar konteks model lokal tidak meluap
        answers = []
        for part in images:
            answer = await reader.ask(request, part.image, past)
            answers.append(f"**{part.name}**\n\n{answer}" if len(images) > 1 else answer)
        if text:
            answers.append(await reader.ask(f"{request}\n\nISI FILE:\n{text}", history=past))
        return _answer("\n\n".join(answers) + note)
    answer = await reader.ask(f"{request}\n\nISI FILE:\n{text}", history=past)
    return _answer((facts + "\n\n" if facts else "") + answer + note)
