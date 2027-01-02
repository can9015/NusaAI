import asyncio

import httpx

from nusantara_ai.skills.blender.studio.library import textures


def test_download_uses_popular_match_and_caches(tmp_path):
    seen = []

    def serve(request):
        seen.append(request.url.path)
        if request.url.path == "/assets":
            return httpx.Response(200, json={"a": {"tags": ["wood", "planks"], "download_count": 1},
                                             "b": {"tags": ["wood", "planks", "dark"], "download_count": 9}})
        if request.url.path.startswith("/files/"):
            return httpx.Response(200, json={"Diffuse": {"1k": {"jpg": {"url": "https://dl.polyhaven.org/x.jpg"}}}})
        return httpx.Response(200, content=b"jpg")

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(serve)) as client:
            return await textures.fetch("pasang tekstur kayu", tmp_path, client)

    assert set(asyncio.run(run())) == {"kayu", "kayu_tua"} and "/files/b" in seen
    count = len(seen)
    asyncio.run(run())
    assert len(seen) == count
    assert textures.wants("pasang tekstur") and not textures.wants("buat lagi berbeda tektur")
