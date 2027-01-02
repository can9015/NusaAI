"""Vendor-neutral deterministic skill routing."""
from __future__ import annotations

import re
from dataclasses import dataclass


_ALLOWED_REQUESTS = {"auto", "chat", "code", "blender"}
_CODE_CUES = (
    "buat kode", "buatkan kode", "tuliskan kode", "tulis kode", "generate code",
    "write code", "write a script", "buat script", "buat skrip", "perbaiki kode",
    "debug kode", "debug this code", "review kode", "review code", "refactor kode",
    "implementasikan", "implementasi fungsi", "function python", "class python",
    "program python", "program javascript", "kode python", "kode javascript",
)
_BLENDER_ACTIONS = (
    "buat", "buatkan", "tambahkan", "modelkan", "eksekusi", "jalankan",
    "ubah", "hapus", "pindahkan", "atur", "setel", "tampilkan", "periksa",
    "audit", "baca",
)
_BLENDER_TARGETS = (
    "object", "objek", "scene", "collection", "koleksi", "cube", "mesh",
    "material", "modifier", "kamera", "camera", "render", "file blend",
)
_BLENDER_LIVE_CUES = (
    "saat ini", "sekarang", "live", "pembacaan", "hierarki collection",
    "daftar object", "daftar objek", "object terpilih", "objek terpilih",
    "object aktif", "objek aktif", "detail object", "detail objek",
)


@dataclass(frozen=True, slots=True)
class SkillRoute:
    skill_id: str
    capability: str
    reason: str
    requested_skill: str


class CoreRouter:
    """Routes explicit user choices first, then unambiguous domain requests."""

    def route(self, prompt: str, requested_skill: str = "chat") -> SkillRoute:
        requested = str(requested_skill or "chat").strip().casefold()
        if requested not in _ALLOWED_REQUESTS:
            raise ValueError(
                "Skill pilihan tidak dikenal. Pilihan yang didukung: auto, chat, code, blender."
            )
        text = str(prompt or "").strip()
        if not text:
            raise ValueError("Prompt tidak boleh kosong.")

        # Explicit UI choices take precedence over heuristic routing.
        if requested == "code":
            return SkillRoute("code", "code.assist", "explicit_code_selection", requested)
        if requested == "blender":
            return SkillRoute("blender", "blender.scene.inspect", "explicit_blender_selection", requested)

        if self._is_blender_request(text):
            return SkillRoute("blender", "blender.scene.inspect", "explicit_blender_context", requested)
        if requested == "auto" and self._is_code_request(text):
            return SkillRoute("code", "code.assist", "code_request_detected", requested)
        return SkillRoute("chat", "chat.respond", "general_conversation_default", requested)

    @staticmethod
    def _is_blender_request(prompt: str) -> bool:
        lowered = prompt.casefold()
        if any(token in lowered for token in ("blender mcp", "bpy.", "get_objects_summary", "get_object_detail_summary")):
            return True
        has_blender = "blender" in lowered or "blend file" in lowered
        has_target = any(token in lowered for token in _BLENDER_TARGETS)
        has_live_cue = any(token in lowered for token in _BLENDER_LIVE_CUES)
        has_action = any(re.search(rf"\b{re.escape(token)}\b", lowered) for token in _BLENDER_ACTIONS)
        return has_blender and has_target and (has_live_cue or has_action)

    @staticmethod
    def _is_code_request(prompt: str) -> bool:
        lowered = prompt.casefold()
        if re.search(r"\b(buat|buatkan|tulis|tuliskan|perbaiki|debug)\b.*\b(python|javascript|fungsi|function|kode|script|skrip|sql|html)\b", lowered):
            return True
        if any(cue in lowered for cue in _CODE_CUES):
            return True
        return bool(re.search(r"\.(?:py|js|ts|dart|sql|sh)\b", lowered))
