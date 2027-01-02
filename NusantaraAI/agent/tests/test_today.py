import unittest
from datetime import date

from nusantara_ai import websearch


class TodayTest(unittest.TestCase):
    def test_current_questions_carry_date_and_year(self):
        day = date(2027, 1, 2)
        self.assertIn("2 Januari 2027", websearch.today_note(day))
        self.assertTrue(websearch.query_from("siapa presiden Indonesia saat ini", today=day).endswith("2027"))
        self.assertNotIn("2027", websearch.query_from("apa itu fotosintesis", today=day))


if __name__ == "__main__":
    unittest.main()
