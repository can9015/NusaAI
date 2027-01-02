"""Bicara langsung ke add-on MCP Blender (JSON diakhiri byte nol)."""
from __future__ import annotations

import asyncio
import json
from typing import Any


class Addon:
    def __init__(self, port: int = 9876) -> None:
        self.port, self.mcp = port, self

    async def call(self, _: str, args: dict[str, Any]) -> dict[str, Any]:
        async def talk() -> bytes:
            reader, writer = await asyncio.open_connection("localhost", self.port)
            try:
                message = {"type": "execute", "code": args["code"], "strict_json": False}
                writer.write(json.dumps(message).encode() + b"\0")
                await writer.drain()
                data = b""
                while b"\0" not in data:
                    chunk = await reader.read(65536)
                    if not chunk:
                        raise ConnectionError("add-on Blender menutup sambungan sebelum membalas")
                    data += chunk
                return data.split(b"\0")[0]
            finally:
                writer.close()

        return json.loads(await asyncio.wait_for(talk(), 120))


async def direct() -> Addon:
    return Addon()
