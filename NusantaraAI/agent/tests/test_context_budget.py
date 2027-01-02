import unittest

from nusantara_ai import websearch
from nusantara_ai.core.context import fit


class ContextBudgetTest(unittest.TestCase):
    def test_keeps_system_instructions_and_question(self):
        pinned = {"role": "user", "content": "Instruksi tetap: ringkas"}
        history = [{"role": "assistant", "content": "x" * 2000} for _ in range(8)]
        messages = [{"role": "system", "content": "s"}, pinned, *history, {"role": "user", "content": "q"}]
        result = fit(messages, 4096, 1600)
        self.assertEqual((result[0], result[1], result[-1]), (messages[0], pinned, messages[-1]))
        self.assertLess(len(result), len(messages))

    def test_current_time_questions_search_but_private_do_not(self):
        self.assertTrue(websearch.plan("siapa presiden Indonesia saat ini"))
        self.assertTrue(websearch.plan("berapa harga emas hari ini"))
        self.assertFalse(websearch.plan("apa isi file saya hari ini"))
        self.assertFalse(websearch.plan("bagaimana cara kerja mesin ini"))


if __name__ == "__main__":
    unittest.main()
