import unittest

from nusantara_ai.engine import AgentEngine, SYSTEM_PROMPT
from nusantara_ai.intent_router import Intent, classify_intent


class EngineRoutingTests(unittest.TestCase):
    def setUp(self):
        self.engine = AgentEngine.__new__(AgentEngine)

    def test_mixed_village_request_is_not_downgraded_to_road_only(self):
        prompt = "Buat lingkungan desa lengkap dengan rumah, pohon, dan jalan."
        decision = classify_intent(prompt)
        self.assertEqual(decision.intent, Intent.PLANNING)
        self.assertTrue(decision.structured_model_request)
        self.assertTrue(self.engine._looks_like_modeling_request(prompt))
        self.assertEqual(self.engine._unsupported_modeling_assets(prompt), [
            "rumah", "desa/lingkungan kompleks", "vegetasi"
        ])

    def test_supported_road_request_has_no_unsupported_asset(self):
        prompt = "Buat jalan akses lebar 4 meter."
        self.assertEqual(self.engine._unsupported_modeling_assets(prompt), [])
        self.assertTrue(self.engine._is_modeling_request(prompt))

    def test_house_only_request_is_outside_execution_scope(self):
        prompt = "Buatkan sebuah rumah tradisional."
        self.assertTrue(self.engine._looks_like_modeling_request(prompt))

    def test_conceptual_village_discussion_is_not_misrouted(self):
        prompt = (
            "Saya ingin membangun lingkungan desa 3D untuk game Nusantara. "
            "Jelaskan pendekatan arsitektur pembangunan tersebut."
        )
        decision = classify_intent(prompt)
        self.assertEqual(decision.intent, Intent.DISCUSSION)
        self.assertFalse(decision.structured_model_request)
        self.assertFalse(self.engine._looks_like_modeling_request(prompt))
        self.assertFalse(self.engine._is_modeling_request(prompt))

    def test_research_intent_and_api_subject_survive_short_followups(self):
        engine = AgentEngine.__new__(AgentEngine)
        engine.history = []
        engine.last_intent = None

        first_prompt = "Cari referensi online resmi Blender Python API."
        first = engine._resolve_intent(first_prompt)
        self.assertEqual(first.intent, Intent.RESEARCH)
        engine._remember_turn(first_prompt, "Agent belum melakukan pencarian web langsung.")

        second_prompt = "tentang Collection.children.link dan CollectionObjects.link."
        second = engine._resolve_intent(second_prompt)
        self.assertEqual(second.intent, Intent.RESEARCH)
        engine._remember_turn(second_prompt, "Ringkasan katalog API lokal.")

        third_prompt = "Bandingkan fungsi keduanya dan jelaskan kapan digunakan."
        third = engine._resolve_intent(third_prompt)
        self.assertEqual(third.intent, Intent.RESEARCH)
        combined = engine._contextual_query(third_prompt, third)
        self.assertIn("Collection.children.link", combined)
        self.assertIn("CollectionObjects.link", combined)

        new_topic = engine._resolve_intent(
            "Jelaskan pendekatan arsitektur desa 3D secara konseptual."
        )
        self.assertEqual(new_topic.intent, Intent.DISCUSSION)
        self.assertEqual(engine.history, [])

    def test_explanation_about_making_a_road_is_discussion(self):
        decision = classify_intent("Jelaskan bagaimana cara membuat jalan akses di Blender.")
        self.assertEqual(decision.intent, Intent.DISCUSSION)
        self.assertFalse(decision.structured_model_request)

    def test_substring_membangun_and_pembangunan_are_not_action_tokens(self):
        for prompt in (
            "Saya ingin membangun sebuah desa.",
            "Analisis pembangunan lingkungan desa.",
            "Pendekatan pembangunan jalan pada game 3D.",
        ):
            decision = classify_intent(prompt)
            self.assertFalse(decision.structured_model_request, prompt)

    def test_research_intent_is_separate(self):
        decision = classify_intent("Cari referensi online resmi tentang Blender Geometry Nodes.")
        self.assertEqual(decision.intent, Intent.RESEARCH)

    def test_analysis_intent_is_separate(self):
        decision = classify_intent("Analisis kelebihan dan kekurangan mesh modular.")
        self.assertEqual(decision.intent, Intent.ANALYSIS)

    def test_previous_live_object_detail_provenance_is_reported_from_session_history(self):
        engine = AgentEngine.__new__(AgentEngine)
        engine.history = [
            {"role": "user", "content": "Tampilkan dimensi Cube."},
            {
                "role": "assistant",
                "content": (
                    "DETAIL OBJECT LIVE dari Blender MCP: Cube\\n"
                    "- Dimensions (nilai dari MCP): [2.0, 2.0, 2.0]"
                ),
            },
        ]

        answer = engine._previous_live_detail_provenance_answer(
            "Apakah detail Cube di atas berasal dari Blender MCP saat ini atau snapshot historis?"
        )

        self.assertIsNotNone(answer)
        self.assertIn("Blender MCP", answer)
        self.assertIn("get_object_detail_summary", answer)
        self.assertIn("tidak diambil dari snapshot historis", answer)

    def test_provenance_question_without_previous_live_detail_does_not_claim_source(self):
        engine = AgentEngine.__new__(AgentEngine)
        engine.history = [
            {"role": "user", "content": "Jelaskan konsep Collection."},
            {"role": "assistant", "content": "Collection mengelompokkan object."},
        ]

        answer = engine._previous_live_detail_provenance_answer(
            "Apakah detail Cube di atas berasal dari Blender MCP atau snapshot historis?"
        )

        self.assertIsNone(answer)

    def test_generic_planning_is_not_an_execution_plan(self):
        decision = classify_intent("Susun rencana tahapan modeling lingkungan desa.")
        self.assertEqual(decision.intent, Intent.PLANNING)
        self.assertFalse(decision.structured_model_request)

    def test_execution_language_is_never_a_modeling_plan(self):
        decision = classify_intent("Eksekusi plan plan_1234567890abcdef.")
        self.assertEqual(decision.intent, Intent.EXECUTION)
        self.assertFalse(decision.structured_model_request)

    def test_ambiguous_request_defaults_to_discussion(self):
        decision = classify_intent("Kita sedang membahas struktur mesh dan vertex.")
        self.assertEqual(decision.intent, Intent.DISCUSSION)

    def test_modeling_prompt_guards_separate_geometry_draw_calls_and_collections(self):
        self.assertIn("Jangan menyamakan jumlah polygon/triangle/vertex dengan jumlah draw call", SYSTEM_PROMPT)
        self.assertIn("Collection adalah organisasi scene/datablock, bukan mekanisme optimasi render", SYSTEM_PROMPT)

    def test_system_prompt_is_general_blender_brain_not_game_runtime_specific(self):
        self.assertIn("asisten modeling 3D lokal untuk Blender", SYSTEM_PROMPT)
        self.assertIn("Jangan mengarang nama API", SYSTEM_PROMPT)
        self.assertIn("Bedakan pemeriksaan AST", SYSTEM_PROMPT)
        self.assertNotIn("Flutter Scene", SYSTEM_PROMPT)
        self.assertNotIn("LastLand", SYSTEM_PROMPT)
        self.assertNotIn("Unity/Unreal", SYSTEM_PROMPT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
