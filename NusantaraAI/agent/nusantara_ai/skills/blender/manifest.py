"""Declarative manifest for the existing Blender skill."""
from __future__ import annotations

from ...core.skills import SkillManifest


SKILL_MANIFEST = SkillManifest(
    skill_id="blender",
    name="Blender 3D",
    description=(
        "Inspect scene facts through Blender MCP, search local Blender references, "
        "prepare approved modeling plans, execute allow-listed operations, and verify results."
    ),
    version="1.0.0",
    capabilities=(
        "blender.scene.inspect",
        "blender.object.detail",
        "blender.collection.inspect",
        "blender.knowledge.search",
        "blender.model.plan",
        "blender.model.execute.create_box",
        "blender.model.execute.create_road_strip",
        "blender.model.verify",
    ),
    instruction_file="instructions/SKILL.md",
)
