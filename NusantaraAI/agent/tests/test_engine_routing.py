import unittest

from nusantara_ai.engine import AgentEngine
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
