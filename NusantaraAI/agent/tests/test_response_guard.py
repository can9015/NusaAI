import unittest

from nusantara_ai.response_guard import strip_unrequested_python_blocks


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

    def test_no_code_answer_is_unchanged(self):
        answer = "Jawaban konseptual tanpa kode."
        cleaned, count = strip_unrequested_python_blocks("Bahas terrain.", answer)
        self.assertEqual(count, 0)
        self.assertEqual(cleaned, answer)


if __name__ == "__main__":
    unittest.main(verbosity=2)
