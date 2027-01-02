import unittest

from nusantara_ai.recall import follow_up


class FollowUpTest(unittest.TestCase):
    def test_short_question_stays_on_current_topic(self):
        history = [{"role": "user", "content": "cari info tentang aplikasi kasir"}]
        self.assertEqual(follow_up("dimana mendownload gratisnya", history), history[0]["content"])
        self.assertEqual(follow_up("lanjutkan progres kemarin itu", history), "")
        self.assertEqual(follow_up("apa itu fotosintesis", []), "")


if __name__ == "__main__":
    unittest.main()
