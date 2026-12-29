"""Chat skill manifest."""
from ...core.skills import SkillManifest

SKILL_MANIFEST = SkillManifest(
    skill_id="chat",
    name="Chat",
    description="General conversation, explanation, drafting, and reasoning that does not require a specialist tool.",
    version="1.0.0",
    capabilities=("chat.respond", "chat.explain", "chat.summarize"),
    instruction_file="instructions/SKILL.md",
)
