from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from project_memory import ProjectMemory
from nusantara_ai.config import Settings
from nusantara_ai.engine import AgentEngine
from nusantara_ai.memory_recovery import (
    audit_memory_database,
    build_recovery_context,
    import_historical_snapshot,
    import_recovery_manifest,
    initialize_memory_database,
)


def sample_facts() -> dict:
    return {
        "schema_version": 1,
        "captured_at_utc": "2026-12-28T08:29:59.642381+00:00",
        "blender_version": "5.3.1",
        "file": {"filepath": "", "is_saved": False, "is_dirty": True, "file_name": None},
        "context": {"scene": "Scene", "workspace": "Layout", "view_layer": "ViewLayer", "active_object": "AI_Test_Foundation", "selected_objects": []},
        "scene": {
            "name": "Scene", "frame_current": 1, "frame_start": 1, "frame_end": 250,
            "unit_system": "METRIC", "length_unit": "METERS", "scale_length": 1.0,
            "gravity": [0, 0, -9.81], "camera": "Camera", "render": {}, "world": {},
        },
        "objects": [
            {
                "name": "AI_Test_Foundation", "type": "MESH",
                "data_name": "AI_Test_Foundation_Mesh", "location": [0, 0, 0.15],
                "rotation_euler_radians": [0, 0, 0], "rotation_euler_degrees": [0, 0, 0],
                "scale": [1, 1, 1], "dimensions": [12, 8, 0.3], "parent": None,
                "collections": ["AI_QWEN_TEST"], "visible_viewport": True,
                "visible_render": True, "selected": False, "materials": ["AI_Test_Concrete"],
                "mesh": {"vertices": 8, "edges": 12, "polygons": 6, "loops": 24},
            }
        ],
        "collections": {
            "name": "Scene Collection", "objects_direct": [],
            "children": [{"name": "AI_QWEN_TEST", "objects_direct": ["AI_Test_Foundation"], "children": []}],
        },
        "materials": [{"name": "AI_Test_Concrete", "users": 1, "use_nodes": True, "nodes": []}],
        "datablock_counts": {
            "objects": 1, "meshes": 1, "curves": 0, "cameras": 1, "lights": 1,
            "materials": 1, "collections": 1, "images": 2, "worlds": 1, "actions": 0, "scenes": 1,
        },
    }


class MemoryRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = self.root / "runtime" / "nusantara_memory.sqlite3"
        self.db.parent.mkdir(parents=True)
        memory = ProjectMemory(self.db)
        memory.ensure_project("p1", "Project One")

    def tearDown(self):
        self.temp.cleanup()

    def test_audit_missing_database_does_not_create_it(self):
        missing = self.root / "missing.sqlite3"
        report = audit_memory_database(missing, "p1")
        self.assertEqual(report["status"], "missing")
        self.assertFalse(missing.exists())

    def test_audit_reports_integrity_and_project(self):
        report = audit_memory_database(self.db, "p1")
        self.assertTrue(report["safe_to_open"])
        self.assertEqual(report["integrity"], "ok")
        self.assertTrue(report["project_found"])

    def test_agent_does_not_create_missing_database_on_startup(self):
        settings = Settings()
        missing = self.root / "wrong-location" / "nusantara_memory.sqlite3"
        settings.memory_db = missing
        settings.runtime_dir = self.root / "runtime-agent"
        settings.knowledge_sources_dir = self.root / "knowledge-agent"
        with self.assertRaises(RuntimeError):
            AgentEngine(settings)
        self.assertFalse(missing.exists())

    def test_explicit_init_never_overwrites_existing_database(self):
        with self.assertRaises(FileExistsError):
            initialize_memory_database(self.db, "p1", "Replacement", confirmed=True)

        new_db = self.root / "new-project" / "memory.sqlite3"
        with self.assertRaises(PermissionError):
            initialize_memory_database(new_db, "new-project", "New Project", confirmed=False)
        report = initialize_memory_database(
            new_db, "new-project", "New Project", confirmed=True,
        )
        self.assertTrue(report["safe_to_open"])
        self.assertTrue(new_db.is_file())

    def test_historical_snapshot_requires_confirmation_and_is_idempotent(self):
        snapshot = self.root / "historical.json"
        snapshot.write_text(json.dumps(sample_facts()), encoding="utf-8")

        with self.assertRaises(PermissionError):
            import_historical_snapshot(
                self.db, "p1", snapshot, source_ref="git:commit:path", confirmed=False
            )

        first = import_historical_snapshot(
            self.db, "p1", snapshot, source_ref="git:commit:path", confirmed=True
        )
        self.assertTrue(first["imported"])
        self.assertTrue(Path(first["backup"]).is_file())
        self.assertEqual(first["preview"]["classification"], "historical_snapshot_not_live_scene_state")

        second = import_historical_snapshot(
            self.db, "p1", snapshot, source_ref="git:commit:path", confirmed=True
        )
        self.assertTrue(second["already_imported"])

        report = audit_memory_database(self.db, "p1")
        self.assertEqual(report["counts"]["scene_snapshots"], 1)
        self.assertEqual(report["counts"]["project_events"], 1)
        context = build_recovery_context(self.db, "p1")
        self.assertIn("historical_scene_snapshot", context)
        self.assertIn("not_live_scene_state", context)

    def test_manifest_restores_decisions_and_tasks_with_provenance(self):
        manifest = self.root / "manifest.json"
        data = {
            "schema_version": 1,
            "project_id": "p1",
            "source_ref": "conversation-history-summary:test",
            "provenance_note": "Ringkasan percakapan; rincian yang tidak tersedia tidak ditebak.",
            "decisions": [{
                "category": "preservation",
                "title": "Preserve foundation",
                "content": "Do not modify the foundation without approval.",
                "status": "approved",
                "metadata": {"recovered": True},
            }],
            "tasks": [{
                "title": "Add access route",
                "description": "Recovered title only; technical details require planning.",
                "status": "planned",
            }],
        }
        manifest.write_text(json.dumps(data), encoding="utf-8")

        with self.assertRaises(PermissionError):
            import_recovery_manifest(self.db, "p1", manifest, confirmed=False)

        result = import_recovery_manifest(self.db, "p1", manifest, confirmed=True)
        self.assertTrue(result["imported"])
        self.assertTrue(Path(result["backup"]).is_file())

        memory = ProjectMemory(self.db)
        decisions = memory.list_decisions("p1", statuses={"approved"})
        tasks = memory.list_tasks("p1", statuses={"planned"})
        self.assertEqual(len(decisions), 1)
        self.assertEqual(len(tasks), 1)
        self.assertIn("recovery_provenance", json.loads(decisions[0]["metadata_json"]))

        second = import_recovery_manifest(self.db, "p1", manifest, confirmed=True)
        self.assertTrue(second["already_imported"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
