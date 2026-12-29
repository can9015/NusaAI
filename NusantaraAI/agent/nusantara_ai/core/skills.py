"""Vendor-neutral skill contracts and a deterministic in-process registry.

The registry stores declarative manifests only. It never imports, evaluates, or
executes Python supplied by a skill package.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Iterable


_SKILL_ID = re.compile(r"^[a-z][a-z0-9_]{1,63}$")
_CAPABILITY = re.compile(r"^[a-z][a-z0-9_.-]{1,127}$")


class SkillRegistryError(ValueError):
    """Base error for invalid or ambiguous skill registry operations."""


class DuplicateSkillError(SkillRegistryError):
    """Raised when a skill ID is registered more than once."""


class SkillNotFoundError(SkillRegistryError, KeyError):
    """Raised when a requested skill ID is not registered."""


@dataclass(frozen=True, slots=True)
class SkillManifest:
    """Small, serializable description of a skill and its declared scope."""

    skill_id: str
    name: str
    description: str
    version: str
    capabilities: tuple[str, ...]
    instruction_file: str | None = None
    enabled: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.skill_id, str) or not _SKILL_ID.fullmatch(self.skill_id):
            raise SkillRegistryError("skill_id harus berupa identifier lowercase yang valid.")
        for field_name in ("name", "description", "version"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise SkillRegistryError(f"{field_name} wajib berupa teks tidak kosong.")
        if not isinstance(self.enabled, bool):
            raise SkillRegistryError("enabled harus berupa boolean.")
        capabilities = tuple(self.capabilities)
        if not capabilities:
            raise SkillRegistryError("Setiap skill harus mendeklarasikan minimal satu capability.")
        if len(set(capabilities)) != len(capabilities):
            raise SkillRegistryError("Daftar capability tidak boleh berisi duplikat.")
        if any(not isinstance(item, str) or not _CAPABILITY.fullmatch(item) for item in capabilities):
            raise SkillRegistryError("Capability harus berupa identifier lowercase yang valid.")
        object.__setattr__(self, "capabilities", capabilities)
        if self.instruction_file is not None:
            path = PurePosixPath(self.instruction_file)
            if path.is_absolute() or ".." in path.parts or not self.instruction_file.strip():
                raise SkillRegistryError("instruction_file harus berupa path relatif tanpa traversal.")

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.skill_id,
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "capabilities": list(self.capabilities),
            "instruction_file": self.instruction_file,
            "enabled": self.enabled,
            "state": "registered",
        }


class SkillRegistry:
    """In-memory registry; registration order is retained for stable UI output."""

    def __init__(self, manifests: Iterable[SkillManifest] = ()) -> None:
        self._manifests: dict[str, SkillManifest] = {}
        for manifest in manifests:
            self.register(manifest)

    def register(self, manifest: SkillManifest, *, replace: bool = False) -> None:
        if not isinstance(manifest, SkillManifest):
            raise TypeError("SkillRegistry hanya menerima SkillManifest yang tervalidasi.")
        if manifest.skill_id in self._manifests and not replace:
            raise DuplicateSkillError(f"Skill sudah terdaftar: {manifest.skill_id}")
        self._manifests[manifest.skill_id] = manifest

    def get(self, skill_id: str) -> SkillManifest:
        try:
            return self._manifests[skill_id]
        except KeyError as exc:
            raise SkillNotFoundError(f"Skill tidak ditemukan: {skill_id}") from exc

    def find_capability(self, capability: str) -> tuple[SkillManifest, ...]:
        return tuple(
            manifest
            for manifest in self._manifests.values()
            if manifest.enabled and manifest.supports(capability)
        )

    def list_manifests(self) -> tuple[SkillManifest, ...]:
        return tuple(self._manifests.values())

    def to_list(self) -> list[dict[str, object]]:
        return [manifest.to_dict() for manifest in self._manifests.values()]
