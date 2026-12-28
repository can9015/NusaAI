import tempfile
import unittest
from pathlib import Path

from knowledge_brain import KnowledgeBase
from nusantara_ai.retrieval import HybridRetriever


class FakeEmbedder:
    model = "fake-embed"
    def embed(self, texts):
        return [[1.0, 0.0] if "road" in text.casefold() else [0.0, 1.0] for text in texts]


class RetrievalTests(unittest.TestCase):
    def test_exact_api_search_without_embedding_model(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            docs = root / "docs"
            docs.mkdir()
            (docs / "bpy.types.BlendDataMeshes.html").write_text("<h1>BlendDataMeshes</h1><p>new(name)</p>", encoding="utf-8")
            kb = KnowledgeBase(root / "kb.sqlite3")
            kb.index_path(docs, version="Blender 5.3")
            retriever = HybridRetriever(kb)
            hits = retriever.search("bpy.data.meshes.new")
            self.assertTrue(hits)
            self.assertIn("BlendDataMeshes", hits[0]["source_title"])
            self.assertFalse(retriever.stats()["semantic_enabled"])

    def test_build_context_contains_source_path_and_version(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            docs = root / "docs"
            docs.mkdir()
            (docs / "road.md").write_text("# Road\n\nBlender curve road strip mesh.", encoding="utf-8")
            kb = KnowledgeBase(root / "kb.sqlite3")
            kb.index_path(docs, version="Blender 5.3 Manual")
            context, hits = HybridRetriever(kb).build_context("road strip curve")
            self.assertTrue(hits)
            self.assertIn("Blender 5.3 Manual", context)
            self.assertIn("road.md", context)


if __name__ == "__main__":
    unittest.main(verbosity=2)
