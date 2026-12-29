import unittest
from pathlib import Path
from types import SimpleNamespace

from nusantara_ai.blender_mcp import BlenderMCP


class FakeSession:
    def __init__(self):
        self.last_call = None

    async def call_tool(self, name, arguments=None):
        self.last_call = (name, arguments)
        return SimpleNamespace(
            isError=False,
            structuredContent={"status": "ok", "name": "Cube", "type": "MESH"},
            content=[],
        )


class BlenderMCPObjectDetailTests(unittest.IsolatedAsyncioTestCase):
    def make_client(self, schema):
        client = BlenderMCP(Path("."))
        client.tools = {
            "get_object_detail_summary": SimpleNamespace(inputSchema=schema)
        }
        client.session = FakeSession()
        return client

    async def test_uses_name_parameter_advertised_by_mcp_schema(self):
        client = self.make_client({
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        })

        result = await client.object_detail("Cube")

        self.assertEqual(
            client.session.last_call,
            ("get_object_detail_summary", {"name": "Cube"}),
        )
        self.assertEqual(result["name"], "Cube")

    async def test_supports_legacy_object_name_schema(self):
        client = self.make_client({
            "type": "object",
            "properties": {"object_name": {"type": "string"}},
            "required": ["object_name"],
        })

        await client.object_detail("Cube")

        self.assertEqual(
            client.session.last_call,
            ("get_object_detail_summary", {"object_name": "Cube"}),
        )

    async def test_refuses_to_guess_when_schema_has_no_name_parameter(self):
        client = self.make_client({
            "type": "object",
            "properties": {"collection_name": {"type": "string"}},
            "required": ["collection_name"],
        })

        with self.assertRaisesRegex(RuntimeError, "tidak memiliki parameter nama object"):
            await client.object_detail("Cube")

        self.assertIsNone(client.session.last_call)


if __name__ == "__main__":
    unittest.main(verbosity=2)
