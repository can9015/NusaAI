import asyncio

from nusantara_ai.core.model import OllamaChatModel, chosen


class _Client:
    def __init__(self):
        self.used = []

    async def post(self, url, json):
        self.used.append(json["model"])

        class Reply:
            def raise_for_status(self): pass
            def json(self): return {"message": {"content": "ok"}}
        return Reply()


def test_model_pilihan_dipakai_lalu_kembali_ke_bawaan():
    model = OllamaChatModel(base_url="http://x", model="bawaan")
    model._client, model.connected = _Client(), True

    async def run():
        await model.chat([{"role": "user", "content": "a"}])
        token = chosen.set("lain")
        await model.chat([{"role": "user", "content": "a"}])
        chosen.reset(token)
        await model.chat([{"role": "user", "content": "a"}])

    asyncio.run(run())
    assert model._client.used == ["bawaan", "lain", "bawaan"]
