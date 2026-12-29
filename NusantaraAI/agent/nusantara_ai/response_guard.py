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


TRAILING_LIST_MARKER_RE = re.compile(r"(?:^|\\n)\\s*(?:[-*]|\\d+[.)])\\s*$")


def is_obviously_incomplete(answer: str) -> bool:
    """Detect a visibly unfinished final Markdown list marker."""
    return bool(answer.strip()) and TRAILING_LIST_MARKER_RE.search(answer.rstrip()) is not None


def remove_trailing_incomplete_marker(answer: str) -> str:
    """Remove only a dangling final list marker before requesting continuation."""
    return TRAILING_LIST_MARKER_RE.sub("", answer.rstrip()).rstrip()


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
