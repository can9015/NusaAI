from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import uuid
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx


ALLOWED_HOSTS = {"docs.blender.org"}


@dataclass
class SyncResult:
    kind: str
    version: str
    page_url: str
    archive_url: str
    archive_path: str
    extracted_to: str
    sha256: str
    files_extracted: int
    total_uncompressed_bytes: int
    license_name: str
    attribution: str


class _AnchorParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            self.links.append((self._href, " ".join(self._text).strip()))
            self._href = None
            self._text = []


def _check_official_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError("URL dokumen harus HTTPS dan berasal dari docs.blender.org.")


def discover_offline_zip(page_url: str, client: httpx.Client) -> str:
    _check_official_url(page_url)
    response = client.get(page_url, follow_redirects=True)
    response.raise_for_status()
    _check_official_url(str(response.url))
    parser = _AnchorParser()
    parser.feed(response.text)
    candidates: list[tuple[int, str]] = []
    for href, text in parser.links:
        absolute = urljoin(str(response.url), href)
        parsed = urlparse(absolute)
        if parsed.path.lower().endswith(".zip"):
            _check_official_url(absolute)
            score = 0
            label = text.casefold()
            if "full documentation" in label or "zipped html" in label:
                score += 10
            if "download" in label:
                score += 5
            candidates.append((score, absolute))
    if not candidates:
        raise RuntimeError("Link arsip ZIP offline tidak ditemukan pada halaman resmi: " + page_url)
    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_extract_html_zip(
    archive_path: Path,
    destination: Path,
    *,
    max_files: int = 30000,
    max_uncompressed_bytes: int = 2 * 1024 * 1024 * 1024,
) -> tuple[int, int]:
    destination.mkdir(parents=True, exist_ok=True)
    files_extracted = 0
    total_size = 0
    allowed_extensions = {".html", ".htm", ".txt", ".css", ".js", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".woff", ".woff2"}
    with zipfile.ZipFile(archive_path) as archive:
        infos = archive.infolist()
        if len(infos) > max_files:
            raise ValueError("Arsip memiliki terlalu banyak entry; ekstraksi dihentikan.")
        for info in infos:
            normalized_name = info.filename.replace("\\", "/")
            member = PurePosixPath(normalized_name)
            if (member.is_absolute() or ".." in member.parts or not member.parts
                    or (member.parts and ":" in member.parts[0])
                    or normalized_name.startswith("//")):
                raise ValueError("Arsip berisi path berbahaya: " + info.filename)
            if info.is_dir():
                continue
            unix_mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(unix_mode):
                raise ValueError("Arsip mengandung symbolic link; ekstraksi ditolak.")
            if member.suffix.lower() not in allowed_extensions:
                continue
            total_size += info.file_size
            if total_size > max_uncompressed_bytes:
                raise ValueError("Ukuran ekstraksi melewati batas yang dikonfigurasi.")
            if info.compress_size and info.file_size / info.compress_size > 500:
                raise ValueError("Rasio kompresi arsip tidak wajar; ekstraksi dihentikan.")
            output_path = destination.joinpath(*member.parts)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info, "r") as src, output_path.open("wb") as dst:
                copied = 0
                while True:
                    chunk = src.read(1024 * 1024)
                    if not chunk:
                        break
                    copied += len(chunk)
                    if copied > info.file_size or copied > max_uncompressed_bytes:
                        raise ValueError("Ukuran file ekstraksi tidak sesuai metadata ZIP.")
                    dst.write(chunk)
            files_extracted += 1
    return files_extracted, total_size


def sync_official_docs(
    *,
    version: str,
    kind: str,
    root: Path,
    max_download_bytes: int = 750 * 1024 * 1024,
    max_files: int = 30000,
    max_uncompressed_bytes: int = 2 * 1024 * 1024 * 1024,
) -> SyncResult:
    """Download the official Blender offline HTML ZIP for API or Manual docs.

    The ZIP URL is discovered from the official versioned docs landing page; no
    guessed archive URL is hard-coded.
    """
    if not re.fullmatch(r"\d+\.\d+", version):
        raise ValueError("Versi harus berbentuk major.minor, misalnya 5.3.")
    if kind == "api":
        page_url = f"https://docs.blender.org/api/{version}/"
        license_name = "Periksa pemberitahuan lisensi pada sumber API; tidak diasumsikan GPL atau CC BY-SA hanya dari lisensi software Blender."
        attribution = "Blender Foundation / Blender API Documentation; pertahankan URL halaman sumber."
    elif kind == "manual":
        page_url = f"https://docs.blender.org/manual/en/{version}/"
        license_name = "CC BY-SA 4.0 (kecuali materi yang secara eksplisit dikecualikan pada halaman lisensi)."
        attribution = f"The Blender {version} Manual by the Blender Documentation Team, licensed under CC-BY-SA v4.0."
    else:
        raise ValueError("kind harus 'api' atau 'manual'.")

    root = root.expanduser().resolve()
    source_root = root / f"blender_{kind}_{version.replace('.', '_')}"
    archive_dir = root / "_archives"
    archive_dir.mkdir(parents=True, exist_ok=True)
    source_root.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / f"blender_{kind}_{version.replace('.', '_')}.zip"

    timeout = httpx.Timeout(connect=20.0, read=120.0, write=60.0, pool=30.0)
    headers = {"User-Agent": "NusantaraAI-KnowledgeSync/1.0 (local Blender documentation indexer)"}
    with httpx.Client(timeout=timeout, headers=headers) as client:
        archive_url = discover_offline_zip(page_url, client)
        temp_path = archive_path.with_suffix(".zip.part")
        written = 0
        try:
            with client.stream("GET", archive_url, follow_redirects=True) as response:
                response.raise_for_status()
                _check_official_url(str(response.url))
                length = int(response.headers.get("Content-Length", "0") or "0")
                if length and length > max_download_bytes:
                    raise ValueError(f"Arsip melebihi batas unduhan ({length} bytes).")
                with temp_path.open("wb") as handle:
                    for chunk in response.iter_bytes(1024 * 1024):
                        written += len(chunk)
                        if written > max_download_bytes:
                            raise ValueError("Unduhan melewati batas ukuran yang dikonfigurasi.")
                        handle.write(chunk)
            os.replace(temp_path, archive_path)
        finally:
            temp_path.unlink(missing_ok=True)

    archive_hash = _sha256_file(archive_path)
    staging = root / (source_root.name + ".staging-" + uuid.uuid4().hex[:8])
    backup = root / (source_root.name + ".previous-" + uuid.uuid4().hex[:8])
    try:
        files_count, uncompressed = safe_extract_html_zip(
            archive_path,
            staging,
            max_files=max_files,
            max_uncompressed_bytes=max_uncompressed_bytes,
        )
        result = SyncResult(
            kind=kind,
            version=version,
            page_url=page_url,
            archive_url=archive_url,
            archive_path=str(archive_path),
            extracted_to=str(source_root),
            sha256=archive_hash,
            files_extracted=files_count,
            total_uncompressed_bytes=uncompressed,
            license_name=license_name,
            attribution=attribution,
        )
        manifest = asdict(result)
        manifest["synced_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        (staging / "_nusaai_sync_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        if source_root.exists():
            os.replace(source_root, backup)
        try:
            os.replace(staging, source_root)
        except Exception:
            if backup.exists() and not source_root.exists():
                os.replace(backup, source_root)
            raise
    finally:
        if staging.exists():
            # Only remove the temporary directory created by this sync operation.
            import shutil
            shutil.rmtree(staging, ignore_errors=True)
    return result
