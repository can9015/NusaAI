"""Konteks tambahan (memori dan sumber web) untuk satu permintaan, berlaku bagi semua skill."""
from __future__ import annotations

from contextvars import ContextVar

extra_context: ContextVar[str] = ContextVar("nusa_extra_context", default="")


def with_context(messages: list[dict]) -> list[dict]:
    """Menyisipkan konteks sebagai pesan system tepat sebelum pertanyaan terakhir."""
    text = extra_context.get()
    if not text or not messages:
        return messages
    return [*messages[:-1], {"role": "system", "content": text}, messages[-1]]
