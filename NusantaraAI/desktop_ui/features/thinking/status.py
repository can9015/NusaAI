"""Memilih teks indikator berpikir berdasarkan lampiran dan isi pesan."""
import re

RULES = (
    (r"\b(buat|buatkan|buatin|bikin|bikinin|gambarin)\b.*\b(gambar|logo|poster|ikon|ilustrasi)\b|\bgambarin\b", "Menggambar…"),
    (r"\b(buat|buatkan|buatin|bikin|bikinin|tulis|susun)\b.*\b(word|docx|dokumen|surat|pdf|excel|exel|presentasi|powerpoint|zip)\b", "Menyusun file…"),
    (r"\b(terjemah\w*|translate)\b", "Menerjemahkan…"),
    (r"\b(ringkas\w*|rangkum\w*)", "Merangkum isi…"),
    (r"\b(kode|code|script|skrip|bug|error|fungsi|function|python|javascript)\b", "Menganalisis kebutuhan kode…"),
    (r"\b(jelaskan|apa itu|mengapa|kenapa|bagaimana|gimana)\b", "Menyiapkan penjelasan…"),
    (r"\b(saran\w*|sarankan|rekomendasi\w*|sebaiknya|ide)\b", "Mempertimbangkan saran…"),
    (r"^\W*(halo|hai|hi|pagi|siang|sore|malam|terima kasih|makasih|mantap|oke?)\b", "Membalas…"),
)


def status_text(payload, blender=False):
    if blender:
        return "Membaca scene Blender…"
    message = str(payload.get("message", "")).casefold()
    files = payload.get("files") or []
    if files:
        images = all(str(f.get("type", "")).startswith("image/") for f in files)
        if images and re.search(r"background|bagro|latar|\bbg\b|transparan", message) \
                and not re.search(r"\b(baca|ketik|salin|tulis)", message):
            return "Mengolah latar gambar…"
        if re.search(r"ketik|salin|transkrip|tulis", message):
            return "Membaca tulisan lalu mengetik ulang…" if images else "Menyalin isi dokumen…"
        if re.search(r"\b(word|docx|pdf|excel|exel|xlsx)\b", message):
            return "Menyusun dokumen…"
        return "Mengamati gambar…" if images else "Membaca file…"
    for pattern, label in RULES:
        if re.search(pattern, message):
            return label
    if payload.get("kind") == "code":
        return "Menulis kode…"
    return "Memahami pertanyaan Anda…"
