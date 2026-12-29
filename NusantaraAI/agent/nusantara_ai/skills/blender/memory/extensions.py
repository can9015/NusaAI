from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _id(prefix: str) -> str:
    return prefix + "_" + uuid.uuid4().hex[:16]


def _dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


class MemoryExtensions:
    """Additive schema extension for the existing ProjectMemory SQLite database.

    Existing projects, decisions, snapshots, tasks and events are not recreated or deleted.
    This class adds dependency, checkpoint, plan and execution audit tables only.
    """

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path).expanduser().resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _db(self):
        conn = sqlite3.connect(self.db_path, timeout=20)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=20000")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _initialize(self) -> None:
        schema = """
        CREATE TABLE IF NOT EXISTS task_dependencies (
            project_id TEXT NOT NULL,
            task_id TEXT NOT NULL,
            depends_on_task_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY(task_id, depends_on_task_id),
            FOREIGN KEY(project_id) REFERENCES projects(project_id) ON DELETE CASCADE,
            FOREIGN KEY(task_id) REFERENCES tasks(task_id) ON DELETE CASCADE,
            FOREIGN KEY(depends_on_task_id) REFERENCES tasks(task_id) ON DELETE RESTRICT,
            CHECK(task_id <> depends_on_task_id)
        );
        CREATE INDEX IF NOT EXISTS idx_task_dependencies_project ON task_dependencies(project_id, task_id);

        CREATE TABLE IF NOT EXISTS task_checkpoints (
            checkpoint_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            task_id TEXT NOT NULL,
            label TEXT NOT NULL,
            state_json TEXT NOT NULL,
            scene_fingerprint TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(project_id) REFERENCES projects(project_id) ON DELETE CASCADE,
            FOREIGN KEY(task_id) REFERENCES tasks(task_id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_task_checkpoints_task ON task_checkpoints(project_id, task_id, created_at DESC);

        CREATE TABLE IF NOT EXISTS modeling_plans (
            plan_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            task_id TEXT,
            title TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('proposed','approved','executing','completed','rejected','failed','cancelled')),
            plan_json TEXT NOT NULL,
            approved_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(project_id) REFERENCES projects(project_id) ON DELETE CASCADE,
            FOREIGN KEY(task_id) REFERENCES tasks(task_id) ON DELETE SET NULL
        );
        CREATE INDEX IF NOT EXISTS idx_modeling_plans_project ON modeling_plans(project_id, updated_at DESC);

        CREATE TABLE IF NOT EXISTS execution_runs (
            run_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            plan_id TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('started','verified','failed','rolled_back','needs_review')),
            before_fingerprint TEXT,
            after_fingerprint TEXT,
            result_json TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            FOREIGN KEY(project_id) REFERENCES projects(project_id) ON DELETE CASCADE,
            FOREIGN KEY(plan_id) REFERENCES modeling_plans(plan_id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_execution_runs_project ON execution_runs(project_id, started_at DESC);
        """
        with self._db() as conn:
            conn.executescript(schema)

    def _ensure_project(self, conn: sqlite3.Connection, project_id: str) -> None:
        row = conn.execute("SELECT 1 FROM projects WHERE project_id=?", (project_id,)).fetchone()
        if not row:
            raise KeyError("Project tidak ditemukan di database memori: " + project_id)

    def _validate_task(self, conn: sqlite3.Connection, project_id: str, task_id: str) -> None:
        row = conn.execute("SELECT 1 FROM tasks WHERE project_id=? AND task_id=?", (project_id, task_id)).fetchone()
        if not row:
            raise KeyError("Task tidak ditemukan atau bukan milik project ini: " + task_id)

    def set_dependencies(self, project_id: str, task_id: str, dependencies: Iterable[str]) -> None:
        deps = list(dict.fromkeys(str(item) for item in dependencies))
        if task_id in deps:
            raise ValueError("Task tidak boleh bergantung pada dirinya sendiri.")
        with self._db() as conn:
            self._ensure_project(conn, project_id)
            self._validate_task(conn, project_id, task_id)
            for dep in deps:
                self._validate_task(conn, project_id, dep)
            # Detect a cycle if any proposed dependency already depends (transitively) on this task.
            for dep in deps:
                stack = [dep]
                seen: set[str] = set()
                while stack:
                    current = stack.pop()
                    if current == task_id:
                        raise ValueError("Dependency akan membentuk siklus.")
                    if current in seen:
                        continue
                    seen.add(current)
                    rows = conn.execute(
                        "SELECT depends_on_task_id FROM task_dependencies WHERE project_id=? AND task_id=?",
                        (project_id, current),
                    ).fetchall()
                    stack.extend(row[0] for row in rows)
            conn.execute("DELETE FROM task_dependencies WHERE project_id=? AND task_id=?", (project_id, task_id))
            for dep in deps:
                conn.execute(
                    "INSERT INTO task_dependencies(project_id,task_id,depends_on_task_id,created_at) VALUES(?,?,?,?)",
                    (project_id, task_id, dep, _now()),
                )

    def get_task_graph(self, project_id: str) -> list[dict[str, Any]]:
        with self._db() as conn:
            self._ensure_project(conn, project_id)
            rows = conn.execute(
                "SELECT t.task_id,t.title,t.status,d.depends_on_task_id "
                "FROM tasks t LEFT JOIN task_dependencies d ON d.task_id=t.task_id AND d.project_id=t.project_id "
                "WHERE t.project_id=? ORDER BY t.created_at,t.task_id", (project_id,),
            ).fetchall()
        grouped: dict[str, dict[str, Any]] = {}
        for row in rows:
            item = grouped.setdefault(row["task_id"], {"task_id": row["task_id"], "title": row["title"], "status": row["status"], "depends_on": []})
            if row["depends_on_task_id"]:
                item["depends_on"].append(row["depends_on_task_id"])
        return list(grouped.values())

    def add_checkpoint(self, project_id: str, task_id: str, label: str, state: dict[str, Any], scene_fingerprint: str | None = None) -> str:
        if not label.strip():
            raise ValueError("Label checkpoint wajib diisi.")
        checkpoint_id = _id("ckpt")
        with self._db() as conn:
            self._ensure_project(conn, project_id)
            self._validate_task(conn, project_id, task_id)
            conn.execute(
                "INSERT INTO task_checkpoints VALUES(?,?,?,?,?,?,?)",
                (checkpoint_id, project_id, task_id, label.strip(), _dump(state), scene_fingerprint, _now()),
            )
        return checkpoint_id

    def list_checkpoints(self, project_id: str, task_id: str, limit: int = 20) -> list[dict[str, Any]]:
        with self._db() as conn:
            self._ensure_project(conn, project_id)
            rows = conn.execute(
                "SELECT * FROM task_checkpoints WHERE project_id=? AND task_id=? ORDER BY created_at DESC LIMIT ?",
                (project_id, task_id, max(1, min(limit, 100))),
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["state"] = json.loads(item.pop("state_json"))
            result.append(item)
        return result

    def save_plan(self, project_id: str, title: str, plan: dict[str, Any], task_id: str | None = None) -> str:
        plan_id = str(plan.get("plan_id") or _id("plan"))
        now = _now()
        with self._db() as conn:
            self._ensure_project(conn, project_id)
            if task_id:
                self._validate_task(conn, project_id, task_id)
            conn.execute(
                "INSERT INTO modeling_plans(plan_id,project_id,task_id,title,status,plan_json,approved_at,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (plan_id, project_id, task_id, title.strip(), "proposed", _dump(plan), None, now, now),
            )
        return plan_id

    def get_plan(self, project_id: str, plan_id: str) -> dict[str, Any] | None:
        with self._db() as conn:
            row = conn.execute("SELECT * FROM modeling_plans WHERE project_id=? AND plan_id=?", (project_id, plan_id)).fetchone()
        if not row:
            return None
        item = dict(row)
        item["plan"] = json.loads(item.pop("plan_json"))
        return item

    def set_plan_status(self, project_id: str, plan_id: str, status: str) -> None:
        allowed = {"proposed", "approved", "executing", "completed", "rejected", "failed", "cancelled"}
        if status not in allowed:
            raise ValueError("Status plan tidak valid: " + status)
        now = _now()
        with self._db() as conn:
            cursor = conn.execute(
                "UPDATE modeling_plans SET status=?,approved_at=CASE WHEN ?='approved' THEN ? ELSE approved_at END,updated_at=? "
                "WHERE project_id=? AND plan_id=?",
                (status, status, now, now, project_id, plan_id),
            )
            if cursor.rowcount == 0:
                raise KeyError("Plan tidak ditemukan: " + plan_id)

    def start_execution(self, project_id: str, plan_id: str, before_fingerprint: str | None = None) -> str:
        run_id = _id("run")
        with self._db() as conn:
            self._ensure_project(conn, project_id)
            plan = conn.execute("SELECT status FROM modeling_plans WHERE project_id=? AND plan_id=?", (project_id, plan_id)).fetchone()
            if not plan or plan["status"] != "approved":
                raise ValueError("Plan belum disetujui atau tidak ditemukan.")
            conn.execute(
                "INSERT INTO execution_runs(run_id,project_id,plan_id,status,before_fingerprint,after_fingerprint,result_json,started_at,finished_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (run_id, project_id, plan_id, "started", before_fingerprint, None, "{}", _now(), None),
            )
            conn.execute("UPDATE modeling_plans SET status='executing',updated_at=? WHERE plan_id=?", (_now(), plan_id))
        return run_id

    def finish_execution(self, project_id: str, run_id: str, status: str, result: dict[str, Any], after_fingerprint: str | None = None) -> None:
        if status not in {"verified", "failed", "rolled_back", "needs_review"}:
            raise ValueError("Status execution tidak valid.")
        with self._db() as conn:
            row = conn.execute("SELECT plan_id FROM execution_runs WHERE project_id=? AND run_id=?", (project_id, run_id)).fetchone()
            if not row:
                raise KeyError("Execution run tidak ditemukan: " + run_id)
            conn.execute(
                "UPDATE execution_runs SET status=?,after_fingerprint=?,result_json=?,finished_at=? WHERE run_id=?",
                (status, after_fingerprint, _dump(result), _now(), run_id),
            )
            # Any unverified/partial execution is locked as failed; never offer
            # automatic replay of a plan that may have partially changed Blender.
            plan_status = "completed" if status == "verified" else "failed"
            conn.execute("UPDATE modeling_plans SET status=?,updated_at=? WHERE plan_id=?", (plan_status, _now(), row["plan_id"]))

    def list_plans(self, project_id: str, limit: int = 30) -> list[dict[str, Any]]:
        with self._db() as conn:
            self._ensure_project(conn, project_id)
            rows = conn.execute(
                "SELECT plan_id,task_id,title,status,created_at,updated_at FROM modeling_plans "
                "WHERE project_id=? ORDER BY created_at DESC LIMIT ?",
                (project_id, max(1, min(limit, 100))),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_checkpoints_for_project(self, project_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self._db() as conn:
            self._ensure_project(conn, project_id)
            rows = conn.execute(
                "SELECT * FROM task_checkpoints WHERE project_id=? ORDER BY created_at DESC LIMIT ?",
                (project_id, max(1, min(limit, 200))),
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["state"] = json.loads(item.pop("state_json"))
            items.append(item)
        return items

    def list_execution_runs(self, project_id: str, limit: int = 20) -> list[dict[str, Any]]:
        with self._db() as conn:
            rows = conn.execute("SELECT * FROM execution_runs WHERE project_id=? ORDER BY started_at DESC LIMIT ?", (project_id, max(1, min(limit, 100)))).fetchall()
        output = []
        for row in rows:
            item = dict(row)
            item["result"] = json.loads(item.pop("result_json"))
            output.append(item)
        return output
