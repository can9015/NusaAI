import unittest

from nusantara_ai.core.router import CoreRouter
from nusantara_ai.skills.remove_bg.skill import parse


class RemoveBgTests(unittest.TestCase):
    def test_intent(self):
        self.assertEqual(parse("hapus bagroun foto ini tranfaran"), "transparent")
        self.assertEqual(parse("ubah bagroun warna biru"), "#1e5bd8")
        self.assertEqual(parse("ganti background #00AAFF"), "#00aaff")
        self.assertIsNone(parse("warna baju ini biru?"))

    def test_python_request_uses_code(self):
        router = CoreRouter()
        self.assertEqual(router.route("buat fungsi python luas lingkaran", "auto").skill_id, "code")
        self.assertEqual(router.route("halo", "auto").skill_id, "chat")
