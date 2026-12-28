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

    def test_empty_query_returns_no_hits(self):
        self.assertEqual(self.kb.search("apa dan bagaimana"), [])

    def test_split_document_has_source_line_ranges(self):
        text = "# Heading\n\n" + ("A useful Blender API paragraph. " * 80)
        chunks = split_document(text, max_chars=500, overlap_chars=80)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(item["line_start"] >= 1 for item in chunks))


if __name__ == "__main__":
    unittest.main()
