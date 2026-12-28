# File Cleanup — Nusantara AI

Penghapusan dilakukan setelah Engine v1 lolos smoke test di komputer Windows. Jangan menghapus data proyek, database, dokumentasi offline, atau Blender MCP external.

## Tetap dipakai — jangan hapus

| File/folder | Alasan |
|---|---|
| `nusantara_ai/` | Paket modular engine v1: sync, registry, retrieval, evidence, planner, execution, verification, desktop API |
| `api_reference_catalog.py` | Referensi API inti terkurasi dan jawaban deterministik |
| `knowledge_brain.py` | SQLite FTS5 existing yang sudah ditingkatkan; database knowledge lama dipakai |
| `project_memory.py` | Memori proyek lama yang dipertahankan; SQLite existing tidak diganti |
| `scene_facts.py`, `live_facts.py` | Fakta scene historis dan live MCP |
| `runtime/` | Berisi SQLite memori/knowledge, backup database, plan/checkpoint/execution logs |
| `knowledge_sources/` | Dokumentasi Blender yang sudah diunduh dan diekstrak |
| `latest_scene_facts.json` | Snapshot yang berguna sebagai historis; tidak menjadi sumber fakta live |
| `../blender_mcp/` | Source external Blender MCP yang saat ini digunakan untuk koneksi ke Blender |
| `.python-version` | Mengunci Python project ke toolchain yang telah diuji |
| `check_blender_mcp.py` | Diagnostik independen untuk menguji koneksi MCP saat terjadi masalah |
| `tests/` | Semua unit tests dan regresi |

## Ganti dengan versi paket, jangan hapus fungsinya

- `knowledge_brain.py` → ganti dengan versi paket yang memiliki provenance dan pruning sumber stale.
- `project_memory.py` → ganti dengan versi paket yang menutup koneksi SQLite dengan benar.
- `.gitignore` di agent → ganti dengan versi paket yang mengabaikan `.env`, runtime, dokumentasi, arsip dan SQLite.
- `.vscode/tasks.json` → ganti dengan versi review/push yang memperbaiki regex blocklist.
- `pyproject.toml` → ganti; entry point lama `agent = "agent:main"` menunjuk placeholder yang hanya mencetak Hello.

## Arsipkan dahulu; hapus setelah Engine v1 diterima

Berdasarkan tree `main` pada commit audit `f47e7386bb1da14588bcc27d63751b83dc2590bf`, file berikut adalah legacy/duplikat atau hanya test satu fungsi:

- `nusantara_ai_main_v1_backup.py`
- `nusantara_ai_main_v2.py`
- `nusantara_ai_main_v2_backup.py`
- `nusantara_ai_main_v3.py` (sebelumnya identik dengan isi `nusantara_ai_main.py` pada commit yang diaudit)
- `test_blender_tool.py` (uji tunggal dengan alamat MCP absolut; fungsinya digantikan oleh `nusantara_ai/blender_mcp.py` dan tests)
- `src/agent/` (package placeholder; `__init__.py` hanya mencetak Hello dan tidak menyediakan `main` untuk entry point lama)

Jika file ada pada workspace lokal Anda, arsipkan ke `legacy/` sebelum dihapus. Gunakan `Test-Path` sebelum perintah remove. Jangan menghapus file yang ternyata telah berubah atau berisi pekerjaan baru.

## Keep as fallback for now

- `nusantara_ai_main.py` (Agent v3)
- `nusantara_ai_main_v4.py`
- `nusantara_ai_main_v4_1.py`
- `nusantara_ai_main_v4_2.py`
- `nusantara_ai_main_v4_3.py`
- `nusantara_ai_main_v4_4.py` (jika file dari sesi percakapan masih ada di lokal)

Pertahankan sampai acceptance tests Agent v5 berhasil di Blender 5.3.1 dan Flutter Windows. Sesudah itu pindahkan ke `legacy/agent_versions/` atau hapus dalam commit cleanup terpisah.

## PowerShell: inventaris legacy dulu

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects\NusantaraAI\agent'
$legacy = @(
  'nusantara_ai_main_v1_backup.py',
  'nusantara_ai_main_v2.py',
  'nusantara_ai_main_v2_backup.py',
  'nusantara_ai_main_v3.py',
  'test_blender_tool.py'
)
$legacy | ForEach-Object { [pscustomobject]@{ File = $_; Exists = (Test-Path -LiteralPath $_); Tracked = [bool](git ls-files -- $_) } } | Format-Table -AutoSize
```

## Arsipkan (direkomendasikan) dan hapus hanya setelah smoke tests

```powershell
New-Item -ItemType Directory -Force -Path .\legacy | Out-Null
$toArchive = @('nusantara_ai_main_v1_backup.py','nusantara_ai_main_v2.py','nusantara_ai_main_v2_backup.py','nusantara_ai_main_v3.py','test_blender_tool.py')
foreach ($file in $toArchive) {
  if (Test-Path -LiteralPath $file) { Move-Item -LiteralPath $file -Destination .\legacy\ }
}
```

Untuk `src\agent`, hanya setelah memastikan tidak ada import lain:

```powershell
if (Test-Path .\src\agent) { Get-ChildItem .\src\agent -Force }
```

Jangan jalankan penghapusan permanen sebelum memeriksa diff dan memastikan entry point baru berjalan.

## File yang jangan pernah dihapus sebagai bagian cleanup kode

- `runtime\nusantara_memory.sqlite3`
- `runtime\blender_knowledge.sqlite3`
- seluruh file backup `.bak` sampai database baru diterima
- `knowledge_sources\` serta folder `.previous-*` dari proses sync
- `latest_scene_facts.json` jika masih dibutuhkan untuk pembandingan historis
- `NusantaraAI\blender_mcp\` external checkout


## Rekomendasi penghapusan setelah penerimaan Engine v1

Setelah acceptance test Blender 5.3.1 dan Flutter Windows lulus, arsipkan lalu hapus versi entrypoint eksperimen yang fungsinya sekarang digantikan `nusantara_ai` package. Jangan lakukan di commit yang sama dengan migrasi inti.

Urutan aman:
1. Pastikan branch fitur sudah punya commit migrasi dan backup database di luar working tree.
2. Arsipkan file fallback ke `legacy/agent_versions/`.
3. Jalankan ulang unit tests dan smoke tests.
4. Hapus duplikat/placeholder yang terkonfirmasi tidak lagi dipakai.
5. Periksa `git diff --cached` sebelum commit cleanup.

File runtime, database, dokumentasi unduhan, external MCP, dan backup database bukan file legacy dan tidak boleh dihapus sebagai bagian pembersihan source code.

## Jangan hapus sekarang

Jangan hapus Agent v3/v4 atau uji koneksi MCP pada migrasi pertama. File tersebut menjadi fallback dan bukti regresi sampai engine v5 dan Flutter Windows diterima pada workstation. Database runtime dan dokumentasi tidak boleh masuk dalam daftar penghapusan.
