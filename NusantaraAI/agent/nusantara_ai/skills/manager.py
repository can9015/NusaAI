"""Skill lifecycle and dispatch, outside the universal core."""
from __future__ import annotations

from typing import Any

from ..config import Settings
from ..core.skills import SkillRegistry
from .chat.manifest import SKILL_MANIFEST as CHAT_MANIFEST
from .chat.skill import ChatSkill
from .code.manifest import SKILL_MANIFEST as CODE_MANIFEST
from .code.skill import CodeSkill
from .blender.manifest import SKILL_MANIFEST as BLENDER_MANIFEST
from .blender.skill import BlenderSkill


class SkillManager:
    """Owns built-in skill handlers while Core depends on one stable manager API."""

    def __init__(self, settings: Settings, *, read_only: bool = True) -> None:
        self.settings = settings
        self.registry = SkillRegistry([CHAT_MANIFEST, CODE_MANIFEST, BLENDER_MANIFEST])
        self.chat = ChatSkill()
        self.code = CodeSkill()
        self.blender = BlenderSkill(settings, read_only=read_only)

    async def respond(
        self,
        skill_id: str,
        model: Any,
        prompt: str,
        history: list[dict[str, str]],
        *,
        capability: str,
        route_reason: str,
        read_only: bool,
    ) -> dict[str, Any]:
        if skill_id == "chat":
            answer = await self.chat.respond(model, prompt, history)
            return {
                "kind": "answer",
                "answer": answer,
                "source": "ollama_chat_skill",
                "skill": "chat",
                "capability": capability,
                "route_reason": route_reason,
                "read_only": read_only,
            }
        if skill_id == "code":
            answer, validation = await self.code.respond(model, prompt, history)
            if validation["checked_python_blocks"]:
                if validation["syntax_valid"]:
                    answer += (
                        "\n\n[Pemeriksaan sintaks Python] Blok Python berhasil diparse. "
                        "Ini hanya pemeriksaan sintaks, bukan pemeriksaan keamanan atau pengujian runtime."
                    )
                else:
                    answer += (
                        "\n\n[PERINGATAN SINTAKS PYTHON] Satu atau lebih blok Python memiliki "
                        "kesalahan sintaks. Lihat metadata code_validation untuk detail."
                    )
            return {
                "kind": "answer",
                "answer": answer,
                "source": "ollama_code_skill",
                "skill": "code",
                "capability": capability,
                "route_reason": route_reason,
                "code_validation": validation,
                "read_only": read_only,
            }
        if skill_id == "blender":
            result = await self.blender.respond(prompt, model)
            result.setdefault("route_reason", route_reason)
            return result
        raise KeyError(f"Skill belum memiliki handler terdaftar: {skill_id}")

    async def get_blender_engine(self):
        return await self.blender.get_engine()

    def set_read_only(self, enabled: bool) -> None:
        self.blender.set_read_only(enabled)

    def status(self, *, model_connected: bool) -> list[dict[str, Any]]:
        result = []
        for manifest in self.registry.list_manifests():
            item = manifest.to_dict()
            if manifest.skill_id in {"chat", "code"}:
                item["state"] = "ready" if model_connected else "registered"
            elif manifest.skill_id == "blender":
                blender_status = self.blender.status()
                item["state"] = (
                    "connected" if blender_status["connected"]
                    else "connection_error" if blender_status["last_error"]
                    else "registered_lazy"
                )
                if blender_status["last_error"]:
                    item["last_error"] = blender_status["last_error"]
            result.append(item)
        return result

    async def close(self) -> None:
        await self.blender.close()
