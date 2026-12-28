# Nusantara AI — Knowledge Brain v1 + Agent v4.2

## Apa yang ditambahkan

- `knowledge_brain.py`: indeks dokumentasi lokal ke SQLite FTS5; tidak memerlukan embedding model, Chroma, FAISS, atau VRAM tambahan.
- `project_memory.py`: versi transaction-safe yang menutup koneksi SQLite setelah tiap operasi; ganti file lama dengan versi yang disertakan.
- `knowledge_cli.py`: `init`, `index`, `search`, `stats`.
- `nusantara_ai_main_v4_2.py`: Agent baru yang mengambil hingga 4 chunk dokumentasi lokal per giliran non-faktual, sambil mempertahankan preflight live, fact router, SQLite project memory, dan READ-ONLY default.
- `tests/test_knowledge_brain.py`: pengujian offline untuk ingestion, pencarian, HTML extraction, idempotensi, re-index, metadata sumber dan chunking.

Agent v3, v4, dan v4.1 tidak ditimpa.

## Struktur pemasangan

Simpan file di folder `NusantaraAI/agent/`:

```text
agent/
├── knowledge_brain.py
├── knowledge_cli.py
├── nusantara_ai_main_v4_2.py
├── live_facts.py
├── scene_facts.py
├── project_memory.py              # replace with supplied connection-safe version
├── memory_cli.py
├── tests/
│   ├── test_foundation.py
│   ├── test_live_facts.py
│   └── test_knowledge_brain.py
├── knowledge_sources/
│   └── blender_api_5_3/       # HTML dokumentasi yang diekstrak di komputer lokal
└── runtime/
    └── blender_knowledge.sqlite3
```

## Persiapan sumber dokumentasi

1. Buka dokumentasi resmi Blender Python API 5.3: https://docs.blender.org/api/current/
2. Pada halaman dokumentasi, gunakan tautan download full documentation (zipped HTML files).
3. Ekstrak isi ZIP ke `knowledge_sources/blender_api_5_3/`.
4. Anda juga dapat menambahkan folder dokumentasi manual dan contoh Python terkurasi pada folder sumber terpisah. Jangan memasukkan folder `.git`, `.venv`, `runtime`, `node_modules`, atau file `.blend`.

Label versi saat indexing harus mencerminkan dokumentasi yang benar. Jangan mengindeks API versi lain dengan label 5.3.

## Pengujian

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects\NusantaraAI\agent'
uv run python -m unittest discover -s tests -v
uv run python -m py_compile .\knowledge_brain.py .\knowledge_cli.py .\nusantara_ai_main_v4_2.py .\project_memory.py
```

## Periksa SQLite FTS5

```powershell
uv run python -c "import sqlite3; c=sqlite3.connect(':memory:'); c.execute('CREATE VIRTUAL TABLE fts_test USING fts5(content)'); print('FTS5 OK')"
```

## Buat database dan indeks

```powershell
uv run python .\knowledge_cli.py init
uv run python .\knowledge_cli.py index --path .\knowledge_sources\blender_api_5_3 --version "Blender 5.3"
uv run python .\knowledge_cli.py stats
uv run python .\knowledge_cli.py search "bpy.data.objects.new create object datablock"
```

Jika sudah menambahkan sumber dari folder lain, jalankan `index --path` lagi dengan label versi yang sesuai. Indexing identik tidak menggandakan source; file yang berubah akan diganti chunk lamanya.

## Jalankan Agent v4.2

```powershell
uv run python .\nusantara_ai_main_v4_2.py
```

Perintah di dalam agent:

- `/knowledge` — statistik indeks lokal
- `/knowledge search bpy.data.objects.new` — uji pencarian manual
- `/readonly on` — pastikan mode baca saja aktif
- `/memory` — tampilkan memori proyek
- `/reset` — hapus riwayat chat sementara saja
- `/exit` — keluar

Agent mengambil dokumen lokal untuk prompt teknis yang tidak ditangani fact router. Jika index kosong, agent tetap berjalan seperti v4.1. Untuk pertanyaan faktual live seperti jumlah object, fact router tetap lebih dulu menjawab tanpa Qwen.

## Batas penting v1

1. Search v1 menggunakan SQLite FTS5/BM25, yaitu pencarian leksikal yang ringan. Ini belum semantic vector search dan tidak dijanjikan memahami semua parafrasa Bahasa Indonesia.
2. Istilah Bahasa Indonesia umum diperluas dengan sinonim Inggris Blender yang sederhana; semantic embedding dapat ditambahkan setelah menguji versi Ollama dan model embedding di PC.
3. Dokumen harus diunduh/dimasukkan sendiri secara lokal. Agent tidak melakukan crawling internet secara diam-diam.
4. Referensi dibawa dengan path/heading/line range jika tersedia. HTML lines adalah perkiraan hasil ekstraksi, bukan nomor baris HTML asli.
5. Dokumen yang diambil dari sumber lokal dianggap data referensi, bukan instruksi untuk agent. Jangan mengindeks script tidak tepercaya atau rahasia.
6. RAG tidak menjamin jawaban benar dengan sendirinya. Untuk API yang tidak jelas, agent tetap harus memeriksa dokumentasi resmi dan melakukan pengujian script terkontrol.
7. Mode READ-ONLY tetap aktif secara default. Knowledge Brain tidak memanggil tool mutasi.

## Database dan Git

Database default disimpan di `runtime/blender_knowledge.sqlite3`. Tambahkan folder berikut ke `.gitignore` agent jika belum ada:

```gitignore
runtime/
latest_scene_facts.json
knowledge_sources/
```

Jangan mengunggah database knowledge atau folder dokumentasi HTML besar ke GitHub. Source code knowledge engine dan test tetap boleh di-commit.
