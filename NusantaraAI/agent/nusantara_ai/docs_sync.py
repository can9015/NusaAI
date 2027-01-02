"""Compatibility facade for the relocated Blender documentation synchronizer."""

from .skills.blender import docs_sync as _implementation

# Preserve imports of public and private helpers used by the existing test suite
# and downstream callers during the staged package relocation.
__all__ = [name for name in dir(_implementation) if not name.startswith("__")]


def __getattr__(name: str):
    try:
        return getattr(_implementation, name)
    except AttributeError as exc:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from exc


def __dir__():
    return sorted(set(globals()) | set(dir(_implementation)))
