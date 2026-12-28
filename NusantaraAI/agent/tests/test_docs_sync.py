import tempfile
import unittest
import zipfile
from pathlib import Path

from nusantara_ai.docs_sync import safe_extract_html_zip, _check_official_url


class DocsSyncTests(unittest.TestCase):
    def test_extracts_allowed_html_and_text(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "docs.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("html/index.html", "<h1>Blender</h1>")
                zf.writestr("html/readme.txt", "API docs")
                zf.writestr("html/data.bin", b"skip")
            count, total = safe_extract_html_zip(archive, root / "out")
            self.assertEqual(count, 2)
            self.assertTrue((root / "out/html/index.html").is_file())
            self.assertFalse((root / "out/html/data.bin").exists())

    def test_rejects_posix_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "bad.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("../evil.html", "bad")
            with self.assertRaises(ValueError):
                safe_extract_html_zip(archive, root / "out")

    def test_rejects_windows_backslash_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "bad.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr(r"..\..\evil.html", "bad")
            with self.assertRaises(ValueError):
                safe_extract_html_zip(archive, root / "out")

    def test_rejects_non_official_host(self):
        with self.assertRaises(ValueError):
            _check_official_url("https://docs.blender.example/api/5.3/")

    def test_rejects_plain_http(self):
        with self.assertRaises(ValueError):
            _check_official_url("http://docs.blender.org/api/5.3/")


if __name__ == "__main__":
    unittest.main(verbosity=2)
