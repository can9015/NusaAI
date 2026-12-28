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

    print("=" * 60)
    print("NUSANTARA AI - BLENDER MCP CONNECTION TEST")
    print("=" * 60)

    try:
        async with stdio_client(server) as (read, write):

            async with ClientSession(read, write) as session:

                # Inisialisasi MCP
                await session.initialize()

                print("\n[CONNECTED] MCP Server berhasil terhubung.")

                # Membaca semua tools dari Blender
                result = await session.list_tools()

                print(f"\n[TOOLS] Ditemukan {len(result.tools)} tools.\n")

                for index, tool in enumerate(result.tools, start=1):

                    print(f"{index}. {tool.name}")

                    if tool.description:
                        print(f"   {tool.description[:200]}")

                if not result.tools:
                    print("\n[WARNING] Tidak ditemukan tools.")

                print("\n" + "=" * 60)
                print("MCP CONNECTION TEST FINISHED")
                print("=" * 60)

    except Exception as error:
        print("\n[MCP ERROR]")
        print(type(error).__name__, error)
        raise


if __name__ == "__main__":
    asyncio.run(main())