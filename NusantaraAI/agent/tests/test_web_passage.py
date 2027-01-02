import asyncio
import unittest
from unittest import mock

import httpx

from nusantara_ai import websearch


class WebSearchTest(unittest.TestCase):
    def test_reads_page_and_rejects_local_address(self):
        found = [("Emas", "http://93.184.216.34/a", "cuplikan"), ("Lokal", "http://127.0.0.1/x", "asli")]
        page = httpx.MockTransport(lambda r: httpx.Response(200, html="<p>harga emas naik</p>"))
        with mock.patch.object(websearch, "_web", return_value=found):
            result = asyncio.run(websearch.search("web", "berapa harga emas", transport=page))
        self.assertEqual([r["snippet"] for r in result], ["harga emas naik", "asli"])


if __name__ == "__main__":
    unittest.main()
