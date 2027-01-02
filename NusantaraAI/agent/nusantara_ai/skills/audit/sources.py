"""Sumber kode yang diaudit. Keduanya hanya bisa membaca."""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MAX_BYTES = 200_000
MAX_LISTED = 3000
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist", ".dart_tool", ".gradle",
             ".idea", "target", "vendor", "runtime", ".next", "bin", "obj"}
CODE_EXT = {".py", ".js", ".ts", ".jsx", ".tsx", ".dart", ".java", ".kt", ".swift", ".c", ".h", ".cpp", ".cs",
            ".go", ".rs", ".php", ".rb", ".sql", ".sh", ".ps1", ".bat", ".cmd", ".html", ".css", ".scss",
            ".json", ".yaml", ".yml", ".toml", ".xml", ".md", ".iss", ".gradle", ".vue", ".svelte", ".txt"}
# berkas rahasia tidak pernah dibaca
SECRET_NAME = re.compile(r"(^\.env($|\.(?!example$))|\.(pem|key|pfx|p12|keystore|jks)$|^id_(rsa|ed25519)|"
                         r"^(credentials?|secrets?)(\.|$)|^service-account.*\.json$|^\.npmrc$|^\.pypirc$)", re.I)


def allowed(path: str, size: int) -> bool:
    parts = path.split("/")
    name = parts[-1]
    if any(p in SKIP_DIRS for p in parts[:-1]) or SECRET_NAME.search(name):
        return False
    if name.endswith((".min.js", ".min.css", ".lock", "-lock.json")):
        return False
    return Path(name).suffix.lower() in CODE_EXT and 0 < size <= MAX_BYTES


def _decode(data: bytes) -> str:
    if b"\x00" in data[:4000]:
        raise ValueError("Berkas biner tidak diaudit.")
    return data.decode("utf-8-sig", "replace").replace("\r\n", "\n")


class LocalSource:
    def __init__(self, root: str):
        self.root = Path(root).resolve()
        if not self.root.is_dir() or self.root.parent == self.root:
            raise ValueError("Folder tidak ditemukan, atau seluruh drive dipilih. Pilih folder proyek.")
        self.label = str(self.root)

    def list(self) -> list[tuple[str, int]]:
        found: list[tuple[str, int]] = []
        for base, dirs, names in os.walk(self.root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not os.path.islink(os.path.join(base, d)))
            for name in sorted(names):
                full = Path(base, name)
                if full.is_symlink():
                    continue
                try:
                    size = full.stat().st_size
                except OSError:
                    continue
                rel = full.relative_to(self.root).as_posix()
                if allowed(rel, size):
                    found.append((rel, size))
                    if len(found) >= MAX_LISTED:
                        return found
        return found

    def read(self, path: str) -> str:
        full = (self.root / path).resolve()
        # tolak "..", jalur absolut, dan tautan yang keluar dari folder yang diizinkan
        if not full.is_relative_to(self.root) or not full.is_file():
            raise ValueError("Berkas di luar folder yang diizinkan.")
        if not allowed(full.relative_to(self.root).as_posix(), full.stat().st_size):
            raise ValueError("Berkas ini tidak boleh atau tidak bisa diaudit.")
        return _decode(full.read_bytes())


def parse_github(url: str) -> tuple[str, str, str]:
    """(pemilik, repo, branch). Branch kosong berarti branch utama."""
    match = re.search(r"github\.com[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/tree/([^\s?#]+?))?/?(?=[\s?#]|$)", url)
    if not match:
        raise ValueError("Alamat GitHub tidak dikenali. Contoh: https://github.com/pemilik/repo")
    return match[1], match[2], match[3] or ""


class _SameHost(urllib.request.HTTPRedirectHandler):
    """Token tidak boleh ikut pindah ke host lain."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).netloc != "api.github.com":
            raise ValueError("GitHub mengalihkan ke alamat lain; dibatalkan demi keamanan token.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class GitHubSource:
    def __init__(self, url: str, token: str = ""):
        self.owner, self.repo, self.ref = parse_github(url)
        self.token = token
        self.label = f"{self.owner}/{self.repo}"

    def _get(self, path: str) -> dict:
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "OnoAI-audit"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        request = urllib.request.Request(f"https://api.github.com/repos/{self.owner}/{self.repo}{path}",
                                         headers=headers)
        try:
            with urllib.request.build_opener(_SameHost).open(request, timeout=20) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            reason = {401: "Token GitHub ditolak.", 403: "Akses ditolak atau batas permintaan GitHub habis.",
                      404: "Repo atau branch tidak ditemukan. Untuk repo privat, hubungkan GitHub di Plugins."}
            raise ValueError(reason.get(exc.code, f"GitHub menjawab HTTP {exc.code}.")) from exc
        except urllib.error.URLError as exc:
            raise ValueError("GitHub tidak terjangkau. Periksa koneksi internet.") from exc

    def list(self) -> list[tuple[str, int]]:
        if not self.ref:
            self.ref = self._get("")["default_branch"]
        commit = self._get("/commits/" + urllib.parse.quote(self.ref))
        tree = self._get(f"/git/trees/{commit['commit']['tree']['sha']}?recursive=1")
        return [(i["path"], i.get("size", 0)) for i in tree["tree"]
                if i.get("type") == "blob" and allowed(i["path"], i.get("size", 0))][:MAX_LISTED]

    def read(self, path: str) -> str:
        if ".." in path.split("/") or not allowed(path, 1):
            raise ValueError("Berkas ini tidak boleh atau tidak bisa diaudit.")
        ref = "?ref=" + urllib.parse.quote(self.ref) if self.ref else ""
        data = self._get("/contents/" + urllib.parse.quote(path) + ref)
        return _decode(base64.b64decode(data.get("content", "")))


def open_source(target: dict) -> LocalSource | GitHubSource:
    if target.get("type") == "local":
        return LocalSource(str(target.get("root", "")))
    if target.get("type") == "github":
        return GitHubSource(str(target.get("url", "")), str(target.get("token", "")))
    raise ValueError("Target audit tidak dikenal.")
