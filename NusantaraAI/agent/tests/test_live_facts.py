import json
import unittest
from types import SimpleNamespace

from live_facts import (
    answer_deterministic_query,
    extract_live_facts,
    format_live_object_detail,
    parse_mcp_result,
)


class FakeMemory:
    def list_decisions(self, project_id, statuses=None, limit=30):
        return [{"status": "approved", "category": "preservation", "title": "Pertahankan fondasi", "content": "Jangan ubah fondasi."}]

    def list_tasks(self, project_id, statuses=None, limit=30):
        return [{"task_id": "task_saved_123", "status": "planned", "title": "Tambahkan jalur akses", "description": "Tambahkan tanpa menimpa fondasi."}]

    def get_latest_snapshot(self, project_id):
        return {"captured_at_utc": "2026-12-28T08:29:59.642381+00:00"}


class LiveFactsTests(unittest.TestCase):
    def setUp(self):
        self.payloads = {
            "get_objects_summary": {
                "status": "ok",
                "scene_name": "Scene",
                "active_workspace": "Layout",
                "active_object": "AI_Test_Foundation",
                "object_mode": "OBJECT",
                "collections": [{
                    "name": "Scene Collection",
                    "objects": [],
                    "children": [
                        {"name": "AI_QWEN_TEST", "objects": [
                            {"name": "AI_Test_Foundation", "type": "MESH", "selected": True, "data_name": "AI_Test_Foundation_Mesh"}
                        ], "children": []},
                        {"name": "Collection", "objects": [
                            {"name": "Camera", "type": "CAMERA", "selected": False},
                            {"name": "Light", "type": "LIGHT", "selected": False},
                        ], "children": []},
                    ],
                }],
            },
            "get_blendfile_summary_datablocks": {
                "datablock_counts": {"all_ids": 44, "objects": 3, "meshes": 2, "materials": 3, "collections": 2, "cameras": 1, "lights": 1}
            },
            "get_blendfile_summary_path_info": {
                "filepath": "", "is_saved": False, "is_dirty": True,
                "age_seconds": None, "file_size_bytes": None, "backups": None,
            },
        }

    def test_parse_mcp_envelope(self):
        payload = {"status": "ok", "result": {"status": "ok", "result": {"x": 1}}}
        fake = SimpleNamespace(isError=False, content=[SimpleNamespace(text=json.dumps(payload))])
        self.assertEqual(parse_mcp_result(fake), {"x": 1})

    def test_extract_counts_objects_and_selection(self):
        facts = extract_live_facts(self.payloads)
        self.assertEqual(facts["object_count"], 3)
        self.assertEqual(facts["object_type_counts"], {"CAMERA": 1, "LIGHT": 1, "MESH": 1})
        self.assertEqual(facts["selected_object_names"], ["AI_Test_Foundation"])
        self.assertEqual(facts["selected_object_count"], 1)
        self.assertEqual(
            facts["objects"][0]["collections"],
            ["Scene Collection / AI_QWEN_TEST"],
        )
        self.assertEqual(
            facts["collections_in_hierarchy"],
            ["Scene Collection", "AI_QWEN_TEST", "Collection"],
        )
        self.assertEqual(facts["datablock_counts"]["meshes"], 2)
        self.assertNotEqual(facts["datablock_counts"]["meshes"], facts["object_type_counts"]["MESH"])

    def test_exact_fact_answers(self):
        facts = extract_live_facts(self.payloads)
        memory = FakeMemory()
        objects = answer_deterministic_query("Sebutkan nama semua object dan jenisnya", facts, memory, "test")
        self.assertIn("AI_Test_Foundation — MESH", objects)
        self.assertIn("Camera — CAMERA", objects)
        self.assertIn("Light — LIGHT", objects)
        datablocks = answer_deterministic_query("Jumlah datablock", facts, memory, "test")
        self.assertIn("all_ids: 44", datablocks)
        self.assertIn("meshes: 2", datablocks)
        self.assertIn("bukan jumlah object bertipe MESH", datablocks)
        file_answer = answer_deterministic_query("Informasi file Blender yang sedang terbuka", facts, memory, "test")
        self.assertIn("Is saved: False", file_answer)
        self.assertIn("Is dirty: True", file_answer)

    def test_collection_hierarchy_and_membership_are_deterministic(self):
        facts = extract_live_facts(self.payloads)
        memory = FakeMemory()

        hierarchy = answer_deterministic_query(
            "Tampilkan struktur Collection yang ada di scene Blender saat ini.",
            facts, memory, "test",
        )
        self.assertIn("Scene Collection", hierarchy)
        self.assertIn("AI_QWEN_TEST", hierarchy)
        self.assertIn("AI_Test_Foundation | MESH", hierarchy)

        members = answer_deterministic_query(
            "Object apa saja di Collection AI_QWEN_TEST?",
            facts, memory, "test",
        )
        self.assertIn("AI_Test_Foundation | MESH", members)
        self.assertNotIn("Camera", members)

        object_membership = answer_deterministic_query(
            "Collection tempat AI_Test_Foundation berada?",
            facts, memory, "test",
        )
        self.assertIn("Scene Collection / AI_QWEN_TEST", object_membership)

    def test_collection_placeholder_is_not_treated_as_a_real_collection(self):
        facts = extract_live_facts(self.payloads)
        answer = answer_deterministic_query(
            "Object apa saja di Collection NAMA_COLLECTION?",
            facts, FakeMemory(), "test",
        )
        self.assertIn("masih merupakan placeholder", answer)
        self.assertNotIn("Camera | CAMERA", answer)

    def test_collection_hierarchy_is_not_inferred_from_datablock_count(self):
        payloads = {
            "get_objects_summary": {
                "objects": [{"name": "Cube", "type": "MESH"}],
            },
            "get_blendfile_summary_datablocks": {
                "datablock_counts": {"collections": 1},
            },
            "get_blendfile_summary_path_info": {},
        }
        facts = extract_live_facts(payloads)
        answer = answer_deterministic_query(
            "Tampilkan hierarki Collection yang ada di scene Blender saat ini.",
            facts, FakeMemory(), "test",
        )
        answer_lower = answer.lower()
        self.assertIn("hierarki dan keanggotaan collection tidak tersedia", answer_lower)
        self.assertIn("1 datablock collection", answer_lower)
        self.assertIn("bukan bukti bahwa collection kosong", answer_lower)

    def test_object_detail_formatter_only_displays_reported_properties(self):
        detail = {
            "name": "Cube",
            "type": "MESH",
            "location": [1.0, 2.0, 3.0],
            "rotation": [0.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
            "dimensions": [2.0, 2.0, 2.0],
            "materials": ["Concrete"],
            "modifiers": [{"name": "Bevel", "type": "BEVEL"}],
        }
        answer = format_live_object_detail(detail, "Cube", "Tampilkan dimensi dan material Cube")
        self.assertIn("Dimensions (nilai dari MCP): [2.0, 2.0, 2.0]", answer)
        self.assertIn("Material: [\"Concrete\"]", answer)
        self.assertNotIn("Statistik mesh:", answer)

        scale_answer = format_live_object_detail(detail, "Cube", "Tampilkan skala Cube")
        self.assertIn("Scale: [1.0, 1.0, 1.0]", scale_answer)

        missing = format_live_object_detail({"name": "Cube", "type": "MESH"}, "Cube", "Tampilkan material Cube")
        self.assertIn("Material", missing)
        self.assertIn("tidak dilaporkan MCP", missing)

        missing_scale = format_live_object_detail({"name": "Cube", "type": "MESH"}, "Cube", "Tampilkan skala Cube")
        self.assertIn("Scale", missing_scale)
        self.assertIn("tidak dilaporkan MCP", missing_scale)

    def test_memory_answers_are_sqlite_based(self):
        facts = extract_live_facts(self.payloads)
        memory = FakeMemory()
        decision = answer_deterministic_query("Keputusan desain yang tersimpan dalam memori", facts, memory, "test")
        self.assertIn("Pertahankan fondasi", decision)
        task = answer_deterministic_query("Task yang masih aktif", facts, memory, "test")
        self.assertIn("jalur akses", task)

        exact_task = answer_deterministic_query(
            'Apa status task "Tambahkan jalur akses" yang tersimpan?',
            {"objects": []}, memory, "test"
        )
        self.assertIn("Status: PLANNED", exact_task)
        self.assertIn("task_saved_123", exact_task)
        self.assertIn("bukan bukti", exact_task)

    def test_scene_inventory_query_is_not_answered_without_live_facts(self):
        answer = answer_deterministic_query(
            "Sebutkan object yang ada di scene Blender saat ini.",
            {"objects": []}, FakeMemory(), "test"
        )
        self.assertIsNone(answer)


    def test_selection_is_unknown_when_live_fields_are_missing(self):
        payloads = {
            "get_objects_summary": {
                "scene_name": "Scene",
                "collections": [{"name": "Collection", "objects": [
                    {"name": "Cube", "type": "MESH"}
                ], "children": []}],
            },
        }
        facts = extract_live_facts(payloads)
        self.assertFalse(facts["selection_complete"])
        self.assertIsNone(facts["selected_object_count"])
        answer = answer_deterministic_query("Object terpilih yang mana?", facts, FakeMemory(), "test")
        self.assertIn("belum dapat diverifikasi", answer)

    def test_audit_answer_is_deterministic(self):
        facts = extract_live_facts(self.payloads)
        answer = answer_deterministic_query("Audit scene Blender yang aktif", facts, FakeMemory(), "test")
        self.assertIn("AI_Test_Foundation — MESH", answer)
        self.assertIn("all_ids: 44", answer)
        self.assertIn("Is saved: False", answer)

    def test_live_mcp_vs_historical_snapshot_query_is_deterministic(self):
        facts = extract_live_facts(self.payloads)
        answer = answer_deterministic_query(
            "Gunakan hasil pembacaan Blender MCP, bukan snapshot historis.",
            facts, FakeMemory(), "test"
        )
        self.assertIn("FAKTA LIVE BLENDER", answer)
        self.assertIn("SNAPSHOT JSON / SNAPSHOT SQLITE", answer)
        self.assertIn("Object yang terdeteksi sekarang: 3", answer)

    def test_detail_source_question_is_handled_before_object_detail_matching(self):
        facts = extract_live_facts(self.payloads)
        answer = answer_deterministic_query(
            "Apakah detail Cube di atas berasal dari Blender MCP saat ini atau snapshot historis?",
            facts, FakeMemory(), "test"
        )
        self.assertIn("FAKTA LIVE BLENDER", answer)
        self.assertIn("SNAPSHOT JSON / SNAPSHOT SQLITE", answer)
        self.assertNotIn("DETAIL OBJECT LIVE", answer)

    def test_unmatched_query_routes_to_qwen(self):
        facts = extract_live_facts(self.payloads)
        self.assertIsNone(answer_deterministic_query("Buatkan rancangan jalan melengkung", facts, FakeMemory(), "test"))


if __name__ == "__main__":
    unittest.main()
