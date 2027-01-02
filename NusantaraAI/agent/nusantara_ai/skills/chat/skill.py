"""General-purpose conversational skill."""
from __future__ import annotations

from pathlib import Path
from typing import Any


_INSTRUCTIONS = Path(__file__).with_name("instructions") / "SKILL.md"


class ChatSkill:
    skill_id = "chat"

    def system_prompt(self) -> str:
        return _INSTRUCTIONS.read_text(encoding="utf-8").strip()

    async def respond(
        self,
        model: Any,
        prompt: str,
        history: list[dict[str, str]],
    ) -> str:
        messages = [{"role": "system", "content": self.system_prompt()}]
        messages.extend(history)
        messages.append({"role": "user", "content": prompt})
        return await model.chat(messages)
