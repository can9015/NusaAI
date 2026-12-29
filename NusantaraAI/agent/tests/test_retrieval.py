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

    def test_weak_single_word_match_is_filtered_for_multi_concept_query(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            docs = root / "docs"
            docs.mkdir()
            (docs / "asset_library.md").write_text(
                "# Asset Library\n\nThis page describes a collection asset browser only.",
                encoding="utf-8",
            )
            (docs / "terrain_layout.md").write_text(
                "# Terrain Layout\n\nVillage terrain layout and road collection relationships.",
                encoding="utf-8",
            )
            kb = KnowledgeBase(root / "kb.sqlite3")
            kb.index_path(docs, version="Blender 5.3 Manual")
            hits = HybridRetriever(kb).search("terrain village layout collection", top_k=5)
            paths = [str(hit["source_path"]).replace("\\", "/") for hit in hits]
            self.assertTrue(any(path.endswith("/terrain_layout.md") for path in paths))
            self.assertFalse(any(path.endswith("/asset_library.md") for path in paths))

    def test_broad_conceptual_query_does_not_retrieve_unrelated_api_pages(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            docs = root / "docs"
            docs.mkdir()
            (docs / "asset_library.md").write_text(
                "# AssetLibrary\n\nAsset library reference and asset browser operations.",
                encoding="utf-8",
            )
            (docs / "file_handler.md").write_text(
                "# FileHandler\n\nFile handler API for importing resources.",
                encoding="utf-8",
            )
            kb = KnowledgeBase(root / "kb.sqlite3")
            kb.index_path(docs, version="Blender 5.3 API")
            hits = HybridRetriever(kb).search(
                "analisis pendekatan pembangunan desa 3D modular assets", top_k=5
            )
            self.assertEqual(hits, [])

    def test_query_without_specific_concepts_returns_no_generic_pages(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            docs = root / "docs"
            docs.mkdir()
            (docs / "objects.md").write_text(
                "# Objects API\n\nBlender Python API object reference.",
                encoding="utf-8",
            )
            kb = KnowledgeBase(root / "kb.sqlite3")
            kb.index_path(docs, version="Blender 5.3 API")
            hits = HybridRetriever(kb).search("Blender Python API", top_k=5)
            self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
