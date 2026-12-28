import unittest

from nusantara_ai.api_registry import APISymbolRegistry


class APIRegistryVersionTests(unittest.TestCase):
    def test_catalog_answers_only_for_matching_blender_version(self):
        current = APISymbolRegistry("5.3")
        self.assertIsNotNone(current.answer("Jelaskan bpy.data.meshes.new"))
        other = APISymbolRegistry("5.4")
        self.assertIsNone(other.answer("Jelaskan bpy.data.meshes.new"))
        symbol = other.get("bpy.data.meshes.new")
        self.assertEqual(symbol["version"], "5.3")
        self.assertFalse(symbol["version_match"])
        coverage = other.check_page_coverage()
        self.assertEqual(coverage["verified_signatures"], 0)
        self.assertEqual(coverage["catalog_version"], "5.3")


if __name__ == "__main__":
    unittest.main(verbosity=2)
