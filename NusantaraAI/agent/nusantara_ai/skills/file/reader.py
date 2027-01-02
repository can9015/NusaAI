"""Membaca lampiran menjadi bagian teks atau gambar halaman."""
from __future__ import annotations

import base64
import csv
import io
import zipfile
from dataclasses import dataclass

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff")
MAX_SIDE = 2000
MAX_SCAN_PAGES = 10
UNSUPPORTED = {".doc": "simpan ulang sebagai .docx", ".xls": "simpan ulang sebagai .xlsx",
               ".ppt": "simpan ulang sebagai .pptx"}
ZIP_MAX_ENTRIES = 200
ZIP_MAX_ENTRY = 1_000_000
ZIP_MAX_TOTAL = 5_000_000


class ReadError(ValueError):
    """File tidak dapat dibaca; pesannya aman ditampilkan ke pengguna."""


@dataclass
class Part:
    name: str
    text: str = ""
    image: str = ""  # PNG/JPEG base64 tanpa awalan data URL
    info: str = ""  # fakta yang dihitung program (bukan tebakan model)
    opaque: bool = False  # isinya tidak bisa dibaca, hanya info file


def _encode(image) -> str:
    from PIL import ImageOps

    image = ImageOps.exif_transpose(image)
    if image.mode in ("RGBA", "LA", "P"):  # latar transparan menjadi putih, bukan hitam
        from PIL import Image

        image = image.convert("RGBA")
        image = Image.alpha_composite(Image.new("RGBA", image.size, "#ffffff"), image)
    image = image.convert("RGB")
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=92)
    return base64.b64encode(buffer.getvalue()).decode()


def table(rows: list[list[str]]) -> str:
    """Baris data menjadi tabel markdown."""
    rows = [[str(cell).replace("|", "\\|").replace("\n", " ").strip() for cell in row] for row in rows]
    rows = [row for row in rows if any(row)]
    if not rows:
        return ""
    width = max(map(len, rows))
    lines = ["| " + " | ".join(row + [""] * (width - len(row))) + " |" for row in rows]
    lines.insert(1, "|" + " --- |" * width)
    return "\n".join(lines)


def _pdf(name: str, raw: bytes) -> list[Part]:
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument(raw)
    parts: list[Part] = []
    scanned = 0
    for number, page in enumerate(document, 1):
        label = f"{name} hal. {number}"
        text = page.get_textpage().get_text_range().replace("\r\n", "\n").strip()
        if text:
            parts.append(Part(label, text=text))
            continue
        scanned += 1
        if scanned > MAX_SCAN_PAGES:
            raise ReadError(f"{name}: lebih dari {MAX_SCAN_PAGES} halaman hasil pindai. Pecah file terlebih dahulu.")
        parts.append(Part(label, image=_encode(page.render(scale=2.5).to_pil())))
    return parts


def _docx(raw: bytes) -> str:
    from docx import Document
    from docx.table import Table

    lines = []
    for block in Document(io.BytesIO(raw)).iter_inner_content():
        if isinstance(block, Table):
            lines += ["", table([[cell.text for cell in row.cells] for row in block.rows]), ""]
            continue
        style = block.style.name if block.style is not None else ""
        level = style.removeprefix("Heading ")
        if style == "Title":
            lines.append("# " + block.text)
        elif level != style and level.isdigit():
            lines.append("#" * min(int(level), 4) + " " + block.text)
        elif style.startswith("List") and block.text:
            lines.append("- " + block.text)
        else:
            lines.append(block.text)
    return "\n".join(lines).strip()


def _xlsx(raw: bytes) -> str:
    from openpyxl import load_workbook

    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    out = []
    for sheet in book.worksheets:
        rows = [["" if v is None else v for v in row] for row in sheet.iter_rows(values_only=True)]
        out.append(f"## {sheet.title}\n\n{table(rows)}")
    return "\n\n".join(out)


def _sheet_info(raw: bytes) -> str:
    from openpyxl import load_workbook

    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    sheets = []
    for sheet in book.worksheets:
        rows = [r for r in sheet.iter_rows(values_only=True) if any(v is not None for v in r)]
        sheets.append(f"'{sheet.title}' ({len(rows)} baris terisi)")
    return f"Excel dengan {len(sheets)} sheet: " + ", ".join(sheets) + "."


def _pptx(raw: bytes) -> str:
    from pptx import Presentation

    out = []
    for number, slide in enumerate(Presentation(io.BytesIO(raw)).slides, 1):
        lines = [f"## Slide {number}"]
        for shape in slide.shapes:
            if shape.has_text_frame:
                lines.append(shape.text_frame.text)
            elif shape.has_table:
                lines.append(table([[c.text for c in row.cells] for row in shape.table.rows]))
        out.append("\n".join(lines))
    return "\n\n".join(out)


def _size(number: int) -> str:
    return f"{number / 1e6:.2f} MB" if number >= 1e6 else f"{max(1, round(number / 1e3))} KB" if number else "0 KB"


def _zip(name: str, raw: bytes) -> Part:
    """Daftar isi dan isi teks di dalam ZIP; semuanya di memori, tidak diekstrak ke disk."""
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = [e for e in archive.infolist() if not e.is_dir()]
        rows = [["Nama", "Ukuran"]] + [[e.filename, _size(e.file_size)] for e in entries[:ZIP_MAX_ENTRIES]]
        sections, total = [], 0
        for entry in entries[:ZIP_MAX_ENTRIES]:
            extension = entry.filename[entry.filename.rfind("."):].lower() if "." in entry.filename else ""
            if (entry.flag_bits & 1 or entry.file_size > ZIP_MAX_ENTRY or total + entry.file_size > ZIP_MAX_TOTAL
                    or extension in IMAGE_EXT or extension == ".zip"):
                continue
            total += entry.file_size
            try:
                with archive.open(entry) as handle:
                    data = handle.read(ZIP_MAX_ENTRY + 1)
                if len(data) > ZIP_MAX_ENTRY:
                    continue
                inner = read(entry.filename, base64.b64encode(data).decode())
            except (ReadError, RuntimeError, OSError, zipfile.BadZipFile, NotImplementedError):
                continue
            text = "\n".join(p.text for p in inner if p.text and not p.opaque)
            if text:
                sections.append(f"## {entry.filename}\n\n{text}")
    info = f"ZIP berisi {len(entries)} file, total {_size(sum(e.file_size for e in entries))}."
    if any(e.flag_bits & 1 for e in entries):
        info += " Ada file berkata sandi yang tidak dibuka."
    if len(entries) > ZIP_MAX_ENTRIES:
        info += f" Hanya {ZIP_MAX_ENTRIES} pertama yang diperiksa."
    return Part(name, text="\n\n".join([table(rows), *sections]), info=info)


def _opaque(name: str, raw: bytes) -> Part:
    """File yang isinya tidak bisa dibaca: laporkan hanya fakta yang pasti."""
    kinds = ((b"Rar!", "arsip RAR"), (b"7z\xbc\xaf", "arsip 7-Zip"), (b"MZ", "program Windows"),
             (b"ID3", "audio MP3"), (b"RIFF", "media RIFF (WAV/AVI/WEBP)"), (b"BLENDER", "file Blender"),
             (b"SQLite format 3", "database SQLite"), (b"\x1f\x8b", "arsip GZIP"))
    kind = next((label for magic, label in kinds if raw.startswith(magic)), "")
    if not kind and raw[4:8] == b"ftyp":
        kind = "video atau audio MP4"
    info = (f"{name}: {kind or 'file biner'}, ukuran {_size(len(raw))}. Isinya belum bisa saya baca, "
            "jadi saya tidak akan menebak.")
    return Part(name, info=info, opaque=True)


def _text(name: str, raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    if b"\x00" in raw[:4096]:
        raise ReadError(f"{name}: berisi data biner.")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


def read(name: str, data_url: str) -> list[Part]:
    lowered = name.lower()
    extension = lowered[lowered.rfind("."):] if "." in lowered else ""
    if extension in UNSUPPORTED:
        raise ReadError(f"{name}: format lama belum didukung, {UNSUPPORTED[extension]}.")
    raw = base64.b64decode(data_url.split(",", 1)[-1])
    try:
        if extension in IMAGE_EXT:
            from PIL import Image

            return [Part(name, image=_encode(Image.open(io.BytesIO(raw))))]
        if extension == ".zip":
            return [_zip(name, raw)]
        if extension == ".pdf":
            return _pdf(name, raw)
        office = {".docx": _docx, ".xlsx": _xlsx, ".xlsm": _xlsx, ".pptx": _pptx}.get(extension)
        if office:
            text = office(raw)
            info = _sheet_info(raw) if office is _xlsx else ""
            return [Part(name, text=text, info=info)]
        if b"\x00" in raw[:4096] and not raw.startswith((b"\xff\xfe", b"\xfe\xff")):
            return [_opaque(name, raw)]
        text = _text(name, raw)
        info = ""
        if extension == ".csv":
            rows = list(csv.reader(io.StringIO(text), delimiter=";" if text.count(";") > text.count(",") else ","))
            info = f"CSV: {len(rows)} baris (termasuk judul kolom), {max(map(len, rows), default=0)} kolom."
            text = table(rows)
        return [Part(name, text=text.strip(), info=info)]
    except (ReadError, ImportError):
        raise
    except Exception as exc:
        raise ReadError(f"{name}: file rusak, terkunci, atau tidak sesuai ekstensinya ({type(exc).__name__}).") from exc
