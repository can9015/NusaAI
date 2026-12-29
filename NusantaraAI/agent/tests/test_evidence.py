import unittest

from nusantara_ai.evidence import validate_answer, validate_python_code


class EvidenceValidatorTests(unittest.TestCase):
    def test_allows_known_mesh_creation_pattern(self):
        code = '''import bpy
mesh = bpy.data.meshes.new("Mesh")
mesh.from_pydata([(0,0,0),(1,0,0),(0,1,0)], [], [(0,1,2)])
obj = bpy.data.objects.new("Object", mesh)
bpy.context.scene.collection.objects.link(obj)
'''
        report = validate_python_code(code)
        self.assertTrue(report.safe, report.errors)

    def test_rejects_wrong_collection_add(self):
        report = validate_python_code("bpy.context.scene.collection.objects.add(obj)")
        self.assertFalse(report.safe)
        self.assertTrue(any(".link(obj)" in item for item in report.errors))

    def test_rejects_object_link(self):
        report = validate_python_code("obj.link(collection)")
        self.assertFalse(report.safe)

    def test_rejects_collection_passed_to_objects_link(self):
        code = '''
parent = bpy.data.collections.new("Parent")
child = bpy.data.collections.new("Child")
parent.objects.link(child)
'''
        report = validate_python_code(code)
        self.assertFalse(report.safe)
        self.assertTrue(any("mengharapkan Object" in item for item in report.errors))

    def test_rejects_object_passed_to_collection_children_link(self):
        code = '''
parent = bpy.data.collections.new("Parent")
child_object = bpy.data.objects.new("ChildObject", None)
parent.children.link(child_object)
'''
        report = validate_python_code(code)
        self.assertFalse(report.safe)
        self.assertTrue(any("mengharapkan Collection" in item for item in report.errors))

    def test_allows_collection_children_link_with_collection_target(self):
        code = '''
parent = bpy.data.collections.new("Parent")
child = bpy.data.collections.new("Child")
parent.children.link(child)
'''
        report = validate_python_code(code)
        self.assertTrue(report.safe, report.errors)

    def test_rejects_from_pydata_with_too_few_arguments(self):
        report = validate_python_code("mesh.from_pydata(vertices, faces)")
        self.assertFalse(report.safe)

    def test_rejects_dangerous_import_and_execution(self):
        report = validate_python_code("import os\nos.system('whoami')")
        self.assertFalse(report.safe)

    def test_answer_validator_removes_invalid_python_block(self):
        report = validate_answer("Example:\n```python\nobj.link(collection)\n```")
        self.assertFalse(report.safe)
        self.assertEqual(report.checked_code_blocks, 1)

    def test_plain_code_without_python_tag_is_not_misreported_as_validated(self):
        report = validate_answer("```text\nnot python\n```")
        self.assertEqual(report.checked_code_blocks, 0)
        self.assertTrue(report.warnings)


if __name__ == "__main__":
    unittest.main(verbosity=2)
