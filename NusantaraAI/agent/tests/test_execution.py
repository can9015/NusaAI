import unittest

from nusantara_ai.execution import ExecutionRejected, build_action_script, validate_approved_plan
from nusantara_ai.evidence import validate_python_code


class ExecutionTemplateTests(unittest.TestCase):
    def test_box_template_uses_verified_creation_and_link_order(self):
        operation = {"op": "create_box", "name": "AI_Box", "args": {"dimensions": [2, 3, 1], "location": [1, 2, 0], "collection": "NUSA_GENERATED"}}
        code = build_action_script(operation)
        self.assertLess(code.index("bpy.data.meshes.new"), code.index("bpy.data.objects.new"))
        self.assertIn("collection.objects.link(obj)", code)
        self.assertNotIn("objects.add", code)
        self.assertTrue(validate_python_code(code).safe)

    def test_template_does_not_relink_existing_collection(self):
        operation = {"op": "create_box", "name": "AI_Box", "args": {"dimensions": [1, 1, 1], "location": [0, 0, 0], "collection": "NUSA_GENERATED"}}
        code = build_action_script(operation)
        self.assertIn("_is_in_scene", code)
        self.assertIn("refusing to relink it automatically", code)
        self.assertEqual(code.count("bpy.context.scene.collection.children.link(collection)"), 1)

    def test_road_template_generates_closed_strip_faces(self):
        operation = {"op": "create_road_strip", "name": "AI_Road", "args": {"points": [[0, 0, 0], [5, 0, 0]], "width": 3, "thickness": 0.15, "collection": "NUSA_GENERATED"}}
        code = build_action_script(operation)
        self.assertIn("mesh.from_pydata(vertices, [], faces)", code)
        self.assertIn("collection.objects.link(obj)", code)
        self.assertTrue(validate_python_code(code).safe)

    def test_persisted_plan_is_revalidated_before_execution(self):
        plan = {
            "title": "Box", "summary": "Create box", "assumptions": [],
            "operations": [{"step_id": "box", "op": "create_box", "name": "AI_Box", "depends_on": [], "args": {"dimensions": [1, 1, 1], "location": [0, 0, 0], "collection": "NUSA_GENERATED"}}],
            "verification": [],
            "safety": {"requires_explicit_approval": True, "existing_objects_mutable": False, "delete_allowed": False},
        }
        validated = validate_approved_plan(plan, {"Camera"})
        self.assertEqual(validated["operations"][0]["op"], "create_box")
        plan["operations"][0]["op"] = "delete_object"
        with self.assertRaises(ExecutionRejected):
            validate_approved_plan(plan, {"Camera"})

    def test_rejects_invalid_name(self):
        operation = {"op": "create_box", "name": "../Cube", "args": {"dimensions": [1, 1, 1], "location": [0, 0, 0], "collection": "Generated"}}
        with self.assertRaises(ExecutionRejected):
            build_action_script(operation)

    def test_rejects_unknown_operation(self):
        operation = {"op": "delete_object", "name": "Cube", "args": {}}
        with self.assertRaises(ExecutionRejected):
            build_action_script(operation)


if __name__ == "__main__":
    unittest.main(verbosity=2)
