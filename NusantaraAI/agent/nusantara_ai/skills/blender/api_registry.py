from __future__ import annotations

from typing import Any

from .knowledge.api_reference_catalog import API_ENTRIES, answer_verified_api_query

CATALOG_VERSION = "5.3"
from .knowledge.knowledge_brain import KnowledgeBase


class APISymbolRegistry:
    """Version-aware exact symbol registry backed by the official API catalog."""

    def __init__(self, blender_version: str = "5.3", knowledge: KnowledgeBase | None = None):
        self.blender_version = blender_version
        self.knowledge = knowledge

    def symbols(self) -> list[dict[str, Any]]:
        result = []
        for symbol, entry in API_ENTRIES.items():
            result.append({
                "symbol": symbol,
                "signature": entry["signature"],
                "page": entry["page"],
                "url": entry["url"],
                "version": CATALOG_VERSION,
                "requested_version": self.blender_version,
                "version_match": self.blender_version == CATALOG_VERSION,
                "verified_level": "curated_official_reference" if self.blender_version == CATALOG_VERSION else "version_mismatch_not_verified",
                "summary": entry["summary"],
            })
        return result

    def get(self, symbol: str) -> dict[str, Any] | None:
        entry = API_ENTRIES.get(symbol)
        if not entry:
            return None
        return {"symbol": symbol, **entry, "version": CATALOG_VERSION, "requested_version": self.blender_version, "version_match": self.blender_version == CATALOG_VERSION}

    def answer(self, query: str) -> str | None:
        # Never label a Blender 5.3 signature as current for another major/minor.
        if self.blender_version != CATALOG_VERSION:
            return None
        return answer_verified_api_query(query, self.knowledge)

    def check_page_coverage(self) -> dict[str, Any]:
        if self.blender_version != CATALOG_VERSION:
            return {
                "required": len(API_ENTRIES),
                "indexed": 0,
                "verified_signatures": 0,
                "checks": {},
                "catalog_version": CATALOG_VERSION,
                "requested_version": self.blender_version,
                "note": "Catalog API statis hanya diverifikasi untuk Blender 5.3; jangan gunakan signature ini untuk versi lain tanpa pembaruan dan tes.",
            }
        if self.knowledge is None:
            return {"required": len(API_ENTRIES), "indexed": 0, "verified_signatures": 0, "checks": {}, "catalog_version": CATALOG_VERSION, "requested_version": self.blender_version, "note": "Knowledge database belum tersambung."}
        result = self.knowledge.api_reference_coverage(version=f"Blender {self.blender_version}")
        result["catalog_version"] = CATALOG_VERSION
        result["requested_version"] = self.blender_version
        return result
