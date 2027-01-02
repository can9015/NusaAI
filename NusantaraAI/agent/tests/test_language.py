import asyncio

from nusantara_ai import guide, websearch
from nusantara_ai.lang import is_english


def test_bahasa_pesan():
    assert is_english("how do I install the app?")
    assert is_english("ok next", [{"role": "user", "content": "what is the difference between them"}])
    assert not is_english("bagaimana cara install aplikasi ini?")
    assert not is_english("cara pakai the force di game")
    assert "What next?" in guide.instruction("how to make an online store", english=True)


def test_pertanyaan_indonesia_dicari_juga_dalam_bahasa_inggris(monkeypatch):
    assert websearch.plan("bagaimana cara merawat tanaman hidroponik")[:2] == ["web", "global"]
    assert "global" not in websearch.plan("what is hydroponics")
    asked = []
    monkeypatch.setattr(websearch, "_web", lambda query, region="id-id": asked.append((query, region)) or [])

    class Model:
        async def chat(self, messages, **options):
            return "hydroponic plant care\n"

    async def run():
        english = await websearch.to_english(Model(), "bagaimana cara merawat tanaman hidroponik")
        await websearch.search("global", "bagaimana cara merawat tanaman hidroponik", english=english)
        return english

    assert asyncio.run(run()) == "hydroponic plant care"
    assert asked == [("hydroponic plant care", "us-en")]
