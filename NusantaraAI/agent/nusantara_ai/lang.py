"""Mengenali bahasa pesan (Indonesia atau Inggris), tanpa model."""
from __future__ import annotations

import re

_EN = frozenset("the is are was were what how why when where who which can could should would do does did my your "
                "please and of to for with this that these make show tell explain about from an it i you we not "
                "working between best give".split())
_ID = frozenset("yang apa bagaimana gimana cara saya aku dan atau untuk dengan ini itu di ke dari tidak gak nggak bisa "
                "tolong kenapa mengapa siapa kapan berapa jelaskan buat buatkan ada adalah kamu anda kita mau ingin "
                "dong ya sih lagi sudah belum".split())


def _score(text: str) -> tuple[int, int, list[str]]:
    words = re.findall(r"[a-z']+", str(text or "").split("\n--- File:")[0].lower())
    return sum(w in _EN for w in words), sum(w in _ID for w in words), words


def is_english(message: str, history: list[dict] | None = None) -> bool:
    english, indonesian, words = _score(message)
    if not english and not indonesian and history:
        # pesan tanpa petunjuk ("ok next?") mengikuti pesan pengguna sebelumnya
        previous = [str(h.get("content", "")) for h in history
                    if h.get("role") == "user" and not str(h.get("content", "")).startswith("Instruksi tetap")]
        if previous:
            return is_english(previous[-1])
    if english > indonesian:
        return english >= 2 or (not indonesian and len(words) > 1 and words[0] in {"what", "how", "why", "explain"})
    return False
