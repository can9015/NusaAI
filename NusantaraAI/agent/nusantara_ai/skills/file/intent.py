"""Memahami bahasa sehari-hari: normalisasi dan deteksi permintaan membuat file."""
from __future__ import annotations

import re

_SLANG = (
    (r"\b(bikin|bikinin|buatin|buatkan|bikinkan)\b", "buat"),
    (r"\b(jadiin|jadikan)\b", "jadikan"),
    (r"\b(ketikin|ketikkan|ketikan)\b", "ketik"),
    (r"\b(salinin|salinkan)\b", "salin"),
    (r"\b(rangkumin|rangkumkan)\b", "rangkum"),
    (r"\b(ringkasin|ringkaskan)\b", "ringkas"),
    (r"\b(terjemahin|translatein|artiin)\b", "terjemahkan"),
    (r"\b(jelasin|terangin)\b", "jelaskan"),
    (r"\b(gambarin|gambarkan)\b", "buat gambar"),
    (r"\b(rapiin|rapihin)\b", "rapikan"),
    (r"\b(benerin|betulin)\b", "perbaiki"),
    (r"\b(tambahin)\b", "tambahkan"),
    (r"\b(gantiin)\b", "ganti"),
    (r"\b(gimana)\b", "bagaimana"),
)
_VERB = r"\b(buat|generate|susun|desain|rancang|ketik|tulis|tuliskan|jadikan|simpan|export|ekspor)\b"
# urutan penting: jenis yang lebih khusus diperiksa lebih dulu
_KINDS = (
    ("zip", r"\bzip\b"),
    ("pptx", r"\b(powerpoint|pptx?|presentasi|slide)\b"),
    ("xlsx", r"\b(excel|exel|eksel|xlsx|spreadsheet)\b"),
    ("pdf", r"\bpdf\b"),
    ("docx", r"\b(word|docx|dokumen|documen|surat|proposal|makalah|cv|laporan)\b"),
    ("svg", r"\b(gambar|logo|poster|ikon|icon|ilustrasi|banner|stiker|diagram|svg)\b"),
)
_FILENAME = re.compile(r"\b[\w-]+\.(txt|md|py|js|ts|html|css|json|csv|xml|sql|bat|ps1|sh|svg|yaml|yml|ini|toml)\b")
CODE_EXT = ("py", "js", "ts", "html", "css", "json", "csv", "xml", "sql", "bat", "ps1", "sh", "yaml", "yml", "ini",
            "toml", "md", "txt")
_HOW = r"\b(cara|bagaimana|apa itu|apakah|kenapa|mengapa)\b"
_CODE_WORDS = r"\b(kode|code|script|skrip|program|fungsi|function|aplikasi)\b"


def normalize(prompt: str) -> str:
    text = str(prompt).casefold()
    for pattern, word in _SLANG:
        text = re.sub(pattern, word, text)
    return text


def detect_create(prompt: str) -> str | None:
    """Format file yang diminta dibuat (tanpa lampiran), atau None untuk percakapan biasa."""
    text = normalize(prompt)
    if "blender" in text or re.search(_HOW, text) or not re.search(_VERB, text):
        return None
    name = _FILENAME.search(text)
    if name:
        return name[1]
    if re.search(_CODE_WORDS, text):  # "buat kode baca pdf" tetap urusan skill Code
        return None
    # jenis file harus dekat dengan kata kerjanya, bukan sekadar disebut di kalimat
    near = re.search(_VERB + r"(?:\W+\w+){0,4}", text)
    window = near[0] if near else ""
    target = re.search(r"\b(?:ke|jadi|jadikan|dalam|format|bentuk)\s+(?:bentuk\s+|file\s+)?(\w+)", text)
    for scope in (target[1] if target else "", window):
        for kind, pattern in _KINDS:
            if re.search(pattern, scope):
                return kind
    return None
