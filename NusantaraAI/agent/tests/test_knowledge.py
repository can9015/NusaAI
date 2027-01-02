import tempfile
import unittest
from pathlib import Path

from nusantara_ai import knowledge


def fake(texts):
    return [[1.0, 0.0] if "garansi" in t else [0.0, 1.0] for t in texts]


class KnowledgeTest(unittest.TestCase):
    def test_finds_relevant_file_and_skips_secrets(self):
        with tempfile.TemporaryDirectory() as temp:
            docs = Path(temp, "docs")
            docs.mkdir()
            (docs / "aturan.txt").write_text("masa garansi satu tahun", "utf-8")
            (docs / "lain.txt").write_text("resep sambal", "utf-8")
            (docs / ".env").write_text("TOKEN=garansi", "utf-8")
            context, names, note = knowledge.search("berapa garansi?", str(docs), Path(temp, "idx"), fake)
            self.assertEqual((names, note), (["aturan.txt"], ""))
            self.assertIn("satu tahun", context)


if __name__ == "__main__":
    unittest.main()
