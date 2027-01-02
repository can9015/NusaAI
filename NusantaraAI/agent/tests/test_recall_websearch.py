import asyncio
import unittest

import httpx

from nusantara_ai import websearch
from nusantara_ai.core.context import extra_context, with_context
from nusantara_ai.recall import recall


def chat(title, *texts):
    return {"title": title, "messages": [{"role": "user" if i % 2 == 0 else "assistant", "content": t}
                                         for i, t in enumerate(texts)]}


ARCHIVE = [chat("Resep", "resep rendang daging", "Siapkan santan"),
           chat("Rumah adat", "buat aset rumah adat lampung di blender", "Tiang sudah dibuat",
                "salah, atapnya harus limas", "Baik, atap limas belum dibuat")]


class RecallTests(unittest.TestCase):
    def test_relevant_chat_and_correction(self):
        text, titles = recall("lanjutkan rumah adat lampung", ARCHIVE)
        self.assertEqual(titles[0], "Rumah adat")
        self.assertIn("atapnya harus limas", text)
        self.assertIn("Sudah dibuat", text)

    def test_unrelated_message_gets_nothing(self):
        self.assertEqual(recall("halo", ARCHIVE), ("", []))
        self.assertEqual(recall("lanjutkan", []), ("", []))

    def test_context_is_inserted_before_question(self):
        messages = [{"role": "system", "content": "a"}, {"role": "user", "content": "q"}]
        self.assertEqual(with_context(messages), messages)
        token = extra_context.set("ingat")
        try:
            self.assertEqual([m["content"] for m in with_context(messages)], ["a", "ingat", "q"])
        finally:
            extra_context.reset(token)


class WebSearchTests(unittest.TestCase):
    def test_plan_only_when_useful(self):
        self.assertEqual(websearch.plan("apa itu fotosintesis"), ["web", "global"])
        self.assertEqual(websearch.plan("cari di internet solusi error python KeyError"), ["web", "global", "stackoverflow"])
        for message in ("halo", "apa isi file ini?", "buat fungsi python", "bagaimana proyek saya?"):
            self.assertEqual(websearch.plan(message), [], message)

    def test_private_numbers_are_not_sent(self):
        query = websearch.query_from("siapa pemilik a@b.com nomor 0812 3456 7890")
        self.assertNotIn("@", query)
        self.assertNotIn("3456", query)

    def test_search_parses_and_survives_failure(self):
        def handler(request):
            return httpx.Response(200, json={"query": {"pages": {"1": {
                "index": 1, "title": "Fotosintesis", "fullurl": "https://id.wikipedia.org/wiki/Fotosintesis",
                "extract": "Proses <b>tumbuhan</b>."}}}})

        found = asyncio.run(websearch.search("wikipedia", "apa itu fotosintesis",
                                             transport=httpx.MockTransport(handler)))
        self.assertEqual(found[0]["snippet"], "Proses tumbuhan .")
        failed = asyncio.run(websearch.search("wikipedia", "apa itu x y z",
                                              transport=httpx.MockTransport(lambda r: httpx.Response(500))))
        self.assertEqual(failed, [])


if __name__ == "__main__":
    unittest.main()
