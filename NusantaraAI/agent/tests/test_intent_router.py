import unittest

from nusantara_ai.intent_router import (
    Intent,
    classify_intent,
    has_phrase,
    needs_knowledge_retrieval,
    needs_live_facts,
    needs_project_memory_context,
    unsupported_modeling_assets,
)


class IntentRouterTests(unittest.TestCase):
    def test_phrase_matching_uses_word_boundaries(self):
        self.assertTrue(has_phrase("Buat jalan akses", "buat"))
        self.assertFalse(has_phrase("Saya ingin membangun jalan", "bangun"))
        self.assertFalse(has_phrase("Pembangunan jalan", "bangun"))
        self.assertTrue(has_phrase("Jelaskan pembangunan jalan", "pembangunan jalan"))

    def test_discussion_is_default_for_ambiguous_prompt(self):
        self.assertEqual(classify_intent("Apa pendapatmu tentang mesh modular?").intent, Intent.DISCUSSION)

    def test_execution_has_its_own_intent(self):
        self.assertEqual(classify_intent("Jalankan plan plan_123").intent, Intent.EXECUTION)

    def test_explaining_execution_does_not_request_execution(self):
        self.assertEqual(
            classify_intent("Jelaskan bagaimana cara eksekusi plan secara aman.").intent,
            Intent.DISCUSSION,
        )

    def test_research_and_analysis_have_distinct_routes(self):
        self.assertEqual(classify_intent("Telusuri dokumentasi resmi Blender").intent, Intent.RESEARCH)
        self.assertEqual(classify_intent("Audit struktur collection scene").intent, Intent.ANALYSIS)

    def test_only_explicit_modeling_command_creates_structured_plan(self):
        decision = classify_intent("Buat box ukuran 2 x 2 x 2 meter.")
        self.assertEqual(decision.intent, Intent.PLANNING)
        self.assertTrue(decision.structured_model_request)

    def test_generic_plan_is_not_an_execution_plan(self):
        decision = classify_intent("Buat rencana pengembangan sistem material dan UV.")
        self.assertEqual(decision.intent, Intent.PLANNING)
        self.assertFalse(decision.structured_model_request)

    def test_unsupported_asset_matching_is_word_based(self):
        self.assertEqual(unsupported_modeling_assets("Buat rumah dan pohon"), ["rumah", "vegetasi"])
        self.assertEqual(unsupported_modeling_assets("Membahas perumahan secara konseptual"), ["rumah"])

    def test_discussion_about_blender_api_retrieves_knowledge(self):
        self.assertTrue(needs_knowledge_retrieval("Apa itu bpy mesh vertices?", Intent.DISCUSSION))
        self.assertFalse(needs_knowledge_retrieval("Apa pendapatmu tentang alur cerita game?", Intent.DISCUSSION))

    def test_village_architecture_terms_do_not_trigger_irrelevant_api_retrieval(self):
        prompt = "Jelaskan pembagian area, modular assets, collection, terrain, jalan, dan bangunan desa."
        self.assertFalse(needs_knowledge_retrieval(prompt, Intent.DISCUSSION))

    def test_exact_collection_api_symbols_trigger_knowledge_retrieval(self):
        self.assertTrue(
            needs_knowledge_retrieval(
                "Bandingkan Collection.children.link dan CollectionObjects.link.",
                Intent.RESEARCH,
            )
        )

    def test_broad_analysis_and_planning_do_not_pull_random_api_pages(self):
        self.assertFalse(
            needs_knowledge_retrieval(
                "Analisis pendekatan pembangunan desa 3D.",
                Intent.ANALYSIS,
            )
        )
        self.assertFalse(
            needs_knowledge_retrieval(
                "Susun rencana tahapan modeling lingkungan desa.",
                Intent.PLANNING,
            )
        )

    def test_technical_research_uses_local_knowledge_not_web_search(self):
        self.assertTrue(
            needs_knowledge_retrieval(
                "Cari referensi Blender Geometry Nodes dan modifier.",
                Intent.RESEARCH,
            )
        )

    def test_project_memory_is_not_injected_into_general_village_discussion(self):
        prompt = "Jelaskan arsitektur desa 3D: area, modular assets, terrain, jalan, dan bangunan."
        self.assertFalse(needs_project_memory_context(prompt, classify_intent(prompt)))

    def test_project_memory_is_injected_for_preserved_object_or_saved_task(self):
        self.assertTrue(needs_project_memory_context("Apa status AI_Test_Foundation?"))
        self.assertTrue(needs_project_memory_context("Bagaimana task jalur akses yang tersimpan?"))
        decision = classify_intent("Buat jalan akses.")
        self.assertTrue(needs_project_memory_context("Buat jalan akses.", decision))

    def test_planning_contract_preserves_historical_snapshot_boundary(self):
        from nusantara_ai.intent_router import intent_instruction
        instruction = intent_instruction(Intent.PLANNING)
        self.assertIn("snapshot historis", instruction)
        self.assertIn("bukan bukti", instruction)
        self.assertIn("prasyarat", instruction)

    def test_live_facts_are_only_requested_for_scene_questions_or_plans(self):
        self.assertTrue(needs_live_facts("Berapa dimensi Cube pada scene saat ini?"))
        self.assertFalse(needs_live_facts("Jelaskan konsep dimensi mesh 3D."))
        planned = classify_intent("Buat jalan akses.")
        self.assertTrue(needs_live_facts("Buat jalan akses.", planned))

    def test_natural_indonesian_scene_inventory_phrases_trigger_live_facts(self):
        self.assertTrue(needs_live_facts("Sebutkan object yang ada di scene Blender saat ini."))
        self.assertTrue(needs_live_facts("Tipe masing-masing object dan jumlah keseluruhannya."))
        self.assertTrue(needs_live_facts("Gunakan hasil pembacaan Blender MCP, bukan snapshot historis."))

    def test_live_collection_and_object_properties_trigger_mcp(self):
        self.assertTrue(needs_live_facts("Tampilkan hierarki Collection yang ada di scene."))
        self.assertTrue(needs_live_facts("Object apa saja dalam Collection AI_QWEN_TEST?"))
        self.assertTrue(needs_live_facts("Tampilkan material Cube."))
        self.assertTrue(needs_live_facts("Tampilkan modifier pada Cube."))
        self.assertFalse(needs_live_facts("Jelaskan konsep material pada object 3D."))

    def test_explicit_live_scene_inspections_use_analysis_intent(self):
        prompts = (
            "Tampilkan hierarki Collection yang ada di scene Blender saat ini.",
            "Object apa saja yang berada di Collection Collection?",
            "Tampilkan dimensi, lokasi, material, dan modifier pada Cube berdasarkan data live Blender MCP.",
            "Tampilkan lokasi Cube berdasarkan pembacaan live Blender MCP saat ini.",
            "Tampilkan rotasi Cube berdasarkan pembacaan live Blender MCP saat ini.",
            "Tampilkan skala Cube berdasarkan pembacaan live Blender MCP saat ini.",
            "Tampilkan transformasi Cube berdasarkan pembacaan live Blender MCP saat ini.",
            "Tampilkan rotasi Cube.",
            "Tampilkan skala Cube.",
            "Tampilkan transformasi Cube.",
            "Tampilkan rotation Cube.",
            "Tampilkan scale Cube.",
            "Apakah detail Cube di atas berasal dari Blender MCP saat ini atau snapshot historis?",
        )
        for prompt in prompts:
            with self.subTest(prompt=prompt):
                decision = classify_intent(prompt)
                self.assertEqual(decision.intent, Intent.ANALYSIS)
                self.assertEqual(decision.reason, "live_scene_inspection")
                self.assertTrue(needs_live_facts(prompt, decision))

    def test_conceptual_collection_and_material_questions_stay_discussion(self):
        prompt = "Jelaskan konsep Collection dan material di Blender."
        decision = classify_intent(prompt)
        self.assertEqual(decision.intent, Intent.DISCUSSION)
        self.assertFalse(needs_live_facts(prompt, decision))

    def test_conceptual_rotation_and_scale_questions_stay_discussion(self):
        prompt = "Jelaskan konsep rotasi dan skala object di Blender."
        decision = classify_intent(prompt)
        self.assertEqual(decision.intent, Intent.DISCUSSION)
        self.assertFalse(needs_live_facts(prompt, decision))

    def test_saved_task_title_is_not_misclassified_as_a_modeling_command(self):
        prompt = 'Apa status task "Tambahkan jalur akses" yang tersimpan?'
        decision = classify_intent(prompt)
        self.assertEqual(decision.intent, Intent.DISCUSSION)
        self.assertEqual(decision.reason, "saved_task_lookup")
        self.assertFalse(decision.structured_model_request)
        self.assertFalse(needs_live_facts(prompt))
        self.assertTrue(needs_project_memory_context(prompt, decision))

    def test_direct_road_command_still_creates_a_reviewable_plan(self):
        decision = classify_intent("Tambahkan jalur akses.")
        self.assertEqual(decision.intent, Intent.PLANNING)
        self.assertTrue(decision.structured_model_request)
        self.assertTrue(needs_live_facts("Tambahkan jalur akses.", decision))


if __name__ == "__main__":
    unittest.main(verbosity=2)
