"""Compatibility facade for Blender local knowledge base after package relocation."""

from nusantara_ai.skills.blender.knowledge import knowledge_brain as _implementation

__all__ = [name for name in dir(_implementation) if not name.startswith("__")]


def __getattr__(name: str):
    try:
        return getattr(_implementation, name)
    except AttributeError as exc:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from exc


def __dir__():
    return sorted(set(globals()) | set(dir(_implementation)))
