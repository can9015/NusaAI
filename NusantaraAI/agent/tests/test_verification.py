import unittest

from nusantara_ai.verification import VerificationEngine


class DummyMCP:
    pass


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.verifier = VerificationEngine(DummyMCP())

    def test_existing_object_change_is_reported(self):
        before = {"Cube": {"type": "MESH", "location": [0, 0, 0], "rotation": [0, 0, 0], "scale": [1, 1, 1], "dimensions": [1, 1, 1], "materials": [], "collections": ["Collection"]}}
        after = {"Cube": {"type": "MESH", "location": [1, 0, 0], "rotation": [0, 0, 0], "scale": [1, 1, 1], "dimensions": [1, 1, 1], "materials": [], "collections": ["Collection"]}}
        errors = self.verifier.compare_existing(before, after)
        self.assertTrue(any("location berubah" in item for item in errors))

    def test_existing_mesh_or_modifier_change_is_reported(self):
        before = {"Cube": {"type": "MESH", "mesh": {"vertices": 8, "polygons": 6}, "modifiers": [], "constraints": [], "visibility": {"hide_viewport": False}}}
        after = {"Cube": {"type": "MESH", "mesh": {"vertices": 12, "polygons": 10}, "modifiers": [], "constraints": [], "visibility": {"hide_viewport": False}}}
        errors = self.verifier.compare_existing(before, after)
        self.assertTrue(any("mesh berubah" in item for item in errors))

    def test_missing_old_object_is_reported(self):
        errors = self.verifier.compare_existing({"Cube": {"type": "MESH"}}, {})
        self.assertTrue(any("hilang" in item for item in errors))

    def test_created_box_dimensions_are_checked(self):
        plan = {"operations": [{"op": "create_box", "name": "AI_Box", "args": {"dimensions": [2, 3, 1]}}]}
        facts = {"objects": [{"name": "AI_Box", "type": "MESH"}]}
        details = {"AI_Box": {"dimensions": [2, 3, 1], "mesh": {"vertices": 8, "polygons": 6}}}
        self.assertEqual(self.verifier.verify_created(plan, facts, details), [])

    def test_road_strip_dimensions_and_collection_are_checked(self):
        plan = {"operations": [{"op": "create_road_strip", "name": "AI_Road", "args": {
            "points": [[0.0, 0.0, 0.0], [4.0, 0.0, 0.0]], "width": 2.0, "thickness": 0.2, "collection": "NUSANTARA_AI_GENERATED"
        }}]}
        facts = {"objects": [{"name": "AI_Road", "type": "MESH"}]}
        details = {"AI_Road": {"dimensions": [4.0, 2.0, 0.2], "collections": ["NUSANTARA_AI_GENERATED"]}}
        self.assertEqual(self.verifier.verify_created(plan, facts, details), [])
        details["AI_Road"]["collections"] = ["Collection"]
        errors = self.verifier.verify_created(plan, facts, details)
        self.assertTrue(any("collection" in item.casefold() for item in errors))

    def test_wrong_box_dimensions_are_reported(self):
        plan = {"operations": [{"op": "create_box", "name": "AI_Box", "args": {"dimensions": [2, 3, 1]}}]}
        facts = {"objects": [{"name": "AI_Box", "type": "MESH"}]}
        details = {"AI_Box": {"dimensions": [2, 2, 1]}}
        errors = self.verifier.verify_created(plan, facts, details)
        self.assertTrue(any("tidak sesuai" in item for item in errors))


if __name__ == "__main__":
    unittest.main(verbosity=2)
