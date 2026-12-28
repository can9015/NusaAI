# Laporan Validasi Paket Nusantara AI v1.0.0

## Yang benar-benar dijalankan pada lingkungan build

- 80 unit test Python: **lulus** (`Ran 80 tests`, `OK`).
- `python -m compileall -q .`: **lulus**.
- `python -m nusantara_ai --help`: **lulus**.
- SQLite FTS5: telah diuji pada lingkungan build.
- Tidak ada database runtime, token, `.env`, arsip dokumentasi, `.blend`, `.venv`, atau source checkout Blender MCP yang disertakan dalam paket.

## Belum diuji pada workstation pengguna

- `uv sync` dan resolver dependency pada Windows + Python 3.10.9.
- Koneksi aktual ke Blender 5.3.1 melalui add-on Blender Lab MCP di komputer pengguna.
- Planner dengan proses Ollama/Qwen yang sedang terpasang pada komputer pengguna.
- Eksekusi box/road pada salinan file `.blend` terpisah dan verifikasi pasca-eksekusi.
- Flutter `pub get`, Windows runner generation, `flutter run -d windows`, dan `flutter build windows --release`.

Karena itu paket ini adalah **integrated engine foundation release candidate** yang sudah lulus unit tests, bukan klaim bahwa seluruh integrasi workstation atau seluruh jenis modeling sudah selesai.

## Scope operasional

Execution allow-list hanya `create_box` dan `create_road_strip`. READ-ONLY default ON. Generator menggunakan template Python terbatas, bukan kode bebas dari Qwen. Detail object lama dibandingkan sebelum/sesudah eksekusi sejauh tersedia dari MCP. Partial failure mengunci plan untuk pemeriksaan manual; rollback otomatis belum disediakan.
