import asyncio

import httpx

from nusantara_ai import guide, websearch


def test_kerangka_mengikuti_jenis_pertanyaan():
    assert "Urutan pengerjaan" in guide.instruction("bagaimana cara membuat toko online")
    assert "tabel" in guide.instruction("apa bedanya SSD dan HDD")
    assert "penyebab" in guide.instruction("printer saya tidak bisa mencetak")
    assert "Lanjut yang mana" in guide.instruction("jelaskan apa itu fotosintesis")
    for plain in ("halo", "makasih ya", "terjemahkan kalimat ini ke inggris"):
        assert guide.instruction(plain) == ""
    assert guide.instruction("buatkan kode python untuk cara sortir") == ""


def test_sumber_gambar_diskusi_dan_dokumentasi():
    assert websearch.plan("carikan referensi desain rumah panggung")[-1] == "images"
    assert "diskusi" in websearch.plan("bagaimana pengalaman orang memakai panel surya")
    assert "docs" in websearch.plan("dokumentasi resmi FastAPI")
    assert "images" not in websearch.plan("siapa presiden Indonesia sekarang")


def test_gambar_dari_openverse_disaring():
    def reply(request):
        assert request.url.params["mature"] == "false"
        return httpx.Response(200, json={"results": [
            {"title": "Rumah", "foreign_landing_url": "https://example.org/a", "thumbnail": "https://example.org/t.jpg",
             "license": "by"},
            {"title": "Buruk", "foreign_landing_url": "javascript:x", "thumbnail": "https://example.org/t.jpg"}]})

    found = asyncio.run(websearch.search("images", "referensi gambar rumah panggung",
                                         transport=httpx.MockTransport(reply)))
    assert [i["title"] for i in found] == ["Rumah"] and found[0]["thumb"]
