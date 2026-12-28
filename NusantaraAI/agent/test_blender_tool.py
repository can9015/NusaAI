import asyncio
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


MCP_DIRECTORY = Path(
    r"D:\Webserver\AIProjects\NusantaraAI\blender_mcp\mcp"
)


async def main():

    server = StdioServerParameters(
        command="uv",
        args=[
            "--directory",
            str(MCP_DIRECTORY),
            "run",
            "blender-mcp",
            "--transport",
            "stdio",
        ],
    )

    print("Connecting to Blender MCP...")

    async with stdio_client(server) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            print("[SUCCESS] MCP initialized.")

            # Memeriksa keberadaan tool
            tools = await session.list_tools()

            available = {
                tool.name for tool in tools.tools
            }

            if "get_objects_summary" not in available:
                raise RuntimeError(
                    "get_objects_summary tidak ditemukan."
                )

            # Memanggil tool sungguhan
            print("\nExecuting get_objects_summary...")

            result = await session.call_tool(
                name="get_objects_summary",
                arguments={},
            )

            if getattr(result, "isError", False):
                raise RuntimeError(
                    f"MCP tool error: {result.content}"
                )

            print("\n========== BLENDER SCENE ==========\n")

            for item in result.content:

                if hasattr(item, "text"):
                    print(item.text)

                else:
                    print(
                        f"[Content type: {type(item).__name__}]"
                    )

            print("\n===================================")
            print("BLENDER TOOL EXECUTION SUCCESS")


if __name__ == "__main__":
    asyncio.run(main())