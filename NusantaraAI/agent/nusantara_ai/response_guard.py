from __future__ import annotations

import re


CODE_NEGATION_CUES = (
    "jangan kode",
    "jangan berikan kode",
    "jangan buat kode",
    "tanpa kode",
    "tidak perlu kode",
    "tidak usah kode",
    "bukan kode",
)

CODE_REQUEST_CUES = (
    "contoh kode",
    "tuliskan kode",
    "buat kode",
    "kode python",
    "script python",
    "skrip python",
    "contoh script",
    "contoh skrip",
    "implementasi python",
    "implementasikan dengan python",
    "bpy code",
)

PYTHON_BLOCK_RE = re.compile(
    r"```(?:python|py)\s*\n.*?```",
    flags=re.IGNORECASE | re.DOTALL,
)


TRAILING_LIST_MARKER_RE = re.compile(r"(?:^|\n)\s*(?:[-*]|\d+[.)])\s*$")
TRAILING_CLAUSE_RE = re.compile(
    r"\b(?:yang|dan|atau|dengan|untuk|karena|seperti|menjadi|adalah|"
    r"berupa|menggunakan|melalui|terdiri|termasuk|akan|dapat|bisa|serta|"
    r"pada|dalam|sebagai|guna|agar|template)\s*$",
    re.IGNORECASE,
)


def is_obviously_incomplete(answer: str) -> bool:
    """Detect clearly unfinished Markdown markers and common dangling clauses."""
    value = answer.rstrip()
    if not value:
        return False
    if TRAILING_LIST_MARKER_RE.search(value):
        return True
    last_line = value.splitlines()[-1].strip()
    if not last_line:
        return False
    # Closed code blocks and Markdown table rows are valid structural endings.
    if last_line.endswith("```") or last_line.endswith("|"):
        return False
    # A heading cannot be the final content of a completed answer.
    if re.match(r"^#{1,6}\s+.+$", last_line):
        return True
    # A normal prose/list line without terminal punctuation may be cut off.
    if not re.search(r"[.!?…:;)]$", last_line):
        return bool(TRAILING_CLAUSE_RE.search(last_line)) or len(last_line) < 50
    return False


UNVERIFIED_SCENE_STATE_PATTERNS = (
    re.compile(
        r"(?im)^.*\bscene\b.{0,80}\b(?:memiliki|berisi|memuat|terdapat)\b"
        r".{0,100}\b(?:object|objek|cube|camera|light|collection|material)\b.*$"
    ),
    re.compile(
        r"(?im)^.*\b(?:object|objek|cube|camera|light|collection|material)\b"
        r".{0,80}\b(?:pada|di|dalam)\s+scene\b.*$"
    ),
)


def strip_unverified_scene_state_claims(
    answer: str, *, live_facts_read: bool
) -> tuple[str, int]:
    """Remove explicit assertions about live scene contents when no MCP facts were read."""
    if live_facts_read:
        return answer, 0
    cleaned = answer
    removed = 0
    for pattern in UNVERIFIED_SCENE_STATE_PATTERNS:
        cleaned, count = pattern.subn(
            "[Klaim kondisi scene dihilangkan: Live Facts tidak dibaca pada giliran ini.]",
            cleaned,
        )
        removed += count
    return cleaned, removed


def remove_trailing_incomplete_marker(answer: str) -> str:
    """Remove only a dangling final list marker before requesting continuation."""
    return TRAILING_LIST_MARKER_RE.sub("", answer.rstrip()).rstrip()


COLLECTION_LINK_PSEUDONYMS = (
    (
        re.compile(r"\bCollection\s*Objects\s*\.\s*link\s*\(\s*\)", re.IGNORECASE),
        "`collection.objects.link(object)`",
    ),
    (
        re.compile(r"\bCollection\s*\.\s*children\s*\.\s*link\s*\(\s*\)", re.IGNORECASE),
        "`collection.children.link(child_collection)`",
    ),
)


def normalize_known_api_pseudonyms(answer: str) -> tuple[str, int]:
    """Correct only the two known malformed Collection link labels."""
    cleaned = answer
    replaced = 0
    for pattern, canonical in COLLECTION_LINK_PSEUDONYMS:
        cleaned, count = pattern.subn(canonical, cleaned)
        replaced += count
    return cleaned, replaced


def strip_unrequested_python_blocks(prompt: str, answer: str) -> tuple[str, int]:
    """Remove Python examples unless the user explicitly asked for code.

    This is a presentation guard, not a code/API validator. Requested code still
    passes through the separate static Evidence Validator.
    """
    blocks = PYTHON_BLOCK_RE.findall(answer)
    if not blocks:
        return answer, 0
    lowered = prompt.casefold()
    has_negative_request = any(cue in lowered for cue in CODE_NEGATION_CUES)
    has_positive_request = any(cue in lowered for cue in CODE_REQUEST_CUES)
    if has_positive_request and not has_negative_request:
        return answer, 0

    cleaned, count = PYTHON_BLOCK_RE.subn(
        "[Contoh Python dihilangkan: pengguna belum meminta kode; API dan tipe data perlu diverifikasi sebelum diberikan.]",
        answer,
    )
    return cleaned, count
