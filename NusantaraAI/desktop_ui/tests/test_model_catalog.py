"""Daftar model: semua yang terpasang tampil, model embedding tidak bisa dipilih untuk chat."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import models_gate


class CatalogTest(unittest.TestCase):
    def test_embedding_ditandai(self):
        abilities = {"bge-m3:latest": ["embedding"], "qwen3.5:4b": ["completion", "vision"]}
        with mock.patch.object(models_gate, "installed", return_value=set(abilities)), \
                mock.patch.object(models_gate, "_capabilities", abilities.get):
            items = {m["model"]: m for m in models_gate.catalog()["items"]}
        self.assertFalse(items["bge-m3:latest"]["chat"])
        self.assertTrue(items["qwen3.5:4b"]["chat"] and items["qwen3.5:4b"]["vision"])


if __name__ == "__main__":
    unittest.main()
