"""Blender skill package.

The Blender-specific runtime, MCP adapter, intent router, and response guard
live here. Remaining planner, retrieval, knowledge, execution, and verification
modules are being relocated in small compatibility-preserving steps.
"""

from .manifest import SKILL_MANIFEST

__all__ = ["SKILL_MANIFEST"]
