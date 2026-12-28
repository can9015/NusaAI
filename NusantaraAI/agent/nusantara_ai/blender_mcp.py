from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any



READ_ONLY_TOOLS = {
    "get_objects_summary",
    "get_object_detail_summary",
    "get_blendfile_summary_datablocks",
    "get_blendfile_summary_missing_files",
    "get_blendfile_summary_of_linked_libraries",
    "get_blendfile_summary_path_info",
    "get_blendfile_summary_usage_guess",
    "get_screenshot_of_window_as_json",
}


def parse_result(result: Any) -> dict[str, Any]:
    is_error = getattr(result, "isError", getattr(result, "is_error", False))
    if is_error:
        raise RuntimeError("Blender MCP mengembalikan error: " + str(getattr(result, "content", ""))[:2000])
    structured = getattr(result, "structuredContent", getattr(result, "structured_content", None))
    if isinstance(structured, dict):
        payload = structured
    else:
        payload = None
        for item in getattr(result, "content", []) or []:
            text_value = getattr(item, "text", None)
            if text_value:
                try:
                    payload = json.loads(text_value)
                    break
                except json.JSONDecodeError:
                    continue
        if payload is None:
            raise RuntimeError("Respons MCP tidak memiliki payload JSON yang bisa dibaca.")
    while isinstance(payload, dict) and isinstance(payload.get("result"), dict):
        payload = payload["result"]
    if not isinstance(payload, dict):
        raise RuntimeError("Payload MCP bukan object JSON.")
    if payload.get("status") == "error":
        raise RuntimeError(str(payload.get("message") or payload))
    return payload


class BlenderMCP:
    def __init__(self, mcp_directory: Path):
        self.mcp_directory = Path(mcp_directory).resolve()
        self._stdio_context = None
        self._session_context = None
        self.session: Any = None
        self.tools: dict[str, Any] = {}

    async def connect(self) -> None:
        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
        except ImportError as exc:
            raise RuntimeError("Dependensi MCP SDK belum terpasang. Jalankan `uv sync` di folder agent.") from exc
        uv = shutil.which("uv")
        if not uv:
            raise RuntimeError("`uv` tidak ditemukan di PATH. Instal uv dan buka PowerShell baru.")
        if not self.mcp_directory.is_dir():
            raise FileNotFoundError(f"Folder Blender MCP tidak ditemukan: {self.mcp_directory}")
        params = StdioServerParameters(
            command=uv,
            args=["--directory", str(self.mcp_directory), "run", "blender-mcp", "--transport", "stdio"],
        )
        self._stdio_context = stdio_client(params)
        read_stream, write_stream = await self._stdio_context.__aenter__()
        self._session_context = ClientSession(read_stream, write_stream)
        self.session = await self._session_context.__aenter__()
        await self.session.initialize()
        response = await self.session.list_tools()
        self.tools = {tool.name: tool for tool in response.tools}

    async def close(self) -> None:
        if self._session_context is not None:
            await self._session_context.__aexit__(None, None, None)
            self._session_context = None
        if self._stdio_context is not None:
            await self._stdio_context.__aexit__(None, None, None)
            self._stdio_context = None
        self.session = None
        self.tools = {}

    async def call(self, tool_name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        if self.session is None:
            raise RuntimeError("Blender MCP belum terhubung.")
        if tool_name not in self.tools:
            raise KeyError("Tool Blender MCP tidak tersedia: " + tool_name)
        result = await self.session.call_tool(tool_name, arguments=arguments or {})
        return parse_result(result)

    async def preflight(self) -> dict[str, dict[str, Any]]:
        payloads: dict[str, dict[str, Any]] = {}
        for name in ("get_objects_summary", "get_blendfile_summary_datablocks", "get_blendfile_summary_path_info"):
            payloads[name] = await self.call(name, {})
        return payloads

    async def object_detail(self, name: str) -> dict[str, Any]:
        return await self.call("get_object_detail_summary", {"object_name": name})

    def tool_available(self, name: str) -> bool:
        return name in self.tools
