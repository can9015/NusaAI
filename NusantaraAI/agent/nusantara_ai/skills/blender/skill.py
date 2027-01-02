"""Lazy adapter for the existing Blender runtime."""
from __future__ import annotations

import asyncio
from typing import Any

from ...config import Settings
from . import project


class BlenderSkill:
    skill_id = "blender"

    def __init__(self, settings: Settings, *, read_only: bool = True) -> None:
        self.settings = settings
        self.read_only = bool(read_only)
        self._engine: Any | None = None
        self._connect_error: str | None = None
        self._lock = asyncio.Lock()
        self._builder: project.ProjectBuilder | None = None

    async def get_engine(self):
        if self._engine is not None and self._engine.connected:
            return self._engine
        async with self._lock:
            if self._engine is not None and self._engine.connected:
                return self._engine
            from .runtime import AgentEngine as BlenderAgentEngine

            candidate = BlenderAgentEngine(self.settings)
            candidate.set_read_only(self.read_only)
            try:
                await candidate.connect()
            except Exception as exc:
                self._connect_error = f"{type(exc).__name__}: {exc}"
                try:
                    await candidate.close()
                except Exception:
                    pass
                raise
            self._engine = candidate
            self._connect_error = None
            return candidate

    async def respond(self, prompt: str, model: Any = None) -> dict[str, Any]:
        if model is not None and project.matches(prompt):
            if self._builder is None:
                self._builder = project.ProjectBuilder(self.settings.runtime_dir)
            answer = await self._builder.handle(prompt, model, self.get_engine)
            return {"kind": "answer", "answer": answer, "skill": self.skill_id, "source": "blender_project"}
        engine = await self.get_engine()
        result = await engine.chat(prompt)
        result.setdefault("skill", self.skill_id)
        return result

    def set_read_only(self, enabled: bool) -> None:
        self.read_only = bool(enabled)
        if self._engine is not None:
            self._engine.set_read_only(self.read_only)

    async def close(self) -> None:
        if self._engine is not None:
            await self._engine.close()
            self._engine = None

    def status(self) -> dict[str, Any]:
        connected = bool(self._engine and self._engine.connected)
        return {
            "loaded": self._engine is not None,
            "connected": connected,
            "mcp_tools": sorted(self._engine.mcp.tools) if self._engine is not None else [],
            "last_error": self._connect_error,
        }
