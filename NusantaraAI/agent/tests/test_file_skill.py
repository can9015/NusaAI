import asyncio
import base64
import importlib.util
import unittest

from nusantara_ai.skills import file as file_skill
from nusantara_ai.skills.file.reader import read
from nusantara_ai.skills.file.skill import target_format

LIBS = all(importlib.util.find_spec(n) for n in ("docx", "openpyxl", "reportlab", "pypdfium2", "PIL"))
DOC = "# Daftar\n\nNama = **Budi**\n\n| Barang | Kode | Jumlah |\n| --- | --- | --- |\n| Buku | 007 | 12 |"


def url(data: bytes) -> str:
    return "data:x;base64," + base64.b64encode(data).decode()


class FakeModel:
    last_metadata: dict = {}

    def __init__(self):
        self.calls = 0

    async def capabilities(self, model=None):
        return ["vision"]

    async def chat(self, messages, **kwargs):
        self.calls += 1
        return "# Catatan\nBeli gula 2 kg"


class IntentTests(unittest.TestCase):
    def test_target_format(self):
        self.assertEqual(target_format("ubah pdf ini ke word"), "docx")
        self.assertEqual(target_format("ketik tulisan tangan ini muat exel"), "xlsx")
        self.assertEqual(target_format("jadikan PDF"), "pdf")
        self.assertIsNone(target_format("apa isi pdf ini?"))

    def test_background_requests_stay_with_remove_bg(self):
        self.assertTrue(file_skill.is_background_request("hapus background transparan"))
        self.assertFalse(file_skill.is_background_request("ketik tulisan di latar putih ini"))
        self.assertFalse(file_skill.is_background_request("apa isi gambar ini?"))


@unittest.skipUnless(LIBS, "pustaka dokumen belum terpasang")
class FileTests(unittest.TestCase):
    def test_export_then_read_back(self):
        for fmt in ("docx", "xlsx", "pdf"):
            parts = read("a." + fmt, url(file_skill.export(DOC, fmt)))
            text = "\n".join(p.text for p in parts)
            for word in ("Daftar", "Budi", "Buku", "007", "12"):
                self.assertIn(word, text, fmt)

    def test_text_document_converted_without_model(self):
        model = FakeModel()
        result = asyncio.run(file_skill.run(model, "jadikan word", [{"name": "a.txt", "data": url(b"Halo = 1")}]))
        self.assertEqual(result["artifacts"][0]["document"], "Halo = 1")
        self.assertEqual(model.calls, 0)

    def test_image_is_typed_and_verified(self):
        import io

        from PIL import Image

        buffer = io.BytesIO()
        Image.new("RGB", (40, 40), "white").save(buffer, "PNG")
        model = FakeModel()
        result = asyncio.run(file_skill.run(model, "ketik ke word", [{"name": "n.png", "data": url(buffer.getvalue())}]))
        self.assertIn("gula 2 kg", result["artifacts"][0]["document"])
        self.assertEqual(model.calls, 2)

    def test_broken_file_reports_clearly(self):
        result = asyncio.run(file_skill.run(FakeModel(), "baca", [{"name": "a.docx", "data": url(b"rusak")}]))
        self.assertIn("a.docx", result["answer"])


if __name__ == "__main__":
    unittest.main()


class CreateIntentTests(unittest.TestCase):
    def test_everyday_language(self):
        cases = {"bikinin surat izin sakit dong": "docx", "buatin tabel excel belanja": "xlsx",
                 "gambarin logo kopi": "svg", "buat presentasi tentang air": "pptx",
                 "buatkan file hitung.py": "py", "bikin zip proyek web": "zip", "buat jadwal ke pdf": "pdf"}
        for prompt, fmt in cases.items():
            self.assertEqual(file_skill.detect_create(prompt), fmt, prompt)

    def test_normal_chat_and_other_skills_untouched(self):
        for prompt in ("halo apa kabar", "bagaimana cara buat file pdf?", "buat kode python baca pdf",
                       "buat cube di blender", "buat fungsi luas lingkaran", "hapus background transparan",
                       "jelaskan apa itu excel"):
            self.assertIsNone(file_skill.detect_create(prompt), prompt)


class SvgTests(unittest.TestCase):
    def test_svg_is_sanitized(self):
        from nusantara_ai.skills.file.create import clean_svg

        svg = clean_svg('x <svg xmlns="http://www.w3.org/2000/svg" onload="a()"><script>b()</script>'
                        '<image href="http://x/y.png"/><rect width="1"/></svg>')
        for bad in ("script", "onload", "http://x"):
            self.assertNotIn(bad, svg)
        self.assertIn("rect", svg)


@unittest.skipUnless(LIBS, "pustaka dokumen belum terpasang")
class ArchiveTests(unittest.TestCase):
    def test_zip_roundtrip_and_unsafe_names(self):
        import io
        import zipfile

        data = file_skill.export("=== FILE: ../../a.txt ===\nhalo\n=== FILE: C:\\x\\b.py ===\nprint(1)", "zip")
        names = zipfile.ZipFile(io.BytesIO(data)).namelist()
        self.assertEqual(names, ["a.txt", "C_/x/b.py"])
        part = read("z.zip", url(data))[0]
        self.assertIn("halo", part.text)
        self.assertIn("2 file", part.info)

    def test_binary_file_is_not_guessed(self):
        model = FakeModel()
        result = asyncio.run(file_skill.run(model, "jelaskan", [{"name": "a.bin", "data": url(b"MZ\0\0\0")}]))
        self.assertIn("program Windows", result["answer"])
        self.assertEqual(model.calls, 0)

    def test_pptx_export_and_explain_has_preview(self):
        data = file_skill.export("## Air\n- jernih", "pptx")
        result = asyncio.run(file_skill.run(FakeModel(), "jelasin ini", [{"name": "s.pptx", "data": url(data)}]))
        self.assertIn("jernih", result["artifacts"][0]["document"])
