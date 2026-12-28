# Ringkasan file Nusantara AI yang tidak lagi dipakai

Daftar lengkap dan perintah inspeksi ada di `NusantaraAI/agent/FILE_CLEANUP_ID.md`.

## Jangan hapus sekarang

Database `runtime`, folder `knowledge_sources`, snapshot JSON, `.env`, `uv.lock` sebelum `uv sync`, folder external `NusantaraAI/blender_mcp`, serta Agent v3/v4 fallback harus tetap ada selama migrasi.

## Kandidat arsip setelah Engine v1 diterima

File dari baseline `main` yang fungsinya digantikan modul v5:

- `nusantara_ai_main_v1_backup.py`
- `nusantara_ai_main_v2.py`
- `nusantara_ai_main_v2_backup.py`
- `nusantara_ai_main_v3.py` (duplikat lama yang diketahui pada baseline audit)
- `test_blender_tool.py` (uji MCP tunggal lama dengan path absolut)
- `src/agent/` (package placeholder; entrypoint lamanya tidak berfungsi)

Versi fallback Agent v3/v4 yang lain hanya boleh diarsipkan setelah penerimaan lokal berhasil. Gunakan `Test-Path` dan `git status` sebelum memindahkan file. Pindahkan dulu ke `legacy/`; jangan langsung hapus permanen.
