from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from knowledge_brain import KnowledgeBase

from .config import Settings
from .docs_sync import sync_official_docs
from .engine import AgentEngine
from .cognitive_core import run_cognitive_evaluation
from .retrieval import HybridRetriever, OllamaEmbedder
from .memory_recovery import (
    audit_memory_database,
    import_historical_snapshot,
    initialize_memory_database,
    import_recovery_manifest,
    preview_recovery_manifest,
    preview_snapshot,
)


def read_multiline_prompt(input_fn=input, output_fn=print) -> str:
    """Read one prompt using explicit delimiters or a trailing backslash."""
    first = input_fn("\nKamu> ")
    if first.strip().startswith("/"):
        return first.strip()

    if first.strip() == '"""':
        output_fn('Mode multiline aktif. Akhiri dengan satu baris berisi tiga tanda kutip: """')
        lines: list[str] = []
        while True:
            line = input_fn("... ")
            if line.strip() == '"""':
                return "\n".join(lines).strip()
            lines.append(line)

    first_line = first.rstrip()
    if first_line.endswith("\\"):
        lines = [first_line[:-1].rstrip()]
        while True:
            line = input_fn("... ")
            clean_line = line.rstrip()
            if clean_line.endswith("\\"):
                lines.append(clean_line[:-1].rstrip())
                continue
            lines.append(line)
            return "\n".join(lines).strip()

    return first.strip()


def _print(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, default=str))


def cmd_sync(args: argparse.Namespace, settings: Settings) -> int:
    kinds = ["api", "manual"] if args.kind == "both" else [args.kind]
    for kind in kinds:
        result = sync_official_docs(
            version=args.version,
            kind=kind,
            root=settings.knowledge_sources_dir,
            max_download_bytes=settings.max_doc_download_bytes,
            max_files=settings.max_archive_files,
            max_uncompressed_bytes=settings.max_archive_uncompressed_bytes,
        )
        print(f"[SYNC] {kind}: {result.files_extracted} files -> {result.extracted_to}")
        kb = KnowledgeBase(settings.knowledge_db)
        try:
            report = kb.index_path(result.extracted_to, version=f"Blender {args.version} {kind.upper()}")
            pruned = kb.prune_missing_sources(result.extracted_to)
            _print({"sync": result.__dict__, "index": report, "prune": pruned})
        finally:
            kb.close()
    return 0


def cmd_index(args: argparse.Namespace, settings: Settings) -> int:
    kb = KnowledgeBase(settings.knowledge_db)
    try:
        report = kb.index_path(args.path, version=args.version)
        pruned = kb.prune_missing_sources(args.path) if Path(args.path).is_dir() else {"removed_sources": 0, "paths": []}
        _print({"index": report, "prune": pruned})
    finally:
        kb.close()
    return 0


def _make_retriever(settings: Settings, kb: KnowledgeBase) -> HybridRetriever:
    embedder = OllamaEmbedder(settings.ollama_base_url, settings.embedding_model) if settings.semantic_enabled else None
    return HybridRetriever(kb, embedder=embedder, version=f"Blender {settings.blender_version}")


def cmd_search(args: argparse.Namespace, settings: Settings) -> int:
    kb = KnowledgeBase(settings.knowledge_db)
    try:
        retriever = _make_retriever(settings, kb)
        _print({"query": args.query, "hits": retriever.search(args.query, top_k=args.top_k), "semantic": retriever.stats()})
    finally:
        kb.close()
    return 0


def cmd_doctor(settings: Settings) -> int:
    kb = KnowledgeBase(settings.knowledge_db)
    try:
        retriever = _make_retriever(settings, kb)
        result = {"stats": kb.stats(), "api_reference_coverage": kb.api_reference_coverage(version=f"Blender {settings.blender_version}"), "semantic": retriever.stats()}
        _print(result)
        coverage = result["api_reference_coverage"]
        return 0 if coverage.get("verified_signatures", 0) == coverage.get("required", 0) else 2
    finally:
        kb.close()


def cmd_memory_audit(settings: Settings) -> int:
    report = audit_memory_database(settings.memory_db, settings.project_id)
    _print(report)
    return 0 if report.get("safe_to_open") else 2


def cmd_cognitive_audit() -> int:
    report = run_cognitive_evaluation()
    _print(report)
    return 0 if report.get("offline_suite_passed") else 2


def cmd_memory_init(args: argparse.Namespace, settings: Settings) -> int:
    if not args.confirm_new:
        print("Tidak ada perubahan. Jalankan dengan --confirm-new hanya untuk membuat database baru yang memang belum ada.")
        _print(audit_memory_database(settings.memory_db, settings.project_id))
        return 0
    report = initialize_memory_database(
        settings.memory_db, settings.project_id, settings.project_name, confirmed=True,
    )
    _print(report)
    return 0


def cmd_memory_import_snapshot(args: argparse.Namespace, settings: Settings) -> int:
    report = audit_memory_database(settings.memory_db, settings.project_id)
    if not report.get("safe_to_open"):
        _print({"status": "blocked", "reason": "Database tidak lolos audit read-only.", "audit": report})
        return 2
    preview = preview_snapshot(args.path)
    _print({"mode": "commit" if args.confirm else "dry_run", "project_id": settings.project_id, "source_ref": args.source_ref, "preview": preview})
    if not args.confirm:
        print("DRY RUN: tidak ada database yang diubah. Tambahkan --confirm setelah memeriksa sumber dan preview.")
        return 0
    result = import_historical_snapshot(
        settings.memory_db, settings.project_id, args.path,
        source_ref=args.source_ref, confirmed=True,
    )
    _print(result)
    return 0


def cmd_memory_import_manifest(args: argparse.Namespace, settings: Settings) -> int:
    report = audit_memory_database(settings.memory_db, settings.project_id)
    if not report.get("safe_to_open"):
        _print({"status": "blocked", "reason": "Database tidak lolos audit read-only.", "audit": report})
        return 2
    preview = preview_recovery_manifest(args.path, settings.project_id)
    _print({"mode": "commit" if args.confirm else "dry_run", "preview": preview})
    if not args.confirm:
        print("DRY RUN: tidak ada database yang diubah. Periksa status dan isi manifest sebelum menambahkan --confirm.")
        return 0
    result = import_recovery_manifest(
        settings.memory_db, settings.project_id, args.path, confirmed=True,
    )
    _print(result)
    return 0


async def run_interactive(settings: Settings) -> int:
    engine = AgentEngine(settings)
    try:
        status = await engine.connect()
        print("=" * 76)
        print("NUSANTARA AI — FULL LOCAL ENGINE")
        print(f"Model: {settings.model} | Project: {settings.project_id}")
        print(f"Blender MCP tools: {len(status['mcp_tools'])} | READ-ONLY: {engine.read_only}")
        print("Perintah: /help /status /memory /newchat /readonly on|off /execute PLAN_ID /reject PLAN_ID /knowledge /exit")
        print("Cognitive Core: persistent conversation + plan critic; audit: uv run nusantara-ai cognitive-audit")
        print('Multiline: ketik """ pada baris sendiri, tulis prompt, lalu tutup dengan """; atau gunakan \\ di akhir baris.')
        print("Scope modeling awal: box/blockout dan road strip. Aset kompleks belum dieksekusi otomatis.")
        print("=" * 76)
        while True:
            try:
                text = read_multiline_prompt()
            except (EOFError, KeyboardInterrupt):
                print("\n[INPUT] Prompt dibatalkan.")
                continue
            if not text:
                continue
            lower = text.casefold()
            if lower in {"/exit", "/quit", "/keluar"}:
                break
            if lower in {"/help", "/bantuan"}:
                print("Perintah: /status, /memory, /newchat, /knowledge, /readonly on|off, /execute PLAN_ID, /reject PLAN_ID, /exit")
                print('Multiline: ketik """ pada baris sendiri, tulis prompt pada baris berikutnya, lalu tutup dengan """ .')
                continue
            if lower == "/status":
                _print(engine.status())
                continue
            if lower == "/memory":
                print(engine.memory.build_context_packet(settings.project_id, max_chars=9000))
                _print(engine.memory_ext.get_task_graph(settings.project_id))
                continue
            if lower == "/newchat":
                conversation_id = engine.start_new_conversation()
                print(f"[CONVERSATION] Thread baru aktif: {conversation_id}. Riwayat thread lama tetap tersimpan.")
                continue
            if lower == "/readonly on":
                engine.set_read_only(True)
                print("[SAFETY] READ-ONLY aktif.")
                continue
            if lower == "/readonly off":
                engine.set_read_only(False)
                print("[SAFETY] READ-ONLY nonaktif. Eksekusi tetap memerlukan /execute PLAN_ID dan jawaban YA.")
                continue
            if lower == "/knowledge":
                kb = KnowledgeBase(settings.knowledge_db)
                try:
                    _print({"stats": kb.stats(), "coverage": kb.api_reference_coverage()})
                finally:
                    kb.close()
                continue
            if lower.startswith("/reject "):
                plan_id = text.split(maxsplit=1)[1]
                engine.reject_plan(plan_id)
                print("Plan ditolak; task dibatalkan dan scene tidak berubah.")
                continue
            if lower.startswith("/execute "):
                plan_id = text.split(maxsplit=1)[1]
                if engine.read_only:
                    print("READ-ONLY aktif. Jalankan /readonly off terlebih dahulu jika memang ingin mengeksekusi.")
                    continue
                record = engine.memory_ext.get_plan(settings.project_id, plan_id)
                if not record:
                    print("Plan tidak ditemukan.")
                    continue
                print(json.dumps(record["plan"], ensure_ascii=False, indent=2))
                answer = input("Ketik YA untuk menyetujui seluruh operation pada plan ini: ").strip()
                if answer != "YA":
                    print("Tidak disetujui. Scene tidak diubah.")
                    continue
                try:
                    result = await engine.approve_and_execute(plan_id, confirmed=True)
                    _print(result)
                except Exception as exc:
                    print(f"[EXECUTION ERROR] {type(exc).__name__}: {exc}")
                continue

            try:
                result = await engine.chat(text)
                if result.get("intent"):
                    reason = result.get("intent_reason", "classified")
                    print(f"\n[INTENT] {result['intent']} | {reason}")
                if result["kind"] == "plan":
                    print("\nNusantara AI:\n" + result["answer"])
                    _print(result["plan"])
                    print(f"\nUntuk mengeksekusi setelah meninjau plan: /readonly off lalu /execute {result['plan']['plan_id']}")
                else:
                    print("\nNusantara AI:\n" + result["answer"])
            except Exception as exc:
                print(f"[AGENT ERROR] {type(exc).__name__}: {exc}")
    finally:
        await engine.close()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nusantara-ai", description="Nusantara AI universal local agent engine")
    sub = parser.add_subparsers(dest="command")
    sync = sub.add_parser("sync-docs", help="Unduh dokumentasi resmi Blender dari docs.blender.org")
    sync.add_argument("--version", default="5.3")
    sync.add_argument("--kind", choices=["api", "manual", "both"], default="both")
    index = sub.add_parser("index", help="Indeks file dokumentasi lokal")
    index.add_argument("--path", default=None)
    index.add_argument("--version", default="Blender 5.3")
    search = sub.add_parser("search", help="Cari dokumentasi lokal")
    search.add_argument("query", nargs="+")
    search.add_argument("--top-k", type=int, default=6)
    sub.add_parser("doctor", help="Periksa kesehatan Knowledge Brain")
    sub.add_parser("cognitive-audit", help="Evaluasi deterministik Cognitive Core v1 tanpa Blender/Ollama")
    sub.add_parser("memory-audit", help="Audit database Memory Brain tanpa membuat/mengubah database")
    memory_init = sub.add_parser("memory-init", help="Buat database baru hanya jika path target belum ada")
    memory_init.add_argument("--confirm-new", action="store_true", help="Konfirmasi membuat database baru tanpa menimpa file")
    memory_snapshot = sub.add_parser("memory-import-snapshot", help="Import snapshot scene historis dengan provenance")
    memory_snapshot.add_argument("--path", required=True, help="Path file JSON snapshot")
    memory_snapshot.add_argument("--source-ref", required=True, help="Asal snapshot, misalnya commit Git dan path")
    memory_snapshot.add_argument("--confirm", action="store_true", help="Backup database lalu import; tanpa flag hanya dry-run")
    memory_manifest = sub.add_parser("memory-import-manifest", help="Pulihkan decision/task dari manifest terverifikasi")
    memory_manifest.add_argument("--path", required=True, help="Path manifest JSON")
    memory_manifest.add_argument("--confirm", action="store_true", help="Backup database lalu import; tanpa flag hanya dry-run")
    embeddings = sub.add_parser("embeddings", help="Bangun indeks semantic opsional melalui Ollama")
    embeddings.add_argument("--limit", type=int, default=0)
    embeddings.add_argument("--batch-size", type=int, default=24)
    sub.add_parser("run", help="Jalankan agent terminal interaktif")
    sub.add_parser("serve", help="Jalankan universal local API untuk desktop UI")
    args = parser.parse_args(argv)
    settings = Settings()
    settings.ensure_directories()

    if args.command == "sync-docs":
        return cmd_sync(args, settings)
    if args.command == "index":
        path = args.path or str(settings.knowledge_sources_dir)
        return cmd_index(argparse.Namespace(path=path, version=args.version), settings)
    if args.command == "search":
        return cmd_search(argparse.Namespace(query=" ".join(args.query), top_k=args.top_k), settings)
    if args.command == "doctor":
        return cmd_doctor(settings)
    if args.command == "cognitive-audit":
        return cmd_cognitive_audit()
    if args.command == "memory-audit":
        return cmd_memory_audit(settings)
    if args.command == "memory-init":
        return cmd_memory_init(args, settings)
    if args.command == "memory-import-snapshot":
        return cmd_memory_import_snapshot(args, settings)
    if args.command == "memory-import-manifest":
        return cmd_memory_import_manifest(args, settings)
    if args.command == "embeddings":
        if not settings.embedding_model:
            print("Set NUSA_EMBED_MODEL terlebih dahulu, misalnya model embedding yang sudah di-pull di Ollama.", file=sys.stderr)
            return 2
        kb = KnowledgeBase(settings.knowledge_db)
        try:
            retriever = _make_retriever(settings, kb)
            _print(retriever.build_embedding_index(limit=args.limit, batch_size=args.batch_size))
        finally:
            kb.close()
        return 0
    if args.command == "run":
        return asyncio.run(run_interactive(settings))
    if args.command == "serve":
        from .desktop_server import main as serve_main
        return serve_main()
    if args.command is None:
        parser.print_help()
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
