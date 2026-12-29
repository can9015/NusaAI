from __future__ import annotations

import hashlib
import os
import re
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


_STOPWORDS = {
    "yang", "dan", "atau", "untuk", "dari", "pada", "dengan", "ini", "itu",
    "saya", "kita", "kamu", "tolong", "bisa", "buat", "buatkan", "jelaskan",
    "bagaimana", "apa", "apakah", "saat", "tadi", "tersebut", "di", "ke",
    "dalam", "agar", "jadi", "lebih", "sudah", "belum", "dapat", "harus",
}
_NON_REQUIREMENT_PREFIX = re.compile(
    r"^(?:(?:tolong|mohon|coba)\\s+)*(?:apa|apakah|mengapa|kenapa|bagaimana|"
    r"jelaskan|terangkan|uraikan|diskusi(?:kan)?|bahas|tampilkan|tunjukkan|"
    r"perlihatkan|cari|temukan|identifikasi|audit|periksa|cek|baca|laporkan)\\b",
    re.IGNORECASE,
)
_REQUIREMENT_CUES = re.compile(
    r"\b(?:jangan|tidak boleh|pertahankan|tetap|wajib|harus|gunakan|pakai|"
    r"berukuran|ukuran|dimensi|lebar|tinggi|panjang|diameter|radius|jumlah|lantai|"
    r"warna|material|posisi|lokasi|sebelah|di kiri|di kanan|di depan|di belakang|"
    r"di tengah|berjarak|jarak)\b",
    re.IGNORECASE,
)


def _tokens(value: str) -> set[str]:
    return {
        token for token in re.findall(r"[a-z0-9_]+", value.casefold())
        if len(token) >= 3 and token not in _STOPWORDS
    }


class ConversationStateStore:
    """Project-scoped persistent chat history, separate from Memory Brain.

    User requirement candidates are stored as verbatim quotations. They are
    never promoted to verified facts about the active Blender scene.
    """

    def __init__(
        self,
        path: str | Path,
        project_id: str,
        conversation_id: str | None = None,
    ) -> None:
        self.path = Path(path).expanduser().resolve()
        self.project_id = str(project_id).strip()
        self._base_conversation_id = (
            conversation_id or os.getenv("NUSA_CONVERSATION_ID") or "default"
        ).strip()
        self.conversation_id = self._base_conversation_id
        if not self.project_id or not self.conversation_id:
            raise ValueError("project_id dan conversation_id wajib diisi.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._initialize()

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _initialize(self) -> None:
        with self._lock:
            existed = self.path.exists() and self.path.stat().st_size > 0
            with self._db() as conn:
                if existed:
                    row = conn.execute("PRAGMA integrity_check").fetchone()
                    if not row or str(row[0]).casefold() != "ok":
                        raise RuntimeError(
                            "Conversation database gagal integrity_check; file tidak ditimpa."
                        )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS conversation_turns (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        project_id TEXT NOT NULL,
                        conversation_id TEXT NOT NULL,
                        exchange_id TEXT NOT NULL,
                        role TEXT NOT NULL CHECK(role IN ('user','assistant')),
                        content TEXT NOT NULL,
                        intent TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_conversation_turns
                    ON conversation_turns(project_id, conversation_id, id)
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS conversation_requirements (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        project_id TEXT NOT NULL,
                        conversation_id TEXT NOT NULL,
                        exchange_id TEXT NOT NULL,
                        statement TEXT NOT NULL,
                        statement_hash TEXT NOT NULL,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(project_id, conversation_id, statement_hash)
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_conversation_requirements
                    ON conversation_requirements(project_id, conversation_id, id)
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS conversation_threads (
                        project_id TEXT NOT NULL,
                        base_conversation_id TEXT NOT NULL,
                        active_conversation_id TEXT NOT NULL,
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY(project_id, base_conversation_id)
                    )
                    """
                )
                active_row = conn.execute(
                    """
                    SELECT active_conversation_id FROM conversation_threads
                    WHERE project_id=? AND base_conversation_id=?
                    """,
                    (self.project_id, self._base_conversation_id),
                ).fetchone()
                if active_row:
                    self.conversation_id = str(active_row["active_conversation_id"])
                else:
                    conn.execute(
                        """
                        INSERT INTO conversation_threads
                            (project_id, base_conversation_id, active_conversation_id)
                        VALUES (?, ?, ?)
                        """,
                        (self.project_id, self._base_conversation_id, self.conversation_id),
                    )

    def start_new_conversation(self) -> str:
        """Start and persist an isolated thread without deleting previous history."""
        new_id = f"{self._base_conversation_id}-{uuid.uuid4().hex[:10]}"
        with self._lock, self._db() as conn:
            conn.execute(
                """
                INSERT INTO conversation_threads
                    (project_id, base_conversation_id, active_conversation_id, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(project_id, base_conversation_id) DO UPDATE SET
                    active_conversation_id=excluded.active_conversation_id,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (self.project_id, self._base_conversation_id, new_id),
            )
        self.conversation_id = new_id
        return self.conversation_id

    def _requirement_statements(self, prompt: str) -> list[str]:
        statements: list[str] = []
        for raw in re.split(r"[\r\n]+|(?<=[.!?])\s+", prompt):
            statement = " ".join(raw.strip().split())
            if not statement or len(statement) > 600:
                continue
            if statement.endswith("?") or _NON_REQUIREMENT_PREFIX.match(statement):
                continue
            if _REQUIREMENT_CUES.search(statement):
                statements.append(statement)
        return list(dict.fromkeys(statements))

    def append_exchange(self, prompt: str, answer: str, intent: str = "") -> str:
        prompt, answer = str(prompt).strip(), str(answer).strip()
        if not prompt:
            raise ValueError("Prompt kosong tidak dapat disimpan.")
        exchange_id = uuid.uuid4().hex
        with self._lock, self._db() as conn:
            conn.execute(
                """
                INSERT INTO conversation_turns
                    (project_id, conversation_id, exchange_id, role, content, intent)
                VALUES (?, ?, ?, 'user', ?, ?)
                """,
                (self.project_id, self.conversation_id, exchange_id, prompt[:30000], intent[:80]),
            )
            if answer:
                conn.execute(
                    """
                    INSERT INTO conversation_turns
                        (project_id, conversation_id, exchange_id, role, content, intent)
                    VALUES (?, ?, ?, 'assistant', ?, ?)
                    """,
                    (self.project_id, self.conversation_id, exchange_id, answer[:30000], intent[:80]),
                )
            for statement in self._requirement_statements(prompt):
                digest = hashlib.sha256(statement.casefold().encode("utf-8")).hexdigest()
                conn.execute(
                    """
                    INSERT OR IGNORE INTO conversation_requirements
                        (project_id, conversation_id, exchange_id, statement, statement_hash)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (self.project_id, self.conversation_id, exchange_id, statement, digest),
                )
        return exchange_id

    def recent_user_prompts(self, limit: int = 4) -> list[str]:
        limit = max(1, min(int(limit), 20))
        with self._db() as conn:
            rows = conn.execute(
                """
                SELECT content FROM conversation_turns
                WHERE project_id=? AND conversation_id=? AND role='user'
                ORDER BY id DESC LIMIT ?
                """,
                (self.project_id, self.conversation_id, limit),
            ).fetchall()
        return [str(row["content"]) for row in reversed(rows)]

    def build_messages(
        self,
        query: str,
        *,
        max_messages: int = 10,
        max_chars: int = 5200,
        recent_exchanges: int = 5,
        relevant_exchanges: int = 3,
    ) -> list[dict[str, str]]:
        """Return bounded recent plus lexical-relevant older exchanges."""
        max_messages = max(2, min(int(max_messages), 24))
        max_chars = max(500, int(max_chars))
        recent_exchanges = max(1, min(int(recent_exchanges), 12))
        relevant_exchanges = max(0, min(int(relevant_exchanges), 8))
        with self._db() as conn:
            rows = conn.execute(
                """
                SELECT exchange_id, role, content FROM conversation_turns
                WHERE project_id=? AND conversation_id=?
                ORDER BY id DESC LIMIT 800
                """,
                (self.project_id, self.conversation_id),
            ).fetchall()
        rows = list(reversed(rows))
        exchanges: dict[str, list[dict[str, str]]] = {}
        order: list[str] = []
        for row in rows:
            key = str(row["exchange_id"])
            if key not in exchanges:
                exchanges[key] = []
                order.append(key)
            exchanges[key].append(
                {"role": str(row["role"]), "content": str(row["content"])}
            )
        if not order:
            return []

        max_exchange_slots = max(1, max_messages // 2)
        # Reserve at least one exchange slot for older, query-relevant context.
        # This prevents the newest turns from evicting the original specification.
        if len(order) > max_exchange_slots:
            recent_count = min(recent_exchanges, max(1, max_exchange_slots - 1))
        else:
            recent_count = min(recent_exchanges, max_exchange_slots, len(order))
        recent_ids = set(order[-recent_count:])
        query_tokens = _tokens(query)
        ranked: list[tuple[float, str]] = []
        older_ids = order[:-recent_count] if len(order) > recent_count else []
        for index, key in enumerate(older_ids):
            user_text = " ".join(
                item["content"] for item in exchanges[key] if item["role"] == "user"
            )
            overlap = len(query_tokens & _tokens(user_text))
            if overlap:
                recency = index / max(1, len(order))
                ranked.append((overlap + recency * 0.05, key))
        ranked.sort(reverse=True)
        relevant_budget = min(relevant_exchanges, max(0, max_exchange_slots - recent_count))
        relevant_ids = [key for _, key in ranked[:relevant_budget]]
        selected = set(recent_ids)
        selected.update(relevant_ids)

        def materialize() -> list[dict[str, str]]:
            return [
                message
                for key in order if key in selected
                for message in exchanges[key]
            ]

        messages = materialize()
        while messages and (
            len(messages) > max_messages
            or sum(len(item["content"]) for item in messages) > max_chars
        ):
            # Preserve the most recent exchange and retain relevant older context
            # while there are less-relevant recent exchanges available to evict.
            removable_recent = next(
                (
                    key for key in order
                    if key in selected and key in recent_ids and key != order[-1]
                ),
                None,
            )
            removable_relevant = next(
                (key for key in order if key in selected and key in relevant_ids),
                None,
            )
            removable = removable_recent or removable_relevant
            if removable is None:
                break
            selected.remove(removable)
            messages = materialize()
        return messages[-max_messages:]

    def build_requirements_context(
        self,
        query: str | None = None,
        *,
        max_chars: int = 2200,
        limit: int = 30,
    ) -> str:
        limit = max(1, min(int(limit), 100))
        with self._db() as conn:
            rows = conn.execute(
                """
                SELECT id, statement FROM conversation_requirements
                WHERE project_id=? AND conversation_id=?
                ORDER BY id DESC LIMIT ?
                """,
                (self.project_id, self.conversation_id, max(limit, 100 if query else limit)),
            ).fetchall()
        if not rows:
            return ""

        if query and _tokens(query):
            query_tokens = _tokens(query)
            ranked: list[tuple[float, sqlite3.Row]] = []
            global_constraints: list[sqlite3.Row] = []
            newest_id = int(rows[0]["id"])
            for row in rows:
                statement = str(row["statement"])
                statement_tokens = _tokens(statement)
                overlap = len(query_tokens & statement_tokens)
                recency = int(row["id"]) / max(1, newest_id)
                if overlap:
                    ranked.append((overlap + recency * 0.05, row))
                if re.search(r"\b(?:jangan|tidak boleh|wajib|dilarang)\b", statement, re.IGNORECASE):
                    global_constraints.append(row)
            ranked.sort(key=lambda item: item[0], reverse=True)
            selected_by_id = {int(row["id"]): row for _, row in ranked[:limit]}
            for row in global_constraints[:5]:
                selected_by_id[int(row["id"])] = row
            selected = sorted(selected_by_id.values(), key=lambda row: int(row["id"]))
        else:
            selected = list(reversed(rows[-limit:]))

        lines = [
            "[USER REQUIREMENT CANDIDATES — VERBATIM, NOT LIVE SCENE FACTS]",
            "Kutipan berikut berasal dari pesan pengguna dan dipilih berdasarkan relevansi/recency. "
            "Ini kandidat batasan, bukan keputusan yang telah dikonfirmasi atau bukti kondisi Blender. "
            "Perhatikan koreksi terbaru; jika ada konflik yang tidak jelas, tanyakan pengguna.",
        ]
        used = sum(len(line) for line in lines)
        for row in selected:
            line = f'- "{row["statement"]}"'
            if used + len(line) + 1 <= max_chars:
                lines.append(line)
                used += len(line) + 1
        lines.append("[END USER REQUIREMENT CANDIDATES]")
        return "\n".join(lines)

    def stats(self) -> dict[str, Any]:
        with self._db() as conn:
            turns = conn.execute(
                """
                SELECT COUNT(*) FROM conversation_turns
                WHERE project_id=? AND conversation_id=?
                """,
                (self.project_id, self.conversation_id),
            ).fetchone()[0]
            exchanges = conn.execute(
                """
                SELECT COUNT(DISTINCT exchange_id) FROM conversation_turns
                WHERE project_id=? AND conversation_id=?
                """,
                (self.project_id, self.conversation_id),
            ).fetchone()[0]
            requirements = conn.execute(
                """
                SELECT COUNT(*) FROM conversation_requirements
                WHERE project_id=? AND conversation_id=?
                """,
                (self.project_id, self.conversation_id),
            ).fetchone()[0]
        return {
            "enabled": True,
            "path": str(self.path),
            "project_id": self.project_id,
            "conversation_id": self.conversation_id,
            "turn_messages": int(turns),
            "exchanges": int(exchanges),
            "requirement_candidates": int(requirements),
        }
