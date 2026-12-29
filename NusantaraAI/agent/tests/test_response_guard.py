import unittest

from nusantara_ai.response_guard import (
    is_obviously_incomplete,
    normalize_known_api_pseudonyms,
    remove_trailing_incomplete_marker,
    strip_unrequested_python_blocks,
    strip_unverified_scene_state_claims,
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
        self.assertIn("Live Facts tidak dibaca", cleaned)

    def test_live_scene_claim_is_preserved_when_live_facts_were_read(self):
        answer = "Scene saat ini memiliki object Cube."
        cleaned, count = strip_unverified_scene_state_claims(answer, live_facts_read=True)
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
