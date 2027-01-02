import asyncio

import pytest

from nusantara_ai.skills.blender import studio


class Engine:
    def __init__(self):
        self.codes = []
        self.mcp = self

    async def call(self, _, args):
        self.codes.append(args["code"])
        return {"status": "ok", "objek": 3}


def test_prepare_writes_nothing_and_run_is_single_use():
    engine = Engine()

    async def get():
        return engine

    async def flow():
        box = studio.Studio()
        job = await box.prepare("buat rumah panggung pesagi di blender", None, get)
        assert job["connected"] and job["template"] and len(engine.codes) == 1
        assert (await box.run(job["job"], get))["objects"] == 3
        with pytest.raises(ValueError):
            await box.run(job["job"], get)

    asyncio.run(flow())


def test_problem_reports_the_reason():
    async def broken():
        raise ConnectionError("server mati")

    assert "server mati" in asyncio.run(studio.Studio().problem(broken))
    assert "Lamban_Balak" in studio.HELPERS + studio.house_code("3 model rumah panggung")[0]


def test_addon_speaks_null_terminated_json():
    async def flow():
        async def serve(reader, writer):
            assert b'"type": "execute"' in await reader.readuntil(b"\0")
            writer.write(b'{"status": "ok", "result": {"objek": 7}}\0')
            await writer.drain()
            writer.close()

        server = await asyncio.start_server(serve, "localhost", 0)
        async with server:
            port = server.sockets[0].getsockname()[1]
            return await studio.Addon(port).call("execute_blender_code", {"code": "result = {}"})

    assert asyncio.run(flow())["result"]["objek"] == 7
