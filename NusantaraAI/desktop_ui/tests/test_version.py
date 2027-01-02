"""Nomor versi tidak boleh kosong, karena tampil di bawah kotak input."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import updater


class VersionTest(unittest.TestCase):
    def test_version_terisi(self):
        self.assertTrue(updater.version(), "desktop_ui/VERSION kosong atau formatnya salah")


if __name__ == "__main__":
    unittest.main()
