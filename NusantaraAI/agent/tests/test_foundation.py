from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from project_memory import ProjectMemory
from scene_facts import (
    SceneFactsError,
    build_scene_context_text,
    fingerprint_scene_facts,
    load_scene_facts,
    summarize_scene_facts,
    validate_scene_facts,
)


def sample_facts() -> dict:
    return {
        "schema_version": 1,
        "captured_at_utc": "2026-12-28T08:29:59+00:00",
        "blender_version": "5.3.1",
        "file": {"filepath": "", "is_saved": False, "is_dirty": True, "file_name": ""},
        "context": {"scene": "Scene", "workspace": "Layout", "view_layer": "ViewLayer", "active_object": "AI_Test_Foundation", "selected_objects": ["AI_Test_Foundation"]},
        "scene": {"name": "Scene", "frame_current": 1, "frame_start": 1, "frame_end": 250, "unit_system": "METRIC", "length_unit": "METERS", "scale_length": 1.0, "gravity": [0, 0, -9.81], "camera": None, "render": {}, "world": {}},
        "objects": [
            {"name": "AI_Test_Foundation", "type": "MESH", "data_name": "AI_Test_Foundation_Mesh", "location": [0, 0, 0.15], "rotation_euler_radians": [0, 0, 0], "rotation_euler_degrees": [0, 0, 0], "scale": [1, 1, 1], "dimensions": [12, 8, 0.3], "parent": None, "collections": ["AI_QWEN_TEST"], "visible_viewport": True, "visible_render": True, "selected": True, "materials": ["AI_Test_Concrete"], "mesh": {"vertices": 8, "edges": 12, "polygons": 6, "loops": 24}},
            {"name": "Camera", "type": "CAMERA", "data_name": "Camera", "location": [7.35, -6.92, 4.95], "rotation_euler_radians": [1.1, 0, 0.81], "rotation_euler_degrees": [63.0, 0, 46.4], "scale": [1, 1, 1], "dimensions": [0, 0, 0], "parent": None, "collections": ["Collection"], "visible_viewport": True, "visible_render": True, "selected": False, "materials": [], "mesh": None},
            {"name": "Light", "type": "LIGHT", "data_name": "Light", "location": [4.07, 1.00, 5.90], "rotation_euler_radians": [0.65, 0.05, 1.86], "rotation_euler_degrees": [37.2, 2.9, 106.5], "scale": [1, 1, 1], "dimensions": [0, 0, 0], "parent": None, "collections": ["Collection"], "visible_viewport": True, "visible_render": True, "selected": False, "materials": [], "mesh": None},
        ],
        "collections": {"name": "Scene Collection", "objects_direct": [], "children": []},
        "materials": [{"name": "AI_Test_Concrete", "users": 1, "use_nodes": True, "diffuse_color": [0.5, 0.5, 0.5, 1], "metallic_legacy": 0.0, "roughness_legacy": 0.8, "nodes": []}],
        "datablock_counts": {"objects": 3, "meshes": 2, "curves": 0, "cameras": 1, "lights": 1, "materials": 3, "collections": 2, "images": 2, "worlds": 1, "actions": 0, "scenes": 1},
    }


class SceneFactsTests(unittest.TestCase):
    def test_validate_and_summarize(self):
        facts = sample_facts()
        self.assertEqual(validate_scene_facts(facts), [])
        summary = summarize_scene_facts(facts)
        self.assertEqual(summary["object_count"], 3)
        self.assertEqual(summary["object_type_counts"], {"CAMERA": 1, "LIGHT": 1, "MESH": 1})
        self.assertIn("AI_Test_Foundation", build_scene_context_text(facts))

    def test_fingerprint_ignores_capture_timestamp(self):
        first = sample_facts()
        second = sample_facts()
        second["captured_at_utc"] = "2026-12-28T09:00:00+00:00"
        self.assertEqual(fingerprint_scene_facts(first), fingerprint_scene_facts(second))

    def test_load_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "scene.json"
            import json
            path.write_text(json.dumps(sample_facts()), encoding="utf-8")
            loaded = load_scene_facts(path)
            self.assertEqual(loaded["blender_version"], "5.3.1")

    def test_invalid_schema_is_rejected(self):
        facts = sample_facts()
        facts.pop("objects")
        self.assertTrue(validate_scene_facts(facts))
        with self.assertRaises(SceneFactsError):
            summarize_scene_facts(facts)


class ProjectMemoryTests(unittest.TestCase):
    def test_snapshot_decision_task_and_context(self):
        with tempfile.TemporaryDirectory() as temp:
            memory = ProjectMemory(Path(temp) / "memory.sqlite3")
            memory.ensure_project("test-project", "Test Project")
            first = memory.save_scene_snapshot("test-project", sample_facts())
            repeated = memory.save_scene_snapshot("test-project", sample_facts())
            self.assertTrue(first["created"])
            self.assertFalse(repeated["created"])

            decision_id = memory.add_decision(
                "test-project",
                category="terrain",
                title="Pertahankan fondasi",
                content="Jangan menghapus atau menggeser fondasi yang sudah disetujui.",
                status="approved",
            )
            task_id = memory.add_task(
                "test-project", title="Tambahkan jalan", description="Buat jalan tanpa menimpa fondasi."
            )
            self.assertTrue(decision_id.startswith("dec_"))
            self.assertTrue(task_id.startswith("task_"))
            packet = memory.build_context_packet("test-project")
            self.assertIn("Pertahankan fondasi", packet)
            self.assertIn("Tambahkan jalan", packet)
            self.assertIn("SNAPSHOT SCENE TERAKHIR", packet)
            self.assertEqual(memory.status("test-project")["counts"]["scene_snapshots"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
