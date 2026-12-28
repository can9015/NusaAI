from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from knowledge_brain import KnowledgeBase, extract_text, split_document


class KnowledgeBrainTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        self.kb = KnowledgeBase(self.root / "runtime" / "knowledge.sqlite3")

    def tearDown(self):
        self.kb.close()
        self.temp.cleanup()

    def test_index_and_search_python_api(self):
        (self.docs / "objects.md").write_text(
            "# Creating Objects\n\nUse bpy.data.objects.new to create an object datablock.\n\nLink the object to a collection.\n",
            encoding="utf-8",
        )
        report = self.kb.index_path(self.docs, version="Blender 5.3")
        self.assertEqual(report["sources_added"], 1)
        self.assertGreaterEqual(report["chunks_added"], 1)
        hits = self.kb.search("cara membuat objek bpy data objects new", top_k=3)
        self.assertTrue(hits)
        self.assertIn("bpy.data.objects.new", hits[0]["content"])

    def test_same_source_is_idempotent(self):
        (self.docs / "guide.txt").write_text("Geometry Nodes can distribute points on faces.", encoding="utf-8")
        first = self.kb.index_path(self.docs)
        second = self.kb.index_path(self.docs)
        self.assertEqual(first["sources_added"], 1)
        self.assertEqual(second["sources_unchanged"], 1)
        self.assertEqual(self.kb.stats()["sources"], 1)

    def test_changed_source_replaces_old_chunks(self):
        p = self.docs / "guide.md"
        p.write_text("# Old\n\nBoolean modifier difference.", encoding="utf-8")
        self.kb.index_path(self.docs)
        p.write_text("# New\n\nCurve bevel depth and spline resolution.", encoding="utf-8")
        report = self.kb.index_path(self.docs)
        self.assertEqual(report["sources_updated"], 1)
        self.assertTrue(self.kb.search("curve bevel spline"))
        self.assertFalse(self.kb.search("boolean difference"))

    def test_html_extraction_skips_navigation(self):
        p = self.docs / "api.html"
        p.write_text("<html><head><title>Blender API</title></head><body><nav>Menu junk</nav><h1>Mesh API</h1><p>bpy.types.Mesh stores mesh geometry.</p><script>bad()</script></body></html>", encoding="utf-8")
        title, content = extract_text(p)
        self.assertEqual(title, "Blender API")
        self.assertIn("bpy.types.Mesh", content)
        self.assertNotIn("Menu junk", content)
        self.assertNotIn("bad()", content)

    def test_context_carries_source_metadata(self):
        (self.docs / "bmesh.py").write_text("import bmesh\n\nBMesh supports mesh editing operations.", encoding="utf-8")
        self.kb.index_path(self.docs, version="Blender 5.3")
        context, hits = self.kb.build_context("bmesh mesh editing", top_k=3)
        self.assertTrue(hits)
        self.assertIn("[KB1]", context)
        self.assertIn("bmesh.py", context)
        self.assertIn("data tidak tepercaya", context)


    def test_html_extraction_preserves_spaces_between_highlighted_tokens(self):
        p = self.docs / "highlighted.html"
        p.write_text(
            "<html><head><title>Code</title></head><body><pre><span>import</span> <span>bpy</span>\n"
            "<span>obj = bpy.data.objects.new(\"Cube\", mesh)</span></pre></body></html>",
            encoding="utf-8",
        )
        _, content = extract_text(p)
        self.assertIn("import bpy", content)
        self.assertIn("bpy.data.objects.new", content)

    def test_explicit_api_symbol_prioritizes_official_class_page(self):
        (self.docs / "bpy.types.BlendDataObjects.html").write_text(
            "<html><head><title>BlendDataObjects</title></head><body>"
            "<h1>BlendDataObjects</h1><p>new(name, object_data)</p>"
            "<p>Add a new object to the main database.</p></body></html>",
            encoding="utf-8",
        )
        (self.docs / "bmesh.ops.html").write_text(
            "<html><head><title>BMesh Operators</title></head><body>"
            "<h1>Example</h1><p>bpy.data.objects.new(\"Example\", mesh)</p></body></html>",
            encoding="utf-8",
        )
        self.kb.index_path(self.docs, version="Blender 5.3")
        hits = self.kb.search("bpy.data.objects.new", top_k=3)
        self.assertTrue(hits)
        self.assertIn("BlendDataObjects.html", hits[0]["source_path"])
        self.assertEqual(hits[0]["match_kind"], "official_api_class_page")

    def test_mesh_creation_intent_returns_canonical_api_pages(self):
        pages = {
            "bpy.types.BlendDataMeshes.html": ("BlendDataMeshes", "new(name)", "Add a new mesh data-block."),
            "bpy.types.Mesh.html": ("Mesh", "from_pydata(vertices, edges, faces, shade_flat=True)", "Build mesh geometry from vertices, edges and faces."),
            "bpy.types.BlendDataObjects.html": ("BlendDataObjects", "new(name, object_data)", "Add a new object data-block."),
            "bpy.types.CollectionObjects.html": ("CollectionObjects", "link(object)", "Add object to a collection."),
        }
        for filename, (title, signature, description) in pages.items():
            (self.docs / filename).write_text(
                f"<html><head><title>{title}</title></head><body><h1>{title}</h1><p>{signature}</p><p>{description}</p></body></html>",
                encoding="utf-8",
            )
        self.kb.index_path(self.docs, version="Blender 5.3")
        hits = self.kb.search("Jelaskan cara membuat object mesh baru menggunakan Blender Python API", top_k=4)
        paths = "\n".join(hit["source_path"] for hit in hits)
        self.assertIn("BlendDataMeshes.html", paths)
        self.assertIn("Mesh.html", paths)
        self.assertIn("BlendDataObjects.html", paths)
        self.assertIn("CollectionObjects.html", paths)

    def test_search_returns_at_most_one_chunk_per_source(self):
        (self.docs / "long.md").write_text(
            "# Long API\n\n" + ("bpy data objects collection link mesh geometry. " * 180),
            encoding="utf-8",
        )
        (self.docs / "other.md").write_text(
            "# Other API\n\n" + ("bpy data objects collection link mesh geometry. " * 30),
            encoding="utf-8",
        )
        self.kb.index_path(self.docs)
        hits = self.kb.search("bpy data objects collection link mesh geometry", top_k=8)
        paths = [hit["source_path"] for hit in hits]
        self.assertEqual(len(paths), len(set(paths)))

    def test_search_can_filter_documentation_version(self):
        (self.docs / "api_53.md").write_text("# API 5.3\n\nBlender object link method.", encoding="utf-8")
        (self.docs / "api_54.md").write_text("# API 5.4\n\nBlender object link method changed.", encoding="utf-8")
        # Index separately so both source versions can coexist in one local database.
        self.kb.index_path(self.docs / "api_53.md", version="Blender 5.3 API")
        self.kb.index_path(self.docs / "api_54.md", version="Blender 5.4 API")
        hits = self.kb.search("object link method", version="Blender 5.3")
        self.assertTrue(hits)
        self.assertTrue(all(str(hit.get("version", "")).startswith("Blender 5.3") for hit in hits))

    def test_api_reference_coverage_reports_indexed_pages(self):
        for filename, text in {
            "bpy.types.BlendDataMeshes.html": "new(name)",
            "bpy.types.BlendDataObjects.html": "new(name, object_data)",
            "bpy.types.CollectionObjects.html": "link(object)",
            "bpy.types.Mesh.html": "from_pydata(vertices, edges, faces)",
        }.items():
            (self.docs / filename).write_text(text, encoding="utf-8")
        self.kb.index_path(self.docs)
        result = self.kb.api_reference_coverage()
        self.assertEqual(result["indexed"], 4)
        self.assertEqual(result["required"], 4)

    def test_manifest_metadata_is_attached_to_indexed_sources(self):
        import json
        (self.docs / "_nusaai_sync_manifest.json").write_text(json.dumps({
            "page_url": "https://docs.blender.org/api/5.3/",
            "archive_url": "https://docs.blender.org/api/5.3/blender_python_reference_5_3.zip",
            "license_name": "Preserve upstream notice",
            "attribution": "Blender Foundation",
            "sha256": "abc123",
            "synced_at": "2026-12-28T00:00:00+00:00",
        }), encoding="utf-8")
        (self.docs / "api.md").write_text("# Mesh API\n\nBlender mesh data-block reference.", encoding="utf-8")
        report = self.kb.index_path(self.docs, version="Blender 5.3 API")
        self.assertEqual(report["sources_added"], 1)
        hits = self.kb.search("Blender mesh data-block")
        self.assertTrue(hits)
        self.assertEqual(hits[0]["source_url"], "https://docs.blender.org/api/5.3/")
        self.assertEqual(hits[0]["license_name"], "Preserve upstream notice")

    def test_prune_missing_sources_only_inside_requested_root(self):
        other = self.root / "other"
        other.mkdir()
        (other / "keep.md").write_text("Blender collection docs.", encoding="utf-8")
        doomed = self.docs / "remove.md"
        doomed.write_text("A unique obsolete chunk.", encoding="utf-8")
        self.kb.index_path(other)
        self.kb.index_path(self.docs)
        doomed.unlink()
        result = self.kb.prune_missing_sources(self.docs)
        self.assertEqual(result["removed_sources"], 1)
        self.assertFalse(self.kb.search("unique obsolete chunk"))
        self.assertTrue(self.kb.search("Blender collection docs"))

    def test_empty_query_returns_no_hits(self):
        self.assertEqual(self.kb.search("apa dan bagaimana"), [])

    def test_split_document_has_source_line_ranges(self):
        text = "# Heading\n\n" + ("A useful Blender API paragraph. " * 80)
        chunks = split_document(text, max_chars=500, overlap_chars=80)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(item["line_start"] >= 1 for item in chunks))


if __name__ == "__main__":
    unittest.main()
