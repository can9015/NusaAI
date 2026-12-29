"""Blender integration skill.

The existing Blender MCP runtime remains the production implementation during
its staged relocation. Import concrete tools from their compatibility modules
until each subsystem has moved behind this skill boundary.
"""

from .manifest import SKILL_MANIFEST

__all__ = ["SKILL_MANIFEST"]
