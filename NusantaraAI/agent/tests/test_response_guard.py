import unittest

from nusantara_ai.response_guard import (
    is_obviously_incomplete,
    merge_continuation,
    deduplicate_repeated_sections,
    normalize_known_api_pseudonyms,
    remove_trailing_incomplete_marker,
    strip_unrequested_python_blocks,
    strip_unverified_scene_state_claims,
    strip_misassigned_gltf_import_options,
    normalize_asset_pipeline_claims,
    strip_unrequested_cjk_text,
)


class ResponseGuardTests(unittest.TestCase):
    def test_unrequested_python_block_is_removed(self):
        answer = "Penjelasan.\n```python\nbpy.ops.object.delete()\n```"
        cleaned, count = strip_unrequested_python_blocks(
            "Jelaskan konsep collection Blender.", answer
        )
        self.assertEqual(count, 1)
        self.assertNotIn("bpy.ops.object.delete", cleaned)
        self.assertIn("dihilangkan", cleaned)

    def test_explicit_code_request_keeps_python_block_for_validation(self):
        answer = "Contoh:\n```python\nprint('hello')\n```"
        cleaned, count = strip_unrequested_python_blocks(
            "Tuliskan contoh kode Python.", answer
        )
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)

    def test_non_python_fences_are_not_removed(self):
        answer = "Diagram:\n```mermaid\ngraph TD; A-->B\n```"
        cleaned, count = strip_unrequested_python_blocks("Jelaskan alur.", answer)
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)

    def test_explicit_no_code_instruction_overrides_code_keyword(self):
        answer = "Contoh:\n```python\nprint('hello')\n```"
        cleaned, count = strip_unrequested_python_blocks(
            "Jelaskan konsep ini, jangan berikan kode.", answer
        )
        self.assertEqual(count, 1)
        self.assertNotIn("print('hello')", cleaned)

    def test_dangling_markdown_bullet_is_detected_and_removed_before_continuation(self):
        answer = "## Struktur koleksi\n*"
        self.assertTrue(is_obviously_incomplete(answer))
        self.assertEqual(remove_trailing_incomplete_marker(answer), "## Struktur koleksi")

    def test_unfinished_clause_and_short_unpunctuated_tail_are_detected(self):
        self.assertTrue(is_obviously_incomplete("Jalur akses akan menjadi"))
        self.assertTrue(is_obviously_incomplete("Gunakan template"))
        self.assertTrue(is_obviously_incomplete("## Tahap berikutnya"))

    def test_completed_markdown_bullet_is_not_flagged(self):
        answer = "## Struktur koleksi\n* Koleksi utama berisi subkoleksi."
        self.assertFalse(is_obviously_incomplete(answer))

    def test_unverified_live_scene_claim_is_removed_without_live_facts(self):
        answer = (
            "Konsepnya dibagi per area. "
            "Kaitan dengan Live Facts: Saat ini scene Anda memiliki object dasar (Cube, Camera, Light)."
        )
        cleaned, count = strip_unverified_scene_state_claims(answer, live_facts_read=False)
        self.assertEqual(count, 1)
        self.assertNotIn("Cube, Camera, Light", cleaned)
        self.assertNotIn("Live Facts tidak dibaca", cleaned)
        self.assertNotIn("[Klaim kondisi scene", cleaned)

    def test_live_scene_claim_is_preserved_when_live_facts_were_read(self):
        answer = "Scene saat ini memiliki object Cube."
        cleaned, count = strip_unverified_scene_state_claims(answer, live_facts_read=True)
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)


    def test_export_automatic_batching_claim_is_corrected(self):
        answer = (
            "Blender memiliki fitur automatic batching saat ekspor GLB/glTF "
            "yang menggabungkan mesh ke satu draw call."
        )
        cleaned, count = normalize_asset_pipeline_claims(answer)
        self.assertEqual(count, 1)
        self.assertIn("bukan automatic batching", cleaned)
        self.assertIn("EXT_mesh_gpu_instancing", cleaned)

    def test_blender_lod_groups_claim_is_corrected(self):
        answer = "Blender menyediakan fitur LOD Groups di editor untuk transisi otomatis."
        cleaned, count = normalize_asset_pipeline_claims(answer)
        self.assertEqual(count, 1)
        self.assertIn("Jangan mengasumsikan Blender memiliki LOD Groups bawaan", cleaned)

    def test_sculpt_topology_claim_is_corrected(self):
        answer = "Proses sculpting tidak mengubah topology dasar mesh."
        cleaned, count = normalize_asset_pipeline_claims(answer)
        self.assertEqual(count, 1)
        self.assertIn("Sculpting dapat mengubah geometri dan topology", cleaned)

    def test_instancing_one_draw_call_claim_is_corrected(self):
        answer = "Instancing memastikan semua pohon dirender dengan satu draw call."
        cleaned, count = normalize_asset_pipeline_claims(answer)
        self.assertEqual(count, 1)
        self.assertIn("tidak menjamin satu draw call", cleaned)

    def test_collision_is_not_claimed_to_become_runtime_collider_automatically(self):
        answer = "Data collision diekspor ke GLB agar dikenali oleh engine game."
        cleaned, count = normalize_asset_pipeline_claims(answer)
        self.assertEqual(count, 1)
        self.assertIn("tidak otomatis menjadi Collider/RigidBody aktif", cleaned)

    def test_collection_child_uses_children_link_not_objects_link(self):
        answer = (
            "Artist menautkan berbagai Collection tersebut ke satu scene utama "
            "menggunakan collection.objects.link(object)."
        )
        cleaned, count = normalize_asset_pipeline_claims(answer)
        self.assertEqual(count, 1)
        self.assertIn("scene.collection.children.link(child_collection)", cleaned)

    def test_normal_object_to_collection_link_is_not_changed(self):
        answer = "Object baru ditautkan ke Collection dengan collection.objects.link(object)."
        cleaned, count = normalize_asset_pipeline_claims(answer)
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)

    def test_no_code_answer_is_unchanged(self):
        answer = "Jawaban konseptual tanpa kode."
        cleaned, count = strip_unrequested_python_blocks("Bahas terrain.", answer)
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)

    def test_known_collection_link_pseudonyms_are_corrected(self):
        answer = (
            "Gunakan Collection Objects.link() dan Collection.children.link()."
        )
        cleaned, count = normalize_known_api_pseudonyms(answer)
        self.assertEqual(count, 2)
        self.assertIn("collection.objects.link(object)", cleaned)
        self.assertIn("collection.children.link(child_collection)", cleaned)
        self.assertNotIn("Collection Objects.link()", cleaned)


    def test_conceptual_collection_and_object_scene_language_is_not_removed(self):
        answer = (
            "Collection mengelompokkan object dalam scene assembly.\n"
            "Satu object dapat menjadi anggota beberapa Collection dalam scene yang sama."
        )
        cleaned, count = strip_unverified_scene_state_claims(answer, live_facts_read=False)
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)

    def test_current_scene_inventory_claim_is_removed(self):
        answer = "Saat ini scene Blender Anda memiliki 3 object: Cube, Camera, Light."
        cleaned, count = strip_unverified_scene_state_claims(answer, live_facts_read=False)
        self.assertEqual(count, 1)
        self.assertNotIn("Cube", cleaned)
        self.assertNotIn("Live Facts tidak dibaca", cleaned)
        self.assertNotIn("[Klaim kondisi scene", cleaned)

    def test_continuation_duplicate_heading_and_paragraph_are_removed(self):
        previous = (
            "Bagian sebelumnya.\n\n"
            "### 7. Persiapan LOD\n\n"
            "Sistem LOD merupakan bagian dari optimasi runtime."
        )
        continuation = (
            "### 7. Persiapan LOD\n\n"
            "Sistem LOD merupakan bagian dari optimasi runtime.\n\n"
            "### 8. Export GLB\n\n"
            "Validasi dilakukan di runtime."
        )
        merged = merge_continuation(previous, continuation)
        self.assertEqual(merged.count("### 7. Persiapan LOD"), 1)
        self.assertEqual(merged.count("Sistem LOD merupakan bagian dari optimasi runtime."), 1)
        self.assertIn("### 8. Export GLB", merged)

    def test_repeated_numbered_section_and_duplicate_opener_are_removed(self):
        answer = (
            "### 7. Persiapan LOD\n\n"
            "Sistem LOD perlu disiapkan sebagai beberapa varian mesh.\n\n"
            "### 7. Persiapan LOD\n\n"
            "Sistem LOD perlu disiapkan sebagai beberapa varian mesh.\n\n"
            "Namun, pemilihan LOD tetap bergantung pada runtime target."
        )
        cleaned, count = deduplicate_repeated_sections(answer)
        self.assertEqual(count, 2)
        self.assertEqual(cleaned.count("### 7. Persiapan LOD"), 1)
        self.assertEqual(cleaned.count("Sistem LOD perlu disiapkan sebagai beberapa varian mesh."), 1)
        self.assertIn("Namun, pemilihan LOD tetap bergantung pada runtime target.", cleaned)

    def test_repeated_non_numbered_heading_is_not_removed(self):
        answer = "### Catatan\n\nIsi pertama.\n\n### Catatan\n\nIsi kedua."
        cleaned, count = deduplicate_repeated_sections(answer)
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)

    def test_unrequested_cjk_fragment_is_removed(self):
        cleaned, count = strip_unrequested_cjk_text(
            "Jelaskan dalam Bahasa Indonesia.",
            "Faktor ini terkait beberapa 这些因素 teknis."
        )
        self.assertEqual(count, 1)
        self.assertNotIn("这些因素", cleaned)
        self.assertIn("Faktor ini terkait beberapa teknis.", cleaned)

    def test_cjk_is_preserved_when_user_requests_that_script(self):
        answer = "这是一段中文说明。"
        cleaned, count = strip_unrequested_cjk_text("请用中文回答。", answer)
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)

    def test_import_only_gltf_options_are_held_from_export_operator_paragraph(self):
        answer = (
            "Gunakan operator bpy.ops.export_scene.gltf dengan parameter "
            "import_pack_images=True dan merge_vertices=False."
        )
        cleaned, count = strip_misassigned_gltf_import_options(answer)
        self.assertEqual(count, 1)
        self.assertNotIn("import_pack_images=True", cleaned)
        self.assertIn("parameter impor glTF", cleaned)
        self.assertIn("bukan parameter ekspor", cleaned)
        self.assertNotIn("[Pernyataan API ditahan", cleaned)

    def test_correct_import_export_distinction_is_preserved(self):
        answer = (
            "import_pack_images adalah opsi impor, bukan opsi ekspor. "
            "Periksa signature operator ekspor secara terpisah."
        )
        cleaned, count = strip_misassigned_gltf_import_options(answer)
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)


    def test_export_operator_with_correct_import_option_explanation_is_preserved(self):
        answer = (
            "Operator bpy.ops.export_scene.gltf digunakan untuk ekspor. "
            "import_pack_images adalah opsi impor, bukan opsi ekspor."
        )
        cleaned, count = strip_misassigned_gltf_import_options(answer)
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)


if __name__ == "__main__":
    unittest.main(verbosity=2)
