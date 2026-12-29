"""Code skill manifest."""
from ...core.skills import SkillManifest

SKILL_MANIFEST = SkillManifest(
    skill_id="code",
    name="Code",
    description="Explain, write, review, debug, and refactor code without executing generated code.",
    version="1.0.0",
    capabilities=("code.explain", "code.generate", "code.review", "code.debug", "code.refactor"),
    instruction_file="instructions/SKILL.md",
)
