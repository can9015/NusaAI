from __future__ import annotations

import argparse
import json
from pathlib import Path

from knowledge_brain import KnowledgeBase

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB = BASE_DIR / "runtime" / "blender_knowledge.sqlite3"


def main() -> int:
    parser = argparse.ArgumentParser(description="Nusantara AI local Blender Knowledge Brain (SQLite FTS5)")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="Lokasi database knowledge SQLite")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="Buat/periksa database knowledge")
    index = sub.add_parser("index", help="Indeks file dokumentasi/sumber lokal")
    index.add_argument("--path", required=True, help="File atau folder sumber")
    index.add_argument("--version", default=None, help="Label versi dokumentasi, mis. Blender 5.3")
    index.add_argument("--max-files", type=int, default=20_000)
    search = sub.add_parser("search", help="Cari referensi lokal")
    search.add_argument("query", nargs="+", help="Kata kunci pencarian")
    search.add_argument("--top-k", type=int, default=5)
    sub.add_parser("stats", help="Statistik indeks")
    sub.add_parser("doctor", help="Periksa cakupan halaman API inti Blender")
    args = parser.parse_args()

    kb = KnowledgeBase(args.db)
    try:
        if args.command == "init":
            result = {"status": "ok", "database": str(kb.db_path), "message": "SQLite FTS5 knowledge database siap."}
        elif args.command == "index":
            result = kb.index_path(args.path, version=args.version, max_files=args.max_files)
        elif args.command == "search":
            hits = kb.search(" ".join(args.query), top_k=args.top_k)
            result = {"query": " ".join(args.query), "hits": hits}
        elif args.command == "stats":
            result = kb.stats()
        elif args.command == "doctor":
            result = {"stats": kb.stats(), "api_reference_coverage": kb.api_reference_coverage()}
        else:
            parser.error("Perintah tidak dikenal")
            return 2
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
        if args.command == "index" and result.get("errors"):
            return 1
        return 0
    finally:
        kb.close()


if __name__ == "__main__":
    raise SystemExit(main())
