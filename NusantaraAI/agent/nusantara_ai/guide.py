"""Mengenali jenis permintaan, lalu memberi model kerangka jawaban yang sesuai.

Deterministik supaya model kecil tidak perlu menebak bentuk jawabannya sendiri.
"""
from __future__ import annotations

import re

from .core.router import CoreRouter
from .websearch import wants_images

_NEXT = ('Akhiri dengan judul "### Lanjut yang mana?" lalu 2-3 butir pilihan langkah berikutnya. '
         "Tiap butir satu perintah pendek yang bisa langsung dikirim pengguna, sesuai topik ini.")
_SHAPES = (
    ("masalah", r"\b(error|eror|gagal|bug|tidak (bisa|jalan|muncul|berfungsi)|gak (bisa|jalan)|rusak|kendala|masalah|"
     r"not working|fail(s|ed)?|broken|problem)\b",
     "judul '### Kemungkinan penyebab', '### Langkah memperbaiki' (bernomor, urut dari yang paling mudah), "
     "'### Cara memastikan'."),
    ("banding", r"\b(bandingkan|perbandingan|beda(nya)?|perbedaan|vs|versus|lebih (baik|bagus)|pilih mana|mana yang|"
     r"compare|difference|better)\b",
     "satu tabel perbandingan, lalu '### Kesimpulan' yang menyebut kapan memilih masing-masing."),
    ("lanjut", r"\b(lanjut(kan)?|selanjutnya|progres|tahap(an)? berikut\w*|sudah sampai|apa lagi|what next|continue|next step)\b",
     "judul '### Sudah ada', '### Belum', '### Urutan pengerjaan' (bernomor). Hanya tulis yang terbukti di percakapan."),
    ("langkah", r"\b(cara|bagaimana|gimana|langkah|tutorial|panduan|urutan|tahapan|rencana|roadmap|"
                r"mulai dari mana|instruksi|arahan|how|steps|guide|plan)\b",
     "satu kalimat inti, '### Persiapan' bila perlu, '### Urutan pengerjaan' (bernomor), '### Kesimpulan'."),
    ("paham", r"\b(apa itu|jelaskan|pengertian|maksudnya|kenapa|mengapa|konsep|what is|what are|explain|why)\b",
     "satu kalimat inti, '### Penjelasan' dengan butir pendek, '### Contoh', '### Kesimpulan'."),
)
_NEXT_EN = ('End with the heading "### What next?" and 2-3 bullets of possible next steps. '
            "Each bullet is a short request the user can send as is, about this topic.")
_ENGLISH = {
    "masalah": "headings '### Likely causes', '### How to fix' (numbered, easiest first), '### How to verify'.",
    "banding": "one comparison table, then '### Conclusion' saying when to choose each.",
    "lanjut": "headings '### Done', '### Remaining', '### Order of work' (numbered). Only state what the chat shows.",
    "langkah": "one key sentence, '### Preparation' if needed, '### Steps' (numbered), '### Conclusion'.",
    "paham": "one key sentence, '### Explanation' with short bullets, '### Example', '### Conclusion'.",
}
_PLAIN = re.compile(r"^\W*(halo|hai|hello|pagi|siang|sore|malam|terima kasih|makasih|ok(e)?|sip|mantap|"
                    r"terjemahkan|translate|ubah|perbaiki ejaan|ringkas|hi|thanks|thank you)\b")


def instruction(message: str, skill: str = "chat", english: bool = False) -> str:
    """Kerangka jawaban untuk permintaan ini; kosong bila jawaban biasa lebih tepat."""
    text = " ".join(str(message or "").lower().split())
    if skill in ("code", "blender") or "--- file:" in text or CoreRouter._is_code_request(text):
        return ""
    note = ""
    if wants_images(text):
        note = ("Gambar referensi ditampilkan aplikasi di bawah jawaban. Jangan membuat tautan gambar; "
                "jelaskan apa yang perlu diperhatikan dari referensi. ")
    if _PLAIN.match(text) or len(text.split()) < 3:
        return note.strip()
    kind, shape = next(((k, s) for k, pattern, s in _SHAPES if re.search(pattern, text)), ("", ""))
    if not shape:
        return note.strip()
    if english:
        return (f"{note}ANSWER FORMAT for this question: {_ENGLISH[kind]} {_NEXT_EN} "
                "Skip parts that do not apply. Keep simple questions short.")
    return (f"{note}FORMAT JAWABAN untuk pertanyaan ini: {shape} {_NEXT} "
            "Lewati bagian yang tidak relevan. Pertanyaan sederhana tetap dijawab singkat.")
