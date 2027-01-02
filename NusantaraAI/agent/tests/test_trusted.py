import unittest

from nusantara_ai.websearch import trusted_first


class TrustedFirstTest(unittest.TestCase):
    def test_official_sites_first(self):
        found = [("a", "https://blog.example.com/x", ""), ("b", "https://www.bi.go.id/y", ""),
                 ("c", "https://fakekompas.com/z", ""), ("d", "https://money.kompas.com/w", "")]
        self.assertEqual([r[0] for r in trusted_first(found)], ["b", "d", "a", "c"])


if __name__ == "__main__":
    unittest.main()
