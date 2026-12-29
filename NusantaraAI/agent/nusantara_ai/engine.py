"""Compatibility façade; the Blender-specific runtime lives in skills.blender."""

from .skills.blender.runtime import AgentEngine, SYSTEM_PROMPT

__all__ = ["AgentEngine", "SYSTEM_PROMPT"]
