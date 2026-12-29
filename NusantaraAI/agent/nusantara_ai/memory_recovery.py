from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import uuid
from datetime import datetime, timezone
from contextlib import closing
from pathlib import Path
from typing import Any
from urllib.parse import quote

from scene_facts import fingerprint_scene_facts, load_scene_facts, summarize_scene_facts
from project_memory import ProjectMemory


CORE_TABLES = {
    "projects", "scene_snapshots", "design_decisions", "tasks", "project_events"
}
DECISION_STATUSES = {"proposed", "approved", "rejected", "superseded"}
TASK_STATUSES = {"planned", "in_progress", "blocked", "completed", "cancelled"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _id(prefix: str) -> str:
    return prefix + "_" + uuid.uuid4().hex[:16]


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _readonly_connection(path: Path) -> sqlite3.Connection:
    uri = "file:" + quote(path.resolve().as_posix(), safe="/:") + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=ON")
    return conn


def audit_memory_database(db_path: str | Path, project_id: str | None = None) -> dict[str, Any]:
    """Inspect the existing memory DB without creating files, tables, or projects."""
    path = Path(db_path).expanduser().resolve()
    report: dict[str, Any] = {
        "path": str(path),
        "exists": path.is_file(),
        "size_bytes": path.stat().st_size if path.is_file() else 0,
        "integrity": "not_checked",
        "tables": [],
        "missing_core_tables": sorted(CORE_TABLES),
        "projects": [],
        "counts": {},
        "recent_events": [],
        "project_found": None,
        "safe_to_open": False,
    }
    if not path.is_file():
        report["status"] = "missing"
        return report

    try:
        with closing(_readonly_connection(path)) as conn:
            report["integrity"] = conn.execute("PRAGMA integrity_check").fetchone()[0]
            tables = {
                row["name"] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            report["tables"] = sorted(tables)
            missing = CORE_TABLES - tables
            report["missing_core_tables"] = sorted(missing)
            if missing:
                report["status"] = "incomplete_schema"
                return report

            projects = [
                dict(row) for row in conn.execute(
                    "SELECT project_id,name,created_at,updated_at FROM projects ORDER BY project_id"
                )
            ]
            report["projects"] = projects
            report["project_found"] = (
                any(item["project_id"] == project_id for item in projects)
                if project_id else None
            )

            if project_id and report["project_found"]:
                for table in ("scene_snapshots", "design_decisions", "tasks", "project_events"):
                    report["counts"][table] = conn.execute(
                        f"SELECT COUNT(*) FROM {table} WHERE project_id=?", (project_id,)
                    ).fetchone()[0]
                report["recent_events"] = [
                    dict(row) for row in conn.execute(
                        """SELECT event_type,summary,created_at
                           FROM project_events WHERE project_id=?
                           ORDER BY created_at DESC LIMIT 10""", (project_id,)
                    )
                ]

        report["safe_to_open"] = report["integrity"] == "ok" and not report["missing_core_tables"]
        if project_id and not report["project_found"]:
            report["safe_to_open"] = False
            report["status"] = "project_not_found"
        else:
            report["status"] = "ok" if report["safe_to_open"] else "integrity_or_schema_error"
        return report
    except sqlite3.Error as exc:
        report["status"] = "sqlite_error"
        report["error"] = f"{type(exc).__name__}: {exc}"
        return report


def initialize_memory_database(
    db_path: str | Path,
    project_id: str,
    project_name: str,
    *,
    confirmed: bool = False,
) -> dict[str, Any]:
    """Create a brand-new Memory DB only after an explicit, non-overwrite confirmation."""
    if not confirmed:
        raise PermissionError("Pembuatan database baru memerlukan --confirm-new eksplisit.")
    if not project_id.strip() or not project_name.strip():
        raise ValueError("Project ID dan nama project wajib diisi.")
    path = Path(db_path).expanduser().resolve()
    if path.exists():
        raise FileExistsError(
            f"Database sudah ada dan tidak akan ditimpa: {path}. Gunakan memory-audit atau recovery."
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation closes the race where another process creates the target
    # after the existence check. A partially initialized file is retained for audit.
    with path.open("xb"):
        pass
    memory = ProjectMemory(path)
    memory.ensure_project(project_id.strip(), project_name.strip())
    report = audit_memory_database(path, project_id.strip())
    if not report.get("safe_to_open"):
        raise RuntimeError("Database baru gagal pemeriksaan setelah inisialisasi: " + _json(report))
    return report


def backup_memory_database(db_path: str | Path, backup_dir: str | Path | None = None) -> Path:
    """Create a consistent SQLite backup using the online backup API."""
    source = Path(db_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Database memori tidak ditemukan: {source}")

    target_dir = Path(backup_dir).expanduser().resolve() if backup_dir else source.parent / "backups"
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = target_dir / f"{source.stem}_{stamp}_{uuid.uuid4().hex[:8]}.sqlite3"

    src_conn = sqlite3.connect(source, timeout=30)
    dst_conn = sqlite3.connect(target)
    try:
        src_conn.backup(dst_conn)
        result = dst_conn.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise sqlite3.DatabaseError(f"Backup integrity check gagal: {result}")
    except Exception:
        dst_conn.close()
        src_conn.close()
        target.unlink(missing_ok=True)
        raise
    else:
        dst_conn.close()
        src_conn.close()
    return target


def _ensure_recovery_table(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS memory_recovery_imports (
            import_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            import_type TEXT NOT NULL,
            source_ref TEXT NOT NULL,
            source_sha256 TEXT NOT NULL,
            target_ids_json TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            imported_at_utc TEXT NOT NULL,
            UNIQUE(project_id, import_type, source_ref, source_sha256),
            FOREIGN KEY(project_id) REFERENCES projects(project_id) ON DELETE CASCADE
        )
    """)


def preview_snapshot(snapshot_path: str | Path) -> dict[str, Any]:
    path = Path(snapshot_path).expanduser().resolve()
    facts = load_scene_facts(path)
    summary = summarize_scene_facts(facts)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "snapshot_path": str(path),
        "sha256": digest,
        "captured_at_utc": facts["captured_at_utc"],
        "blender_version": facts["blender_version"],
        "scene_name": summary.get("scene", {}).get("name"),
        "object_count": summary.get("object_count"),
        "objects": [
            {
                "name": item.get("name"),
                "type": item.get("type"),
                "dimensions": item.get("dimensions"),
                "collections": item.get("collections", []),
                "materials": item.get("materials", []),
            }
            for item in summary.get("objects", [])
        ],
        "classification": "historical_snapshot_not_live_scene_state",
    }


def import_historical_snapshot(
    db_path: str | Path,
    project_id: str,
    snapshot_path: str | Path,
    *,
    source_ref: str,
    confirmed: bool = False,
) -> dict[str, Any]:
    """Import a verified snapshot as historical data; never treat it as live facts."""
    if not confirmed:
        raise PermissionError("Import memori memerlukan --confirm eksplisit.")
    if not source_ref.strip():
        raise ValueError("source_ref wajib menjelaskan asal snapshot.")

    db = Path(db_path).expanduser().resolve()
    audit = audit_memory_database(db, project_id)
    if not audit["safe_to_open"]:
        raise RuntimeError("Database tidak lolos audit read-only: " + json.dumps(audit, ensure_ascii=False))

    preview = preview_snapshot(snapshot_path)
    facts = load_scene_facts(snapshot_path)
    summary = summarize_scene_facts(facts)
    backup = backup_memory_database(db)

    conn = sqlite3.connect(db, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")
    try:
        with conn:
            _ensure_recovery_table(conn)
            existing = conn.execute(
                """SELECT import_id,target_ids_json FROM memory_recovery_imports
                   WHERE project_id=? AND import_type='historical_scene_snapshot'
                     AND source_ref=? AND source_sha256=?""",
                (project_id, source_ref.strip(), preview["sha256"]),
            ).fetchone()
            if existing:
                return {
                    "imported": False,
                    "already_imported": True,
                    "target_ids": json.loads(existing["target_ids_json"]),
                    "backup": str(backup),
                    "preview": preview,
                }

            project = conn.execute(
                "SELECT 1 FROM projects WHERE project_id=?", (project_id,)
            ).fetchone()
            if not project:
                raise KeyError("Project ID tidak ada; import dibatalkan: " + project_id)

            fingerprint = fingerprint_scene_facts(facts)
            existing_snapshot = conn.execute(
                """SELECT snapshot_id FROM scene_snapshots
                   WHERE project_id=? AND fingerprint=?
                   ORDER BY saved_at_utc DESC LIMIT 1""",
                (project_id, fingerprint),
            ).fetchone()

            if existing_snapshot:
                snapshot_id = existing_snapshot["snapshot_id"]
                snapshot_created = False
            else:
                snapshot_id = _id("snap")
                scene_info = facts.get("scene", {})
                file_info = facts.get("file", {})
                conn.execute(
                    """INSERT INTO scene_snapshots(
                        snapshot_id,project_id,captured_at_utc,saved_at_utc,
                        blender_version,scene_name,blend_filepath,fingerprint,
                        facts_json,summary_json
                    ) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (
                        snapshot_id, project_id, str(facts["captured_at_utc"]), _now(),
                        facts.get("blender_version"), scene_info.get("name"),
                        file_info.get("filepath"), fingerprint, _json(facts), _json(summary),
                    ),
                )
                snapshot_created = True

            metadata = {
                "classification": "historical",
                "not_live_scene_state": True,
                "source_ref": source_ref.strip(),
                "source_sha256": preview["sha256"],
                "captured_at_utc": facts["captured_at_utc"],
                "blender_version": facts["blender_version"],
                "note": "Snapshot historis; tidak membuktikan kondisi Blender saat ini.",
            }
            import_id = _id("imp")
            imported_at = _now()
            conn.execute(
                """INSERT INTO memory_recovery_imports(
                    import_id,project_id,import_type,source_ref,source_sha256,
                    target_ids_json,metadata_json,imported_at_utc
                ) VALUES(?,?,?,?,?,?,?,?)""",
                (
                    import_id, project_id, "historical_scene_snapshot",
                    source_ref.strip(), preview["sha256"], _json({"snapshot_id": snapshot_id}),
                    _json(metadata), imported_at,
                ),
            )
            event_id = _id("evt")
            conn.execute(
                "INSERT INTO project_events VALUES(?,?,?,?,?,?)",
                (
                    event_id, project_id, "historical_snapshot_imported",
                    "Snapshot historis diimpor dengan provenance; bukan fakta scene live.",
                    _json({"import_id": import_id, "snapshot_id": snapshot_id, **metadata}),
                    imported_at,
                ),
            )
        return {
            "imported": True,
            "already_imported": False,
            "snapshot_created": snapshot_created,
            "snapshot_id": snapshot_id,
            "import_id": import_id,
            "backup": str(backup),
            "preview": preview,
        }
    finally:
        conn.close()


def preview_recovery_manifest(manifest_path: str | Path, expected_project_id: str) -> dict[str, Any]:
    path = Path(manifest_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Recovery manifest tidak ditemukan: {path}")
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("Manifest harus berupa object JSON dengan schema_version=1.")
    if data.get("project_id") != expected_project_id:
        raise ValueError(
            f"Project ID manifest ({data.get('project_id')!r}) tidak cocok dengan Settings ({expected_project_id!r})."
        )
    source_ref = str(data.get("source_ref", "")).strip()
    if not source_ref:
        raise ValueError("Manifest harus memiliki source_ref.")
    decisions = data.get("decisions", [])
    tasks = data.get("tasks", [])
    if not isinstance(decisions, list) or not isinstance(tasks, list):
        raise ValueError("decisions dan tasks harus berupa array.")
    for item in decisions:
        if not isinstance(item, dict):
            raise ValueError("Setiap decision harus berupa object.")
        if not all(str(item.get(key, "")).strip() for key in ("category", "title", "content")):
            raise ValueError("Decision memerlukan category, title, dan content.")
        if item.get("status", "proposed") not in DECISION_STATUSES:
            raise ValueError("Status decision tidak valid.")
    for item in tasks:
        if not isinstance(item, dict):
            raise ValueError("Setiap task harus berupa object.")
        if not str(item.get("title", "")).strip():
            raise ValueError("Task memerlukan title.")
        if item.get("status", "planned") not in TASK_STATUSES:
            raise ValueError("Status task tidak valid.")
    return {
        "manifest_path": str(path),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "project_id": expected_project_id,
        "source_ref": source_ref,
        "provenance_note": str(data.get("provenance_note", "")),
        "decisions": decisions,
        "tasks": tasks,
    }


def import_recovery_manifest(
    db_path: str | Path,
    project_id: str,
    manifest_path: str | Path,
    *,
    confirmed: bool = False,
) -> dict[str, Any]:
    """Import reviewed legacy decision/task records with explicit provenance."""
    if not confirmed:
        raise PermissionError("Import decision/task memerlukan --confirm eksplisit.")
    db = Path(db_path).expanduser().resolve()
    audit = audit_memory_database(db, project_id)
    if not audit["safe_to_open"]:
        raise RuntimeError("Database tidak lolos audit read-only: " + json.dumps(audit, ensure_ascii=False))
    manifest = preview_recovery_manifest(manifest_path, project_id)
    backup = backup_memory_database(db)

    conn = sqlite3.connect(db, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")
    try:
        with conn:
            _ensure_recovery_table(conn)
            existing = conn.execute(
                """SELECT import_id,target_ids_json FROM memory_recovery_imports
                   WHERE project_id=? AND import_type='conversation_recovery_manifest'
                     AND source_ref=? AND source_sha256=?""",
                (project_id, manifest["source_ref"], manifest["sha256"]),
            ).fetchone()
            if existing:
                return {
                    "imported": False,
                    "already_imported": True,
                    "target_ids": json.loads(existing["target_ids_json"]),
                    "backup": str(backup),
                    "preview": manifest,
                }

            if not conn.execute("SELECT 1 FROM projects WHERE project_id=?", (project_id,)).fetchone():
                raise KeyError("Project ID tidak ada; import dibatalkan: " + project_id)

            now = _now()
            decision_ids: list[str] = []
            task_ids: list[str] = []
            provenance = {
                "recovered": True,
                "source_ref": manifest["source_ref"],
                "source_sha256": manifest["sha256"],
                "provenance_note": manifest["provenance_note"],
            }

            for item in manifest["decisions"]:
                title = item["title"].strip()
                content = item["content"].strip()
                status = item.get("status", "proposed")
                existing_row = conn.execute(
                    """SELECT decision_id FROM design_decisions
                       WHERE project_id=? AND category=? AND title=? AND content=? AND status=?
                       ORDER BY updated_at DESC LIMIT 1""",
                    (project_id, item["category"].strip(), title, content, status),
                ).fetchone()
                if existing_row:
                    decision_ids.append(existing_row["decision_id"])
                    continue
                decision_id = _id("dec")
                metadata = dict(item.get("metadata") or {})
                metadata["recovery_provenance"] = provenance
                conn.execute(
                    """INSERT INTO design_decisions(
                        decision_id,project_id,category,title,content,status,source,
                        created_at,updated_at,metadata_json,supersedes_id
                    ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        decision_id, project_id, item["category"].strip(), title, content,
                        status, "conversation_recovery", now, now, _json(metadata), None,
                    ),
                )
                decision_ids.append(decision_id)

            for item in manifest["tasks"]:
                title = item["title"].strip()
                description = str(item.get("description", "")).strip()
                status = item.get("status", "planned")
                existing_row = conn.execute(
                    """SELECT task_id FROM tasks
                       WHERE project_id=? AND title=? AND description=? AND status=?
                       ORDER BY updated_at DESC LIMIT 1""",
                    (project_id, title, description, status),
                ).fetchone()
                if existing_row:
                    task_ids.append(existing_row["task_id"])
                    continue
                task_id = _id("task")
                conn.execute(
                    """INSERT INTO tasks(
                        task_id,project_id,title,description,status,created_at,updated_at,result,evidence_json
                    ) VALUES(?,?,?,?,?,?,?,?,?)""",
                    (task_id, project_id, title, description, status, now, now, None, "[]"),
                )
                task_ids.append(task_id)

            target_ids = {"decision_ids": decision_ids, "task_ids": task_ids}
            import_id = _id("imp")
            metadata = {
                "classification": "reconstructed_conversation_memory",
                "source_ref": manifest["source_ref"],
                "source_sha256": manifest["sha256"],
                "provenance_note": manifest["provenance_note"],
                "decision_count": len(decision_ids),
                "task_count": len(task_ids),
            }
            conn.execute(
                """INSERT INTO memory_recovery_imports(
                    import_id,project_id,import_type,source_ref,source_sha256,
                    target_ids_json,metadata_json,imported_at_utc
                ) VALUES(?,?,?,?,?,?,?,?)""",
                (
                    import_id, project_id, "conversation_recovery_manifest",
                    manifest["source_ref"], manifest["sha256"], _json(target_ids),
                    _json(metadata), now,
                ),
            )
            conn.execute(
                "INSERT INTO project_events VALUES(?,?,?,?,?,?)",
                (
                    _id("evt"), project_id, "conversation_memory_recovered",
                    "Decision/task dipulihkan dari manifest dengan provenance eksplisit.",
                    _json({"import_id": import_id, **metadata, **target_ids}), now,
                ),
            )
        return {
            "imported": True,
            "already_imported": False,
            "import_id": import_id,
            "target_ids": target_ids,
            "backup": str(backup),
            "preview": manifest,
        }
    finally:
        conn.close()


def build_recovery_context(db_path: str | Path, project_id: str) -> str:
    """Return recovery provenance so Qwen cannot mistake imported history for live facts."""
    path = Path(db_path).expanduser().resolve()
    if not path.is_file():
        return ""
    try:
        with _readonly_connection(path) as conn:
            tables = {
                row["name"] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            if "memory_recovery_imports" not in tables:
                return ""
            rows = conn.execute(
                """SELECT import_type,source_ref,metadata_json,imported_at_utc
                   FROM memory_recovery_imports WHERE project_id=?
                   ORDER BY imported_at_utc""",
                (project_id,),
            ).fetchall()
    except sqlite3.Error:
        return ""

    if not rows:
        return ""
    lines = [
        "",
        "=== PROVENANCE DATA PEMULIHAN MEMORI ===",
        "Data berikut dipulihkan dari sumber historis/percakapan, bukan hasil pembacaan Blender saat ini.",
    ]
    for row in rows:
        metadata = json.loads(row["metadata_json"])
        lines.append(
            f"- {row['import_type']} | source={row['source_ref']} | imported_at={row['imported_at_utc']}"
        )
        lines.append("- metadata=" + _json(metadata))
    lines.append(
        "Jangan menyamakan snapshot historis dengan live facts. "
        "Jangan melengkapi rincian keputusan/task yang tidak tersedia dari sumber."
    )
    return "\n".join(lines)
