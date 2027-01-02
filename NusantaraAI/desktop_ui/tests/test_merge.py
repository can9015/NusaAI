"""Sumber dari beberapa penyedia bergiliran, gambar tidak menggeser sumber teks."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bridge


class MergeTest(unittest.TestCase):
    def test_bergiliran(self):
        web = [{"url": f"w{i}"} for i in range(5)]
        docs = [{"url": "d0"}, {"url": "w0"}]
        pics = [{"url": "p", "thumb": "t"}]
        found = [s["url"] for s in bridge._merge([web, docs, pics])]
        self.assertEqual(found, ["w0", "d0", "w1", "w2", "w3", "p"])


if __name__ == "__main__":
    unittest.main()
