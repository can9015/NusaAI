"""Konteks tambahan (memori dan sumber web) untuk satu permintaan, berlaku bagi semua skill."""
from __future__ import annotations

from contextvars import ContextVar

extra_context: ContextVar[str] = ContextVar("nusa_extra_context", default="")


def fit(messages: list[dict], num_ctx: int, num_predict: int) -> list[dict]:
    """Jaga prompt tetap muat: buang riwayat terlama, lalu pendekkan konteks tambahan.

    Perkiraan kasar 3 karakter per token. Instruksi sistem, instruksi pengguna, dan
    pertanyaan terakhir tidak pernah dipotong.
    """
    budget = max(num_ctx - num_predict - 200, num_ctx // 3) * 3
    result = [dict(m) for m in messages]

    def size() -> int:
        return sum(len(str(m.get("content", ""))) for m in result)

    index = 0
    while size() > budget and index < len(result) - 1:
        message = result[index]
        if message.get("role") != "system" and not str(message.get("content", "")).startswith("Instruksi tetap"):
            del result[index]
        else:
            index += 1
    extra = extra_context.get()
    for message in result[:-1]:
        over = size() - budget
        if over > 0 and extra and message.get("content") == extra:
            message["content"] = extra[:max(len(extra) - over, 0)]
    return result


def with_context(messages: list[dict]) -> list[dict]:
    """Menyisipkan konteks sebagai pesan system tepat sebelum pertanyaan terakhir."""
    text = extra_context.get()
    if not text or not messages:
        return messages
    return [*messages[:-1], {"role": "system", "content": text}, messages[-1]]
