# Panduan Migrasi Nusantara AI Engine v1 — Bahasa Indonesia

## 1. Baseline repository yang diaudit

Paket disusun dari repository private `can9015/NusaAI`, branch `main`, commit audit:

`f47e7386bb1da14588bcc27d63751b83dc2590bf` — `Update NusaAI 2026-12-28 19:35:54` (28 Desember 2026, WIB).

Paket tidak mengubah GitHub secara otomatis. Integrasikan ke branch fitur terlebih dahulu, jalankan tes lokal, lalu review diff sebelum commit/push.

## 2. Persiapan dan pemeriksaan Git

Buka PowerShell:

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects'
git remote get-url origin
git status --short --branch
git branch --show-current
```

Pastikan remote adalah `https://github.com/can9015/NusaAI.git`.

**Jika `git status --short` menampilkan perubahan lokal yang belum disimpan, berhenti dahulu.** Commit atau backup perubahan tersebut sebelum melanjutkan. Jangan menimpa pekerjaan yang belum di-commit.

Buat/pindah ke branch migrasi:

```powershell
$feature = 'feature/nusantara-engine-v1'
$current = (git branch --show-current).Trim()
if ($current -eq $feature) {
  Write-Host "Sudah berada di $feature"
} elseif (git branch --list $feature) {
  git switch $feature
} else {
  git switch -c $feature
}
```

## 3. Backup database dan snapshot lokal

Jangan jalankan migrasi sebelum menyalin database. Contoh:

```powershell
$agent = 'D:\Webserver\AIProjects\NusantaraAI\agent'
$backup = Join-Path $agent 'runtime\backup_before_v1'
New-Item -ItemType Directory -Force -Path $backup | Out-Null

$files = @(
  'nusantara_memory.sqlite3',
  'blender_knowledge.sqlite3',
  'knowledge_manifest.sqlite3'
)
foreach ($file in $files) {
  $source = Join-Path $agent "runtime\$file"
  if (Test-Path -LiteralPath $source) {
    Copy-Item -LiteralPath $source -Destination (Join-Path $backup $file) -Force
  }
}

$snapshot = Join-Path $agent 'latest_scene_facts.json'
if (Test-Path -LiteralPath $snapshot) {
  Copy-Item -LiteralPath $snapshot -Destination (Join-Path $backup 'latest_scene_facts.json') -Force
}
```

Database berikut harus dipakai kembali, bukan dibuat ulang:

- `runtime\nusantara_memory.sqlite3`
- `runtime\blender_knowledge.sqlite3`
- `runtime\knowledge_manifest.sqlite3` jika sudah ada

Project ID default tetap `nusantara-test`, supaya keputusan `Pertahankan AI_Test_Foundation` dan task `Tambahkan jalur akses` tetap diambil dari database lama.

## 4. Ekstrak dan gabungkan paket source

Ekstrak `NusaAI_Full_Release_v1.0.0.zip` ke folder sementara. Contoh lokasi setelah diekstrak:

`D:\Temp\NusaAI_Full_Release`

Lalu jalankan:

```powershell
$package = 'D:\Temp\NusaAI_Full_Release'
$repo = 'D:\Webserver\AIProjects'

if (-not (Test-Path (Join-Path $package 'NusantaraAI\agent\nusantara_ai\cli.py'))) {
  throw 'Paket tidak ditemukan/struktur tidak sesuai. Jangan lanjut.'
}

robocopy (Join-Path $package 'NusantaraAI') (Join-Path $repo 'NusantaraAI') /E /COPY:DAT /R:2 /W:2 /XD runtime knowledge_sources .venv __pycache__ /XF .env uv.lock latest_scene_facts.json
if ($LASTEXITCODE -ge 8) { throw "Robocopy gagal dengan kode $LASTEXITCODE" }

New-Item -ItemType Directory -Force -Path (Join-Path $repo '.vscode') | Out-Null
Copy-Item (Join-Path $package '.vscode\tasks.json') (Join-Path $repo '.vscode\tasks.json') -Force
Copy-Item (Join-Path $package 'README_ID.md') (Join-Path $repo 'README_ID.md') -Force
Copy-Item (Join-Path $package 'THIRD_PARTY_NOTICES_ID.md') (Join-Path $repo 'THIRD_PARTY_NOTICES_ID.md') -Force
```

Robocopy di atas hanya menyalin/mengganti source yang ada di paket. Ia tidak menghapus file tambahan di workspace. Folder runtime, knowledge_sources, `.venv`, dan snapshot sengaja dikecualikan.

**Jangan** menyalin folder `NusantaraAI\blender_mcp` dari paket (memang tidak disertakan). Pertahankan checkout Blender MCP eksternal yang sudah digunakan:

`D:\Webserver\AIProjects\NusantaraAI\blender_mcp\mcp`

Pertahankan file `.env` lokal bila ada. Paket hanya menyediakan `.env.example`.

## 5. Instal dependensi pada Windows

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects\NusantaraAI\agent'
uv --version
python --version
uv sync
```

`uv sync` akan membuat/memperbarui `.venv` dan `uv.lock` sesuai Python dan indeks paket yang tersedia pada komputer Anda. Paket rilis tidak membawa `.venv` atau `uv.lock` yang dihasilkan pada mesin lain.

Jika menggunakan `.env`, buat hanya jika belum ada:

```powershell
if (-not (Test-Path -LiteralPath '.env')) {
  Copy-Item '.env.example' '.env'
}
```

Jangan mengganti konfigurasi `.env` lama secara otomatis. Default penting:

- `NUSA_AI_MODEL=qwen3.5:4b-q4_K_M`
- `NUSA_BLENDER_VERSION=5.3` (Blender 5.3.1 yang digunakan saat audit)
- `NUSA_AI_PROJECT_ID=nusantara-test`
- `NUSA_READ_ONLY=true`
- MCP directory default relatif: `..\blender_mcp\mcp`
- semantic embedding dinonaktifkan sampai model embedding dipilih eksplisit.

## 6. Jalankan tes sebelum menyentuh Blender

```powershell
uv run python -m unittest discover -s tests -v
uv run python -m compileall -q .
uv run nusantara-ai --help
```

Target paket: **80 unit test lulus**. Jika ada test gagal, jangan menjalankan Agent/Execution; simpan output error untuk audit.

## 7. Sinkronkan dokumentasi resmi Blender 5.3

Jalankan ketika koneksi internet tersedia:

```powershell
uv run nusantara-ai sync-docs --version 5.3 --kind both
uv run nusantara-ai doctor
```

Synchronizer hanya mengambil ZIP dari HTTPS `docs.blender.org`, memeriksa path traversal/symlink/ukuran/rasio kompresi, menghitung SHA-256, dan menyimpan manifest URL/versi/atribusi/catatan lisensi.

Jika folder dokumentasi versi tersebut sudah ada, folder lama akan dipindah ke nama `.previous-*` **setelah** unduhan dan ekstraksi staging berhasil. Jangan hapus backup `.previous-*` sampai hasil indeks baru diperiksa. Database FTS5 yang lama dipakai kembali dan diperbarui secara inkremental.

`doctor` harus menunjukkan empat signature inti API Blender 5.3 terindeks/terverifikasi. Jika belum, hentikan sebelum mengandalkan Planner atau Execution.

## 8. Tes Knowledge/Memory dan jalankan Agent terminal

```powershell
uv run nusantara-ai search "bpy.data.objects.new"
uv run nusantara-ai search "collection.objects.link"
uv run nusantara-ai doctor
uv run nusantara-ai run
```

Di Agent, periksa `/status`, `/memory`, dan ajukan pertanyaan tentang object scene. Pastikan keputusan proyek lama masih muncul. READ-ONLY harus tetap aktif.

Untuk smoke test Planner yang aman, minta rancangan blockout box/jalan. Agent hanya menyimpan plan `proposed`; jangan mengeksekusinya pada tahap penerimaan awal.

## 9. Jalankan Flutter Windows Desktop

Pastikan backend dependencies sudah terpasang dan Blender/MCP add-on aktif bila perlu membaca scene.

Terminal pertama:

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects\NusantaraAI\agent'
uv run nusantara-ai serve
```

Catat token lokal yang dicetak terminal. Jangan membagikannya.

Terminal kedua:

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects\NusantaraAI\desktop_app'
flutter config --enable-windows-desktop
if (-not (Test-Path -LiteralPath '.\windows\runner\main.cpp')) {
  flutter create --platforms=windows .
}
flutter pub get
flutter run -d windows
```

Masukkan URL `http://127.0.0.1:8765` serta token dari backend ke Settings aplikasi. Backend menolak bind selain localhost/loopback; jangan mengeksposnya ke LAN/public network.

Build release:

```powershell
flutter build windows --release
```

## 10. Ruang lingkup Execution Engine v1

Execution saat ini hanya mengizinkan dua template create-only:

- `create_box`
- `create_road_strip`

Rumah detail, pepohonan/vegetasi, terrain, material/shader, UV, rig/animasi, dan Geometry Nodes belum memiliki generator serta verifier operasi-spesifik sehingga tidak dieksekusi. Permintaan campuran tidak boleh diturunkan diam-diam menjadi box atau jalan.

Eksekusi memerlukan mode mutasi yang secara sadar diaktifkan, plan yang belum stale, detail baseline object lama yang lengkap, persetujuan eksplisit, serta verifikasi pasca-eksekusi. Template eksekusi dihasilkan Python; Qwen tidak boleh menyerahkan kode Python bebas untuk dieksekusi. Jika terjadi partial failure, plan dikunci untuk review manual; tidak ada rollback otomatis.

**Jangan uji eksekusi pada scene utama terlebih dahulu.** Lakukan acceptance test pertama menggunakan file `.blend` salinan/scene kosong. Scene saat ini belum tersimpan; simpan salinan project sebelum pengujian mutasi apa pun.

## 11. Review Git

Setelah seluruh tes dan smoke test lulus:

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects'
git status --short --branch
git diff --check
git diff --stat
```

Buka dan tinjau diff. Periksa bahwa tidak ada `.env`, token, `.sqlite3`, `.blend`, dokumentasi hasil unduhan, `.venv`, maupun folder Blender MCP eksternal ikut staged. Baru lakukan commit dan push secara manual setelah setuju.

## 12. Cleanup legacy

Jangan hapus Agent v3/v4 pada migrasi pertama. Ikuti `FILE_CLEANUP_ID.md` setelah Engine v1 lolos acceptance test Blender 5.3.1 dan Flutter Windows. Pengarsipan/penghapusan dilakukan dalam commit terpisah.
