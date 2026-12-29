from __future__ import annotations

import unittest

from api_reference_catalog import API_ENTRIES, FLOW_ORDER, answer_verified_api_query


class FakeKnowledge:
    def __init__(self):
        self.paths = {
            "bpy.data.meshes.new": "bpy.types.BlendDataMeshes.html",
            "mesh.from_pydata": "bpy.types.Mesh.html",
            "bpy.data.objects.new": "bpy.types.BlendDataObjects.html",
            "collection.objects.link": "bpy.types.CollectionObjects.html",
            "collection.children.link": "bpy.types.CollectionChildren.html",
        }
        self.fragments = {
            "bpy.data.meshes.new": "new(name)",
            "mesh.from_pydata": "from_pydata(vertices, edges, faces, shade_flat=True)",
            "bpy.data.objects.new": "new(name, object_data)",
            "collection.objects.link": "link(object)",
            "collection.children.link": "link(child)",
        }

    def search(self, symbol, top_k=8, version=None):
        if version != "Blender 5.3":
            return []
        if symbol not in self.paths:
            return []
        return [{
            "id": 123 + list(API_ENTRIES).index(symbol),
            "source_path": "D:/docs/" + self.paths[symbol],
            "content": self.fragments[symbol],
            "line_start": 10,
            "line_end": 20,
        }]


class ApiReferenceCatalogTests(unittest.TestCase):
    def test_mesh_creation_flow_returns_correct_order(self):
        answer = answer_verified_api_query(
            "Jelaskan cara membuat object mesh baru menggunakan Blender Python API"
        )
        self.assertIsNotNone(answer)
        positions = [answer.index(symbol) for symbol in FLOW_ORDER]
        self.assertEqual(positions, sorted(positions))

    def test_flow_uses_correct_collection_link_expression(self):
        answer = answer_verified_api_query("Jelaskan cara membuat object mesh baru")
        self.assertIn("target_collection.objects.link(obj)", answer)
        code_block = answer.split("```python", 1)[1].split("```", 1)[0]
        self.assertNotIn("scene.collection.objects.add", code_block)
        self.assertNotIn("obj.link(collection)", code_block)
        self.assertNotIn("collection_uid", code_block)

    def test_flow_does_not_link_collection_before_object_creation(self):
        answer = answer_verified_api_query("Jelaskan cara membuat object mesh baru")
        self.assertLess(answer.index("bpy.data.objects.new"), answer.index("target_collection.objects.link(obj)"))

    def test_explicit_function_routes_to_exact_signature(self):
        answer = answer_verified_api_query("Jelaskan bpy.data.objects.new")
        self.assertIn("bpy.data.objects.new(name, object_data)", answer)
        self.assertNotIn("collection_uid", answer)

    def test_from_pydata_parameter_signature_is_exact(self):
        answer = answer_verified_api_query("Apa fungsi mesh.from_pydata?")
        self.assertIn("mesh.from_pydata(vertices, edges, faces, shade_flat=True)", answer)
        self.assertIn("indeks vertex", answer)

    def test_local_citations_require_exact_page_and_signature(self):
        answer = answer_verified_api_query("Jelaskan cara membuat object mesh baru", FakeKnowledge())
        self.assertIn("KB row id=123", answer)
        self.assertIn("KB row id=124", answer)
        self.assertIn("KB row id=125", answer)
        self.assertIn("KB row id=126", answer)

    def test_collection_children_and_object_links_are_compared_by_target_type(self):
        answer = answer_verified_api_query(
            "Bandingkan Collection.children.link dan CollectionObjects.link kapan digunakan.",
            FakeKnowledge(),
        )
        self.assertIn("Collection sebagai anak", answer)
        self.assertIn("Object", answer)
        self.assertIn("parent_collection.children.link(child_collection)", answer)
        self.assertIn("target_collection.objects.link(obj)", answer)
        self.assertIn("bpy.types.CollectionChildren.html", answer)
        self.assertIn("bpy.types.CollectionObjects.html", answer)

    def test_collection_objects_alias_does_not_match_collection_children_api(self):
        answer = answer_verified_api_query("CollectionChildren.link")
        self.assertIn("collection.children.link(child)", answer)
        self.assertNotIn("collection.objects.link(object)", answer)

    def test_wrong_local_page_is_not_cited(self):
        class WrongKnowledge:
            def search(self, symbol, top_k=8):
                return [{"id": 5, "source_path": "D:/docs/bpy.ops.object.html", "content": "link(object)", "line_start": 1, "line_end": 1}]
        answer = answer_verified_api_query("collection.objects.link", WrongKnowledge())
        self.assertNotIn("KB row id=5", answer)
        self.assertIn("https://docs.blender.org/api/5.3/bpy.types.CollectionObjects.html", answer)

    def test_unknown_query_is_not_intercepted(self):
        self.assertIsNone(answer_verified_api_query("Bagaimana membuat desa dengan bukit dan sungai?"))


if __name__ == "__main__":
    unittest.main()
