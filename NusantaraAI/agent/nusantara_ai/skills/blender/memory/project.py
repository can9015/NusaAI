"""SQLite-backed persistent project memory for Nusantara AI.

Memory is deliberately separated into:
- current scene facts (snapshots from Blender MCP),
- approved design decisions (user-approved intent),
- tasks (planned/in-progress/blocked/completed work),
- project events (audit trail).

Conversation transcripts are not stored here.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..scene_facts import fingerprint_scene_facts, summarize_scene_facts


DEFAULT_DB_PATH = Path(__file__).resolve().parents[4] / "runtime" / "nusantara_memory.sqlite3"
VALID_DECISION_STATUSES = {"proposed", "approved", "rejected", "superseded"}
VALID_TASK_STATUSES = {"planned", "in_progress", "blocked", "completed", "cancelled"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


class ProjectMemory:
    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH):
        self.db_path = Path(db_path).expanduser().resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 15000")
        return connection

    @contextmanager
    def _connection(self):
        """Open a transaction-scoped connection and always close its handle."""
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self) -> None:
        schema = """
        CREATE TABLE IF NOT EXISTS projects (
            project_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS scene_snapshots (
            snapshot_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            captured_at_utc TEXT NOT NULL,
            saved_at_utc TEXT NOT NULL,
            blender_version TEXT,
            scene_name TEXT,
            blend_filepath TEXT,
            fingerprint TEXT NOT NULL,
            facts_json TEXT NOT NULL,
            summary_json TEXT NOT NULL,
            FOREIGN KEY(project_id) REFERENCES projects(project_id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_snapshots_project_time
            ON scene_snapshots(project_id, saved_at_utc DESC);
        CREATE INDEX IF NOT EXISTS idx_snapshots_project_fingerprint
            ON scene_snapshots(project_id, fingerprint);

        CREATE TABLE IF NOT EXISTS design_decisions (
            decision_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('proposed','approved','rejected','superseded')),
            source TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            supersedes_id TEXT,
            FOREIGN KEY(project_id) REFERENCES projects(project_id) ON DELETE CASCADE,
            FOREIGN KEY(supersedes_id) REFERENCES design_decisions(decision_id)
        );
        CREATE INDEX IF NOT EXISTS idx_decisions_project_status_time
            ON design_decisions(project_id, status, updated_at DESC);

        CREATE TABLE IF NOT EXISTS tasks (
            task_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('planned','in_progress','blocked','completed','cancelled')),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            result TEXT,
            evidence_json TEXT NOT NULL,
            FOREIGN KEY(project_id) REFERENCES projects(project_id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_tasks_project_status_time
            ON tasks(project_id, status, updated_at DESC);

        CREATE TABLE IF NOT EXISTS project_events (
            event_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            summary TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(project_id) REFERENCES projects(project_id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_events_project_time
            ON project_events(project_id, created_at DESC);
        """
        with self._connection() as connection:
            connection.executescript(schema)

    def ensure_project(self, project_id: str, name: str | None = None) -> None:
        project_id = project_id.strip()
        if not project_id:
            raise ValueError("project_id tidak boleh kosong.")
        now = utc_now()
        display_name = (name or project_id).strip()
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO projects(project_id,name,created_at,updated_at)
                   VALUES(?,?,?,?)
                   ON CONFLICT(project_id) DO UPDATE SET name=excluded.name, updated_at=excluded.updated_at""",
                (project_id, display_name, now, now),
            )

    def _require_project(self, project_id: str) -> None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT project_id FROM projects WHERE project_id=?", (project_id,)
            ).fetchone()
        if row is None:
            self.ensure_project(project_id, project_id)

    def add_event(
        self,
        project_id: str,
        event_type: str,
        summary: str,
        payload: dict[str, Any] | None = None,
    ) -> str:
        self._require_project(project_id)
        event_id = _new_id("evt")
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO project_events VALUES(?,?,?,?,?,?)",
                (event_id, project_id, event_type, summary, _json(payload or {}), utc_now()),
            )
        return event_id

    def save_scene_snapshot(
        self,
        project_id: str,
        facts: dict[str, Any],
        *,
        store_duplicate: bool = False,
    ) -> dict[str, Any]:
        """Store a validated snapshot. Identical consecutive content is deduplicated by default."""
        summary = summarize_scene_facts(facts)
        self._require_project(project_id)
        fingerprint = fingerprint_scene_facts(facts)
        with self._connection() as connection:
            previous = connection.execute(
                """SELECT snapshot_id, fingerprint FROM scene_snapshots
                   WHERE project_id=? ORDER BY saved_at_utc DESC LIMIT 1""",
                (project_id,),
            ).fetchone()
            if previous and previous["fingerprint"] == fingerprint and not store_duplicate:
                return {
                    "snapshot_id": previous["snapshot_id"],
                    "created": False,
                    "fingerprint": fingerprint,
                }

            snapshot_id = _new_id("snap")
            file_info = facts.get("file", {})
            scene_info = facts.get("scene", {})
            connection.execute(
                """INSERT INTO scene_snapshots(
                    snapshot_id,project_id,captured_at_utc,saved_at_utc,
                    blender_version,scene_name,blend_filepath,fingerprint,
                    facts_json,summary_json
                ) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    snapshot_id,
                    project_id,
                    str(facts.get("captured_at_utc", "unknown")),
                    utc_now(),
                    facts.get("blender_version"),
                    scene_info.get("name"),
                    file_info.get("filepath"),
                    fingerprint,
                    _json(facts),
                    _json(summary),
                ),
            )

        self.add_event(
            project_id,
            "scene_snapshot",
            f"Menyimpan snapshot scene {scene_info.get('name', 'unknown')} ({summary['object_count']} object).",
            {"snapshot_id": snapshot_id, "fingerprint": fingerprint},
        )
        return {"snapshot_id": snapshot_id, "created": True, "fingerprint": fingerprint}

    def add_decision(
        self,
        project_id: str,
        *,
        category: str,
        title: str,
        content: str,
        status: str = "proposed",
        source: str = "user",
        metadata: dict[str, Any] | None = None,
        supersedes_id: str | None = None,
    ) -> str:
        if status not in VALID_DECISION_STATUSES:
            raise ValueError(f"Status keputusan tidak valid: {status}")
        if not category.strip() or not title.strip() or not content.strip():
            raise ValueError("category, title, dan content wajib diisi.")
        self._require_project(project_id)
        decision_id = _new_id("dec")
        now = utc_now()
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO design_decisions(
                    decision_id,project_id,category,title,content,status,source,
                    created_at,updated_at,metadata_json,supersedes_id
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    decision_id, project_id, category.strip(), title.strip(), content.strip(),
                    status, source, now, now, _json(metadata or {}), supersedes_id,
                ),
            )
            if supersedes_id:
                connection.execute(
                    "UPDATE design_decisions SET status='superseded',updated_at=? WHERE decision_id=? AND project_id=?",
                    (now, supersedes_id, project_id),
                )
        self.add_event(
            project_id,
            "design_decision",
            f"Keputusan desain {status}: {title.strip()}",
            {"decision_id": decision_id, "category": category.strip()},
        )
        return decision_id

    def update_decision_status(self, project_id: str, decision_id: str, status: str) -> None:
        if status not in VALID_DECISION_STATUSES:
            raise ValueError(f"Status keputusan tidak valid: {status}")
        with self._connection() as connection:
            cursor = connection.execute(
                "UPDATE design_decisions SET status=?,updated_at=? WHERE decision_id=? AND project_id=?",
                (status, utc_now(), decision_id, project_id),
            )
            if cursor.rowcount == 0:
                raise KeyError(f"Keputusan tidak ditemukan: {decision_id}")
        self.add_event(project_id, "decision_status", f"Status keputusan menjadi {status}.", {"decision_id": decision_id})

    def list_decisions(
        self,
        project_id: str,
        *,
        statuses: set[str] | None = None,
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        query = "SELECT * FROM design_decisions WHERE project_id=?"
        params: list[Any] = [project_id]
        if statuses:
            invalid = statuses - VALID_DECISION_STATUSES
            if invalid:
                raise ValueError(f"Status tidak valid: {sorted(invalid)}")
            marks = ",".join("?" for _ in statuses)
            query += f" AND status IN ({marks})"
            params.extend(sorted(statuses))
        query += " ORDER BY updated_at DESC LIMIT ?"
        params.append(max(1, min(limit, 200)))
        with self._connection() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def add_task(
        self,
        project_id: str,
        *,
        title: str,
        description: str = "",
        status: str = "planned",
    ) -> str:
        if status not in VALID_TASK_STATUSES:
            raise ValueError(f"Status task tidak valid: {status}")
        if not title.strip():
            raise ValueError("Judul task wajib diisi.")
        self._require_project(project_id)
        task_id = _new_id("task")
        now = utc_now()
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,?)",
                (task_id, project_id, title.strip(), description.strip(), status, now, now, None, "[]"),
            )
        self.add_event(project_id, "task_created", f"Task dibuat: {title.strip()}", {"task_id": task_id})
        return task_id

    def update_task(
        self,
        project_id: str,
        task_id: str,
        *,
        status: str | None = None,
        result: str | None = None,
        evidence: list[dict[str, Any]] | None = None,
    ) -> None:
        if status is not None and status not in VALID_TASK_STATUSES:
            raise ValueError(f"Status task tidak valid: {status}")
        assignments = ["updated_at=?"]
        values: list[Any] = [utc_now()]
        if status is not None:
            assignments.append("status=?")
            values.append(status)
        if result is not None:
            assignments.append("result=?")
            values.append(result)
        if evidence is not None:
            assignments.append("evidence_json=?")
            values.append(_json(evidence))
        values.extend([task_id, project_id])
        with self._connection() as connection:
            cursor = connection.execute(
                f"UPDATE tasks SET {', '.join(assignments)} WHERE task_id=? AND project_id=?",
                values,
            )
            if cursor.rowcount == 0:
                raise KeyError(f"Task tidak ditemukan: {task_id}")
        self.add_event(project_id, "task_updated", f"Task diperbarui: {task_id}", {"status": status})

    def list_tasks(
        self,
        project_id: str,
        *,
        statuses: set[str] | None = None,
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        query = "SELECT * FROM tasks WHERE project_id=?"
        params: list[Any] = [project_id]
        if statuses:
            invalid = statuses - VALID_TASK_STATUSES
            if invalid:
                raise ValueError(f"Status task tidak valid: {sorted(invalid)}")
            marks = ",".join("?" for _ in statuses)
            query += f" AND status IN ({marks})"
            params.extend(sorted(statuses))
        query += " ORDER BY updated_at DESC LIMIT ?"
        params.append(max(1, min(limit, 200)))
        with self._connection() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def get_latest_snapshot(self, project_id: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM scene_snapshots WHERE project_id=? ORDER BY saved_at_utc DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        if row is None:
            return None
        output = dict(row)
        output["facts"] = json.loads(output.pop("facts_json"))
        output["summary"] = json.loads(output.pop("summary_json"))
        return output

    def build_context_packet(
        self,
        project_id: str,
        *,
        include_proposed_decisions: bool = False,
        max_chars: int = 8_000,
    ) -> str:
        """Return a compact, clearly separated memory packet for Qwen."""
        self._require_project(project_id)
        latest = self.get_latest_snapshot(project_id)
        decision_statuses = {"approved"}
        if include_proposed_decisions:
            decision_statuses.add("proposed")
        decisions = self.list_decisions(project_id, statuses=decision_statuses, limit=30)
        tasks = self.list_tasks(
            project_id,
            statuses={"planned", "in_progress", "blocked"},
            limit=25,
        )

        lines = [
            "=== MEMORI PROYEK PERSISTEN (BUKAN FAKTA SCENE SAAT INI) ===",
            f"Project ID: {project_id}",
            "Gunakan keputusan berstatus APPROVED sebagai batasan desain. Jangan mengubahnya tanpa persetujuan pengguna.",
            "Task adalah pekerjaan yang direncanakan/berjalan, bukan bukti bahwa object sudah ada di Blender.",
        ]
        if latest:
            s = latest["summary"]
            lines.extend([
                "",
                "[SNAPSHOT SCENE TERAKHIR]",
                f"Waktu capture UTC: {latest['captured_at_utc']}",
                f"Scene: {s.get('scene', {}).get('name')} | Blender: {latest.get('blender_version')}",
                f"Jumlah object: {s.get('object_count')} | fingerprint: {latest['fingerprint'][:16]}",
                "Nama object yang tercatat: " + ", ".join(
                    str(o.get("name")) for o in s.get("objects", []) if o.get("name")
                ),
                "CATATAN: snapshot dapat menjadi usang; fakta scene perlu dibaca ulang sebelum tindakan.",
            ])
        else:
            lines.extend(["", "[SNAPSHOT SCENE TERAKHIR] Belum ada snapshot yang disimpan untuk project ini."])

        lines.extend(["", "[KEPUTUSAN DESAIN]"])
        if decisions:
            for item in decisions:
                status = item["status"].upper()
                lines.append(f"- [{status}] {item['category']} / {item['title']}: {item['content']}")
        else:
            lines.append("- Belum ada keputusan desain yang tersimpan.")

        lines.extend(["", "[TASK AKTIF]"])
        if tasks:
            for item in tasks:
                lines.append(f"- [{item['status'].upper()}] {item['title']}: {item['description']}")
        else:
            lines.append("- Tidak ada task aktif yang tercatat.")

        lines.append("=== AKHIR MEMORI PROYEK ===")
        result = "\n".join(lines)
        if len(result) > max_chars:
            result = result[: max_chars - 70] + "\n...[memori dipotong demi batas context model]"
        return result

    def status(self, project_id: str) -> dict[str, Any]:
        with self._connection() as connection:
            project = connection.execute(
                "SELECT * FROM projects WHERE project_id=?", (project_id,)
            ).fetchone()
            counts = {}
            for table in ("scene_snapshots", "design_decisions", "tasks", "project_events"):
                row = connection.execute(
                    f"SELECT COUNT(*) AS count FROM {table} WHERE project_id=?", (project_id,)
                ).fetchone()
                counts[table] = row["count"]
        return {"project": dict(project) if project else None, "counts": counts, "database": str(self.db_path)}
