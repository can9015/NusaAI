"""Menulis dokumen markdown sederhana menjadi docx, pdf, xlsx, atau txt."""
from __future__ import annotations

import io
import os
import re
import zipfile
from html import escape

_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_SEPARATOR = re.compile(r"^\|?[\s:|-]+\|?$")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_NUMBER = re.compile(r"-?(0|[1-9]\d{0,14})")


def blocks(content: str):
    """Menghasilkan (jenis, isi): heading, bullet, table, atau line."""
    rows: list[list[str]] = []
    for line in _ILLEGAL.sub("", content).replace("\r\n", "\n").split("\n"):
        stripped = line.strip()
        if stripped.startswith("|"):
            if not (_SEPARATOR.match(stripped) and "-" in stripped):
                cells = re.split(r"(?<!\\)\|", stripped.strip("|"))
                rows.append([c.strip().replace("\\|", "|") for c in cells])
            continue
        if rows:
            yield "table", rows
            rows = []
        if match := re.match(r"(#{1,4}) (.*)", stripped):
            yield "heading", (len(match[1]), match[2])
        elif match := re.match(r"[-*] (.*)", stripped):
            yield "bullet", match[1]
        else:
            yield "line", line.rstrip()
    if rows:
        yield "table", rows


def _docx(content: str) -> bytes:
    from docx import Document

    document = Document()

    def runs(paragraph, text):
        for index, piece in enumerate(_BOLD.split(text)):
            if piece:
                paragraph.add_run(piece).bold = bool(index % 2)

    for kind, value in blocks(content):
        if kind == "heading":
            runs(document.add_heading(level=value[0]), value[1])
        elif kind == "bullet":
            runs(document.add_paragraph(style="List Bullet"), value)
        elif kind == "table":
            grid = document.add_table(rows=len(value), cols=max(map(len, value)), style="Table Grid")
            for r, row in enumerate(value):
                for c, cell in enumerate(row):
                    runs(grid.cell(r, c).paragraphs[0], cell)
        else:
            runs(document.add_paragraph(), value)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _xlsx(content: str) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font

    book = Workbook()
    sheet = book.active
    sheet.title = "Dokumen"
    widths: dict[int, int] = {}
    row = 1

    def put(column, text, *, bold=False, in_table=False):
        text = _BOLD.sub(r"\1", text)
        cell = sheet.cell(row, column)
        # angka bulat polos menjadi angka; nomor HP/NIK (awalan 0 atau sangat panjang) tetap teks
        if in_table and _NUMBER.fullmatch(text):
            cell.value = int(text)
        else:
            cell.value = text
            cell.data_type = "s"  # teks berawalan "=" tidak dijalankan sebagai rumus
        cell.font = Font(bold=bold)
        cell.alignment = Alignment(vertical="top", wrap_text=in_table)
        if in_table:
            widths[column] = min(60, max(widths.get(column, 10), len(text) + 2))

    for kind, value in blocks(content):
        if kind == "table":
            for number, cells in enumerate(value):
                for column, text in enumerate(cells, 1):
                    put(column, text, bold=number == 0, in_table=True)
                row += 1
            continue
        text = value[1] if kind == "heading" else "• " + value if kind == "bullet" else value
        if text:
            put(1, text, bold=kind == "heading")
        row += 1
    for column, width in widths.items():
        sheet.column_dimensions[sheet.cell(1, column).column_letter].width = width
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _fonts() -> tuple[str, str]:
    """Pakai Arial Windows bila ada agar huruf non-Latin dasar ikut tampil."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    folder = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    normal, bold = os.path.join(folder, "arial.ttf"), os.path.join(folder, "arialbd.ttf")
    if not (os.path.isfile(normal) and os.path.isfile(bold)):
        return "Helvetica", "Helvetica-Bold"
    pdfmetrics.registerFont(TTFont("NusaArial", normal))
    pdfmetrics.registerFont(TTFont("NusaArial-Bold", bold))
    pdfmetrics.registerFontFamily("NusaArial", normal="NusaArial", bold="NusaArial-Bold")
    return "NusaArial", "NusaArial-Bold"


def _pdf(content: str) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    normal, bold = _fonts()
    body = ParagraphStyle("body", fontName=normal, fontSize=11, leading=15)

    def paragraph(text, style=body, **kwargs):
        return Paragraph(_BOLD.sub(r"<b>\1</b>", escape(text, quote=False)), style, **kwargs)

    story = []
    for kind, value in blocks(content):
        if kind == "heading":
            size = 20 - 2 * value[0]
            style = ParagraphStyle("h", parent=body, fontName=bold, fontSize=size, leading=size + 6, spaceAfter=4)
            story.append(paragraph(value[1], style))
        elif kind == "bullet":
            story.append(paragraph(value, ParagraphStyle("b", parent=body, leftIndent=14), bulletText="•"))
        elif kind == "table":
            width = max(map(len, value))
            data = [[paragraph(c) for c in row] + [""] * (width - len(row)) for row in value]
            grid = Table(data, colWidths=[(A4[0] - 108) / width] * width, repeatRows=1)
            grid.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            story.append(grid)
        else:
            story.append(paragraph(value) if value.strip() else Spacer(1, 8))
    buffer = io.BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=54, rightMargin=54, topMargin=54, bottomMargin=54).build(
        story or [Spacer(1, 1)])
    return buffer.getvalue()


def _pptx(content: str) -> bytes:
    from pptx import Presentation

    deck = Presentation()
    slides: list[tuple[str, list[str]]] = []
    for kind, value in blocks(content):
        if kind == "heading":
            slides.append((value[1], []))
            continue
        lines = [" | ".join(row) for row in value] if kind == "table" else [value.strip()]
        for line in filter(None, lines):
            if not slides or len(slides[-1][1]) >= 8:  # slide penuh dilanjutkan ke slide baru
                slides.append((slides[-1][0] if slides else "Presentasi", []))
            slides[-1][1].append(_BOLD.sub(r"\1", line))
    for title, lines in slides or [("Presentasi", [])]:
        slide = deck.slides.add_slide(deck.slide_layouts[1])
        slide.shapes.title.text = _BOLD.sub(r"\1", title)
        slide.placeholders[1].text = "\n".join(lines)
    buffer = io.BytesIO()
    deck.save(buffer)
    return buffer.getvalue()


def zip_entries(content: str) -> list[tuple[str, str]]:
    """Memecah dokumen '=== FILE: nama ===' menjadi (nama aman, isi)."""
    pieces = re.split(r"^=== FILE: (.+?) ===[ \t]*$", content, flags=re.MULTILINE)
    if len(pieces) == 1:
        return [("isi.txt", content)]
    entries: dict[str, str] = {}
    for name, body in zip(pieces[1::2], pieces[2::2]):
        parts = [p for p in re.sub(r'[<>:"|?*\x00-\x1f]', "_", name.replace("\\", "/")).split("/")
                 if p.strip(". ")]
        if parts:
            entries["/".join(parts)] = re.sub(r"\A```\w*\n|\n```\Z", "", body.strip()) + "\n"
    return list(entries.items())


def _zip(content: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in zip_entries(content):
            archive.writestr(name, body)
    return buffer.getvalue()


def export(content: str, fmt: str) -> bytes:
    builder = {"docx": _docx, "pdf": _pdf, "xlsx": _xlsx, "pptx": _pptx, "zip": _zip}.get(fmt)
    if builder:
        return builder(content)
    # selain itu file teks; BOM hanya untuk txt/csv agar Notepad dan Excel membaca UTF-8
    return content.encode("utf-8-sig" if fmt in ("txt", "csv") else "utf-8")
