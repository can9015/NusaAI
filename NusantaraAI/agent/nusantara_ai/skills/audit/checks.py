"""Pemeriksaan pasti (tanpa model): hasilnya bisa dibuktikan dari isi berkas."""
from __future__ import annotations

import ast
import json
import re
import tomllib

SECRET = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{32,}|AKIA[0-9A-Z]{16}|"
    r"AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"(?i:password|passwd|secret|api_?key|token)\s*[:=]\s*[\"'][^\"'\s]{8,}[\"'])")
LINE_RULES = (
    (re.compile(r"^(<{7} |>{7} )"), "Tinggi", "Penanda konflik merge masih tertinggal"),
    (re.compile(r"\bverify\s*=\s*False\b"), "Tinggi", "Verifikasi sertifikat TLS dimatikan"),
    (re.compile(r"\bshell\s*=\s*True\b"), "Sedang", "Perintah dijalankan lewat shell; rawan injeksi bila berisi masukan pengguna"),
    (re.compile(r"(?<![\w.])(eval|exec)\s*\("), "Sedang", "eval/exec menjalankan teks sebagai kode"),
    (re.compile(r"^\s*except\s*:"), "Rendah", "except tanpa jenis menelan semua error"),
    (re.compile(r"\b(TODO|FIXME|HACK)\b"), "Rendah", "Catatan pekerjaan yang belum selesai"),
)


def redact(text: str) -> str:
    return SECRET.sub("[RAHASIA DISEMBUNYIKAN]", text)


def check(path: str, content: str) -> list[dict]:
    found: list[dict] = []

    def add(level: str, line: int, message: str) -> None:
        found.append({"level": level, "line": line, "message": message})

    suffix = path.rsplit(".", 1)[-1].lower()
    try:
        if suffix == "py":
            ast.parse(content)
        elif suffix == "json" and not path.rsplit("/", 1)[-1].startswith(("tsconfig", "launch", "settings", "tasks")):
            json.loads(content)
        elif suffix == "toml":
            tomllib.loads(content)
    except SyntaxError as exc:
        add("Tinggi", exc.lineno or 1, f"Kesalahan sintaks: {exc.msg}")
    except (ValueError, RecursionError) as exc:
        add("Tinggi", getattr(exc, "lineno", 1), f"Format {suffix.upper()} tidak valid")
    for number, line in enumerate(content.split("\n"), 1):
        if SECRET.search(line):
            add("Tinggi", number, "Kemungkinan kata sandi atau token tertulis di kode")
        for pattern, level, message in LINE_RULES:
            if pattern.search(line) and (suffix == "py" or level != "Sedang"):
                add(level, number, message)
        if len(found) >= 25:
            break
    return found
