"""Universal agent orchestration; specialist implementation stays in skills."""
from __future__ import annotations

from typing import Any

from .conversation import ConversationStateStore
from .model import OllamaChatModel
from .router import CoreRouter
from ..config import Settings
from ..skills.manager import SkillManager
from ..skills.blender import project as blender_project


class UniversalAgentCore:
    """Universal chat/code runtime; specialist tools load only when selected."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.settings.ensure_directories()
        self.router = CoreRouter()
        self.skills = SkillManager(self.settings, read_only=self.settings.read_only_default)
        self.model = OllamaChatModel(
            base_url=self.settings.ollama_base_url,
            model=self.settings.model,
            timeout_seconds=self.settings.request_timeout_seconds,
            num_ctx=self.settings.num_ctx,
            num_predict=self.settings.num_predict,
        )
        self.connected = False
        self.read_only = self.settings.read_only_default
        self.conversation_store: ConversationStateStore | None = None
        self.conversation_warning: str | None = None
        try:
            self.conversation_store = ConversationStateStore(
                self.settings.runtime_dir / "conversation_state.sqlite3",
                self.settings.project_id,
            )
        except Exception as exc:
            self.conversation_warning = f"{type(exc).__name__}: {exc}"

    async def connect(self) -> dict[str, Any]:
        if not self.model.connected:
            await self.model.connect()
        self.connected = True
        return self.status()

    async def close(self) -> None:
        await self.skills.close()
        await self.model.close()
        self.connected = False

    async def get_blender_engine(self):
        """Compatibility API for endpoints that explicitly require Blender state."""
        return await self.skills.get_blender_engine()

    def _conversation_history(self, prompt: str) -> list[dict[str, str]]:
        store = self.conversation_store
        if store is None:
            return []
        try:
            return store.build_messages(
                prompt,
                max_messages=10,
                max_chars=min(5200, max(1200, self.settings.max_context_chars // 2)),
            )
        except Exception as exc:
            self.conversation_warning = f"{type(exc).__name__}: {exc}"
            return []

    def _remember(self, prompt: str, answer: str, skill_id: str) -> None:
        store = self.conversation_store
        if store is None:
            return
        try:
            store.append_exchange(prompt, answer, intent=skill_id)
        except Exception as exc:
            self.conversation_warning = f"{type(exc).__name__}: {exc}"

    async def chat(self, prompt: str, *, requested_skill: str = "chat",
                   history: list[dict[str, str]] | None = None) -> dict[str, Any]:
        text = str(prompt or "").strip()
        if not text:
            return {"kind": "error", "answer": "Instruksi kosong."}
        if not self.connected:
            raise RuntimeError("Universal Agent belum terhubung ke model. Panggil connect() terlebih dahulu.")

        if blender_project.matches(text):  # perintah proyek selalu ke skill Blender
            requested_skill = "blender"
        route = self.router.route(text, requested_skill)
        if route.skill_id == "blender":
            history = []
        elif history is None:  # klien lama: pakai riwayat tersimpan
            history = self._conversation_history(text)
        else:  # riwayat milik chat ini saja
            history = [
                {"role": h["role"], "content": h["content"][:2000]}
                for h in history[-6:]
                if h.get("role") in ("user", "assistant") and h.get("content")
            ]
        response = await self.skills.respond(
            route.skill_id,
            self.model,
            text,
            history,
            capability=route.capability,
            route_reason=route.reason,
            read_only=self.read_only,
        )
        answer = response.get("answer")
        if isinstance(answer, str) and route.skill_id != "blender":
            self._remember(text, answer, route.skill_id)
        return response

    def set_read_only(self, enabled: bool) -> None:
        self.read_only = bool(enabled)
        self.skills.set_read_only(self.read_only)

    def status(self) -> dict[str, Any]:
        conversation = (
            self.conversation_store.stats()
            if self.conversation_store is not None
            else {"enabled": False, "warning": self.conversation_warning}
        )
        return {
            "connected": self.connected,
            "model": self.settings.model,
            "project_id": self.settings.project_id,
            "read_only": self.read_only,
            "skills": self.skills.status(model_connected=self.connected),
            "integrations": {
                "ollama": self.model.status(),
                "blender": self.skills.blender.status(),
            },
            "conversation": conversation,
            "conversation_warning": self.conversation_warning,
        }
