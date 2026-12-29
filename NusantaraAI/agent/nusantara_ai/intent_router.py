from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class Intent(str, Enum):
    DISCUSSION = "discussion"
    RESEARCH = "research"
    ANALYSIS = "analysis"
    PLANNING = "planning"
    EXECUTION = "execution"


@dataclass(frozen=True)
class IntentDecision:
    intent: Intent
    reason: str
    structured_model_request: bool = False


_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


def _tokens(value: str) -> list[str]:
    return _TOKEN_RE.findall(value.casefold())


def has_phrase(value: str, phrase: str) -> bool:
    """Match complete words/phrases, never arbitrary substrings."""
    words = _tokens(phrase)
    haystack = _tokens(value)
    if not words or len(words) > len(haystack):
        return False
    width = len(words)
    return any(haystack[index:index + width] == words for index in range(len(haystack) - width + 1))


def has_any_phrase(value: str, phrases: tuple[str, ...] | list[str]) -> bool:
    return any(has_phrase(value, phrase) for phrase in phrases)


DISCUSSION_CUES = (
    "jelaskan", "jelaskanlah", "terangkan", "bahas", "diskusikan",
    "apa itu", "apa maksud", "apa perbedaan", "bagaimana", "mengapa",
    "kenapa", "contoh", "konsep", "definisi", "teori",
)
RESEARCH_CUES = (
    "cari referensi", "cari sumber", "cari di web", "cari di internet",
    "telusuri", "riset", "penelitian", "referensi online", "sumber online",
    "dokumentasi resmi", "search the web", "web search", "look up",
)
ANALYSIS_CUES = (
    "analisis", "analisa", "audit", "evaluasi", "bandingkan",
    "periksa", "tinjau", "diagnosis", "identifikasi masalah",
)
PLANNING_CUES = (
    "buat rencana", "buatkan rencana", "susun rencana", "susun tahapan",
    "rencanakan", "perencanaan", "rancangan", "rancang", "plan",
)
EXECUTION_CUES = (
    "eksekusi", "execute", "jalankan plan", "run plan",
    "terapkan plan", "laksanakan plan",
)
MODELING_ACTIONS = (
    "buat", "buatkan", "buatlah", "bangun", "tambahkan",
    "modelkan", "generate", "create", "build",
)
SUPPORTED_MODEL_ASSETS = (
    "jalan", "jalur", "road", "path", "kotak", "box",
    "kubus", "cube", "balok", "blokout", "blockout",
)
UNSUPPORTED_MODEL_ASSETS = {
    "rumah": ("rumah", "house", "perumahan"),
    "desa/lingkungan kompleks": ("desa", "village", "environment", "lingkungan"),
    "bangunan detail": ("bangunan", "building", "gedung"),
    "vegetasi": ("pohon", "pepohonan", "tree", "vegetation", "rumput", "grass", "semak"),
    "terrain": ("terrain", "landscape", "tanah", "bukit", "gunung"),
    "material/shader": ("material", "shader", "tekstur", "texture"),
    "UV": ("uv mapping", "unwrap", "uv"),
    "rigging/animasi": ("rigging", "armature", "animasi", "animation"),
    "geometry nodes": ("geometry nodes", "node geometry"),
}
LIVE_FACT_CUES = (
    "scene saat ini", "scene sekarang", "audit scene", "kondisi scene",
    "object apa", "objek apa", "berapa object", "berapa objek",
    "object aktif", "objek aktif", "object terpilih", "objek terpilih",
    "selected object", "active object", "dimensi object", "dimensi objek",
    "ukuran object", "ukuran objek", "posisi object", "posisi objek",
    "collection object", "collection objek", "material object", "material objek",
    "file blend saat ini", "apakah file tersimpan", "nama file blender",
    "transformasi object", "transformasi objek",
)
LIVE_FACT_TERMS = (
    "dimensi", "ukuran", "posisi", "transformasi", "collection",
    "koleksi", "terpilih", "selected", "aktif", "active",
)


def unsupported_modeling_assets(prompt: str) -> list[str]:
    return [
        label
        for label, aliases in UNSUPPORTED_MODEL_ASSETS.items()
        if has_any_phrase(prompt, aliases)
    ]


def is_structured_modeling_request(prompt: str) -> bool:
    return (
        has_any_phrase(prompt, MODELING_ACTIONS)
        and (
            has_any_phrase(prompt, SUPPORTED_MODEL_ASSETS)
            or bool(unsupported_modeling_assets(prompt))
        )
    )


def classify_intent(prompt: str) -> IntentDecision:
    """Conservative lexical router; ambiguous prompts remain discussion.

    Planning a model is not execution. Actual Blender mutations stay behind
    the explicit /execute command, read-only gate, and confirmation flow.
    """
    # Research requests are distinct from merely explaining a concept.
    if has_any_phrase(prompt, RESEARCH_CUES):
        return IntentDecision(Intent.RESEARCH, "explicit_research_language")

    # Explanatory wording wins over incidental action or execution words.
    # "Jelaskan cara eksekusi plan" is discussion, not permission to execute.
    if has_any_phrase(prompt, DISCUSSION_CUES):
        return IntentDecision(Intent.DISCUSSION, "explicit_explanation_or_discussion")

    if has_any_phrase(prompt, ANALYSIS_CUES):
        return IntentDecision(Intent.ANALYSIS, "explicit_analysis_language")

    if has_any_phrase(prompt, EXECUTION_CUES):
        return IntentDecision(Intent.EXECUTION, "explicit_execution_language")

    if has_any_phrase(prompt, PLANNING_CUES):
        return IntentDecision(Intent.PLANNING, "explicit_planning_language")

    if is_structured_modeling_request(prompt):
        return IntentDecision(
            Intent.PLANNING,
            "direct_modeling_request_requires_reviewable_plan",
            structured_model_request=True,
        )

    return IntentDecision(Intent.DISCUSSION, "safe_default_for_ambiguous_prompt")


def needs_live_facts(prompt: str, decision: IntentDecision | None = None) -> bool:
    resolved = decision or classify_intent(prompt)
    if resolved.structured_model_request:
        return True
    if has_any_phrase(prompt, LIVE_FACT_CUES):
        return True
    # Explanations about Blender concepts should not trigger live scene reads.
    # A direct property query such as "dimensi Cube" still requests live data.
    if resolved.intent is Intent.DISCUSSION and has_any_phrase(prompt, DISCUSSION_CUES):
        return False
    return has_any_phrase(prompt, LIVE_FACT_TERMS)


def needs_knowledge_retrieval(prompt: str, intent: Intent) -> bool:
    if intent in {Intent.RESEARCH, Intent.ANALYSIS, Intent.PLANNING}:
        return True
    # Technical Blender discussions may benefit from local documentation.
    return has_any_phrase(prompt, (
        "blender api", "python api", "bpy", "mesh", "vertex", "vertices",
        "edge", "face", "collection", "modifier", "material", "shader",
        "texture", "uv", "lighting", "render", "animation", "armature",
        "geometry nodes", "camera", "object datablock",
    ))


def intent_instruction(intent: Intent) -> str:
    instructions = {
        Intent.DISCUSSION: (
            "MODE DISKUSI: jawab konseptual dan dialogis. Jangan membuat plan eksekusi "
            "atau menganggap pengguna meminta perubahan Blender kecuali permintaannya eksplisit."
        ),
        Intent.RESEARCH: (
            "MODE RISET: bedakan fakta terdokumentasi, ringkasan sumber lokal, dan hal yang belum diketahui. "
            "Versi ini belum memiliki konektor pencarian web langsung; jangan mengaku telah membuka internet. "
            "Gunakan referensi Knowledge Brain lokal bila tersedia dan sebutkan keterbatasannya."
        ),
        Intent.ANALYSIS: (
            "MODE ANALISIS: uraikan temuan, bukti, asumsi, alternatif, risiko, dan tingkat kepastian. "
            "Jangan mengubah scene atau mengeluarkan perintah eksekusi."
        ),
        Intent.PLANNING: (
            "MODE PERENCANAAN: susun tujuan, batasan, prasyarat, urutan tahapan, dependensi, "
            "risiko, kebutuhan referensi, dan kriteria verifikasi. Ini rencana konseptual, bukan izin eksekusi."
        ),
        Intent.EXECUTION: (
            "MODE EKSEKUSI: jangan jalankan Blender dari chat biasa. Eksekusi hanya melalui "
            "perintah CLI /execute PLAN_ID setelah READ-ONLY dinonaktifkan dan pengguna mengetik YA."
        ),
    }
    return instructions[intent]
