"""Command-line utilities for Nusantara AI project memory."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from project_memory import ProjectMemory
from scene_facts import load_scene_facts
from nusantara_ai.config import Settings
from nusantara_ai.memory_recovery import audit_memory_database, initialize_memory_database


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Nusantara AI Project Memory Engine")
    parser.add_argument("--project-id", default=None, help="ID unik untuk setiap project Blender (default dari Settings)")
    parser.add_argument("--project-name", default=None, help="Nama tampilan project")
    parser.add_argument("--db", default=None, help="Path database SQLite opsional")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Buat/daftarkan project memory secara eksplisit")
    init.add_argument("--confirm-new", action="store_true", help="Wajib jika file database belum ada")

    snapshot = sub.add_parser("snapshot", help="Validasi dan simpan latest_scene_facts.json")
    snapshot.add_argument("--file", default="latest_scene_facts.json", help="Path JSON snapshot")
    snapshot.add_argument("--keep-duplicate", action="store_true", help="Simpan walau fingerprint sama dengan snapshot terakhir")

    sub.add_parser("status", help="Tampilkan statistik memory project")

    context = sub.add_parser("context", help="Tampilkan paket konteks untuk Qwen")
    context.add_argument("--max-chars", type=int, default=8000)

    decision = sub.add_parser("decision", help="Simpan keputusan desain")
    decision.add_argument("--category", required=True)
    decision.add_argument("--title", required=True)
    decision.add_argument("--content", required=True)
    decision.add_argument("--status", choices=["proposed", "approved", "rejected"], default="proposed")

    task = sub.add_parser("task", help="Tambahkan task proyek")
    task.add_argument("--title", required=True)
    task.add_argument("--description", default="")

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    settings = Settings()
    project_id = project_id or settings.project_id
    project_name = project_name or settings.project_name
    db_path = Path(args.db).expanduser().resolve() if args.db else settings.memory_db

    if args.command == "init":
        if not db_path.is_file():
            if not args.confirm_new:
                parser.error("Database belum ada. Tambahkan --confirm-new untuk membuat database baru secara eksplisit.")
            initialize_memory_database(
                db_path, project_id, project_name, confirmed=True,
            )
        else:
            audit = audit_memory_database(db_path)
            if not audit.get("safe_to_open"):
                parser.error("Database yang sudah ada tidak lolos audit; tidak akan ditimpa atau dibuat ulang.")
            memory = ProjectMemory(db_path)
            memory.ensure_project(project_id, project_name)
        memory = ProjectMemory(db_path)
        memory.add_event(project_id, "project_initialized", "Project memory diinisialisasi/didaftarkan secara eksplisit.")
        print("[OK] Project memory siap.")
        print(json.dumps(memory.status(project_id), ensure_ascii=False, indent=2))
        return 0

    audit = audit_memory_database(db_path, project_id)
    if not audit.get("safe_to_open"):
        parser.error(
            "Memory database tidak ditemukan/tidak sehat/project tidak terdaftar. "
            "Tidak ada database baru yang dibuat. Jalankan nusantara-ai memory-audit."
        )
    memory = ProjectMemory(db_path)

    if args.command == "snapshot":
        path = Path(args.file)
        facts = load_scene_facts(path)
        result = memory.save_scene_snapshot(
            args.project_id, facts, store_duplicate=args.keep_duplicate
        )
        print("[OK] Snapshot lolos validasi.")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print(f"[OK] Scene: {facts.get('scene', {}).get('name')}")
        print(f"[OK] Blender: {facts.get('blender_version')}")
        print(f"[OK] Objects: {len(facts.get('objects', []))}")
        return 0

    if args.command == "status":
        print(json.dumps(memory.status(args.project_id), ensure_ascii=False, indent=2))
        return 0

    if args.command == "context":
        print(memory.build_context_packet(args.project_id, max_chars=args.max_chars))
        return 0

    if args.command == "decision":
        decision_id = memory.add_decision(
            args.project_id,
            category=args.category,
            title=args.title,
            content=args.content,
            status=args.status,
            source="user",
        )
        print(f"[OK] Keputusan tersimpan: {decision_id}")
        return 0

    if args.command == "task":
        task_id = memory.add_task(
            args.project_id,
            title=args.title,
            description=args.description,
        )
        print(f"[OK] Task tersimpan: {task_id}")
        return 0

    parser.error("Perintah tidak dikenal.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
