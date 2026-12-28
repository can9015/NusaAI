import unittest

from nusantara_ai.engine import AgentEngine


class EngineRoutingTests(unittest.TestCase):
    def setUp(self):
        self.engine = AgentEngine.__new__(AgentEngine)

    def test_mixed_village_request_is_not_downgraded_to_road_only(self):
        prompt = "Buat lingkungan desa lengkap dengan rumah, pohon, dan jalan."
        self.assertTrue(self.engine._looks_like_modeling_request(prompt))
        self.assertEqual(self.engine._unsupported_modeling_assets(prompt), [
            "rumah", "desa/lingkungan kompleks", "vegetasi"
        ])

    def test_supported_road_request_has_no_unsupported_asset(self):
        prompt = "Buat jalan akses lebar 4 meter."
        self.assertEqual(self.engine._unsupported_modeling_assets(prompt), [])
        self.assertTrue(self.engine._is_modeling_request(prompt))

    def test_house_only_request_is_outside_execution_scope(self):
        prompt = "Buatkan sebuah rumah tradisional."
        self.assertTrue(self.engine._looks_like_modeling_request(prompt))


if __name__ == "__main__":
    unittest.main(verbosity=2)
