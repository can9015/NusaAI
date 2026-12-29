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
    "object yang ada", "objek yang ada", "sebutkan object", "sebutkan objek",
    "daftar object", "daftar objek", "object di scene", "objek di scene",
    "isi scene", "tipe masing-masing object", "tipe masing masing object",
    "jenis masing-masing object", "jenis masing masing object",
    "jumlah keseluruhan object", "jumlah keseluruhan objek",
    "hasil pembacaan blender mcp", "mcp bukan snapshot",
    "hierarki collection pada scene", "struktur collection pada scene",
    "daftar collection pada scene", "collection yang ada di scene",
    "collection di scene", "collection saat ini", "object dalam collection",
    "objek dalam collection", "anggota collection", "isi collection",
    "collection dari object", "collection dari objek",
    "detail object", "detail objek", "rincian object", "rincian objek",
)
LIVE_FACT_TERMS = (
    "dimensi", "ukuran", "posisi", "transformasi", "collection",
    "koleksi", "terpilih", "selected", "aktif", "active",
    "detail", "rincian", "properti", "material", "modifier",
    "mesh", "topologi", "vertex", "polygon", "parent",
    "visibility", "visible",
)

LIVE_INSPECTION_CUES = (
    "tampilkan hierarki collection",
    "hierarki collection yang ada",
    "struktur collection yang ada di scene",
    "object apa saja yang berada di collection",
    "objek apa saja yang berada di collection",
    "object apa saja di collection",
    "objek apa saja di collection",
    "anggota collection",
    "tampilkan dimensi",
    "tampilkan lokasi",
    "tampilkan rotasi",
    "tampilkan sudut rotasi",
    "tampilkan rotation",
    "tampilkan skala",
    "tampilkan scale",
    "tampilkan transformasi",
    "tampilkan properti",
    "tampilkan ukuran",
    "tampilkan material",
    "tampilkan modifier",
    "berdasarkan pembacaan live blender mcp saat ini",
    "berdasarkan pembacaan blender mcp saat ini",
    "berdasarkan data live blender mcp",
    "berasal dari blender mcp",
    "mcp saat ini atau snapshot",
    "snapshot historis",
)


def unsupported_modeling_assets(prompt: str) -> list[str]:
    return [
        label
        for label, aliases in UNSUPPORTED_MODEL_ASSETS.items()
        if has_any_phrase(prompt, aliases)
    ]


def is_task_memory_query(prompt: str) -> bool:
    """Recognize questions about saved tasks so task titles are not treated as modeling commands."""
    if not has_any_phrase(prompt, ("task", "tugas")):
        return False
    lookup_cues = (
        "status", "tersimpan", "aktif", "belum selesai", "planned",
        "in progress", "blocked", "riwayat", "detail", "rincian",
        "daftar", "judul", "lihat",
    )
    return has_any_phrase(prompt, lookup_cues)


def is_structured_modeling_request(prompt: str) -> bool:
    # A saved-task lookup may quote an imperative task title (e.g. "Tambahkan
    # jalur akses"). The title is data being queried, not a new modeling order.
    if is_task_memory_query(prompt):
        return False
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

    # Explicit requests to inspect current Blender scene data are analysis,
    # not generic discussion. Keep this cue set narrow so conceptual questions
    # about Collection/materials remain in discussion mode.
    if has_any_phrase(prompt, LIVE_INSPECTION_CUES):
        return IntentDecision(Intent.ANALYSIS, "live_scene_inspection")

    # Explanatory wording wins over incidental action or execution words.
    # "Jelaskan cara eksekusi plan" is discussion, not permission to execute.
    if has_any_phrase(prompt, DISCUSSION_CUES):
        return IntentDecision(Intent.DISCUSSION, "explicit_explanation_or_discussion")

    # Task status/title references are memory lookups, never instructions to
    # create the model described by the saved task title.
    if is_task_memory_query(prompt):
        return IntentDecision(Intent.DISCUSSION, "saved_task_lookup")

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
    # Every prompt explicitly classified as a live scene inspection must run
    # the Blender MCP preflight. Keep this tied to the router reason rather
    # than relying on a second, potentially incomplete keyword list.
    if resolved.reason == "live_scene_inspection":
        return True
    if has_any_phrase(prompt, LIVE_FACT_CUES):
        return True
    # Explanations about Blender concepts should not trigger live scene reads.
    # A direct property query such as "dimensi Cube" still requests live data.
    if resolved.intent is Intent.DISCUSSION and has_any_phrase(prompt, DISCUSSION_CUES):
        return False
    return has_any_phrase(prompt, LIVE_FACT_TERMS)


_API_SYMBOL_PATTERN = re.compile(
    r"\b(?:bpy(?:\.[a-z_][a-z0-9_]*){1,}|"
    r"collection(?:children|objects)\.link|"
    r"collection\.(?:children|objects)\.link)\b",
    re.IGNORECASE,
)

TECHNICAL_KNOWLEDGE_TERMS = (
    "geometry nodes", "principled bsdf", "shader node tree",
    "mesh vertices", "mesh topology", "uv unwrap", "bmesh",
    "modifier stack", "node editor", "eevee", "cycles",
)

RESEARCH_FOLLOW_UP_CUES = (
    "tentang", "mengenai", "keduanya", "kedua api", "fungsi keduanya",
    "bandingkan fungsi", "kapan digunakan", "yang tadi", "tersebut",
    "lebih detail", "lebih lanjut", "lanjutkan",
)


def needs_knowledge_retrieval(prompt: str, intent: Intent) -> bool:
    # Broad scene-design terms such as collection, terrain, road, or buildings
    # are not enough to trigger random API pages. Require an API symbol or a
    # specific technical concept.
    if _API_SYMBOL_PATTERN.search(prompt):
        return True
    return has_any_phrase(prompt, TECHNICAL_KNOWLEDGE_TERMS)


def is_research_followup(prompt: str) -> bool:
    """Recognize short elliptical follow-ups that continue a research thread."""
    words = _tokens(prompt)
    return bool(words) and len(words) <= 18 and has_any_phrase(prompt, RESEARCH_FOLLOW_UP_CUES)


PROJECT_MEMORY_CUES = (
    "ai_test_foundation", "foundation", "jalur akses", "task aktif",
    "task tersimpan", "task project", "project memory", "memori proyek",
    "keputusan proyek", "snapshot historis", "checkpoint", "plan_id",
    "rencana tersimpan", "status task", "status plan",
)


def needs_project_memory_context(prompt: str, decision: IntentDecision | None = None) -> bool:
    resolved = decision or classify_intent(prompt)
    if resolved.structured_model_request:
        return True
    return has_any_phrase(prompt, PROJECT_MEMORY_CUES)


def intent_instruction(intent: Intent) -> str:
    instructions = {
        Intent.DISCUSSION: (
            "MODE DISKUSI: jawab konseptual dan dialogis. Jangan membuat plan eksekusi "
            "atau menganggap pengguna meminta perubahan Blender kecuali permintaannya eksplisit. "
            "Jangan menyisipkan kode Python/API kecuali pengguna meminta kode atau contoh implementasi. "
            "Jangan menambahkan referensi Knowledge Base yang hanya kebetulan cocok pada satu kata."
        ),
        Intent.RESEARCH: (
            "MODE RISET: bedakan fakta terdokumentasi, ringkasan sumber lokal, dan hal yang belum diketahui. "
            "Versi ini tidak memiliki konektor pencarian web langsung. Jangan mengaku telah membuka internet, "
            "membaca halaman online, atau memverifikasi informasi terkini. Knowledge Brain adalah korpus lokal "
            "dan hanya boleh dipakai bila judul serta isi sumber benar-benar relevan dengan pertanyaan."
        ),
        Intent.ANALYSIS: (
            "MODE ANALISIS: pisahkan FAKTA TERAMATI, INFORMASI YANG BELUM TERSEDIA, PENALARAN, "
            "RISIKO, dan REKOMENDASI. Jangan mengubah scene atau mengeluarkan perintah eksekusi. "
            "Jangan mengarang durasi, dimensi, koordinat, dependensi, properti object, atau prasyarat. "
            "Jangan mengubah catatan snapshot historis menjadi fakta scene aktif. "
            "Jangan membuat contoh kode kecuali diminta."
        ),
        Intent.PLANNING: (
            "MODE PERENCANAAN: susun tujuan, ruang lingkup, batasan, prasyarat TERKONFIRMASI, "
            "hal yang belum diketahui, urutan tahapan, dependensi yang memiliki dasar, risiko, kebutuhan "
            "referensi, dan kriteria verifikasi. Setiap asumsi harus diberi label ASUMSI dan tidak boleh "
            "ditulis sebagai fakta atau prasyarat. Jangan membuat estimasi waktu kecuali diminta dan memiliki "
            "dasar yang dapat dijelaskan. Jangan menganggap object di snapshot historis wajib ada pada scene "
            "sekarang. Keputusan preservation berarti jangan mengubah object tersebut bila ditemukan; itu "
            "bukan bukti bahwa object masih ada atau syarat agar project bisa berjalan. "
            "Ini rencana konseptual, bukan izin eksekusi. Jangan buat kode kecuali diminta."
        ),
        Intent.EXECUTION: (
            "MODE EKSEKUSI: jangan jalankan Blender dari chat biasa. Eksekusi hanya melalui "
            "perintah CLI /execute PLAN_ID setelah READ-ONLY dinonaktifkan dan pengguna mengetik YA."
        ),
    }
    return instructions[intent]
