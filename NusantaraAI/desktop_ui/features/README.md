# Folder fitur

Satu fitur = satu folder dengan nama yang sama di dua tempat:

| Bagian | Lokasi |
| --- | --- |
| Python (dipanggil dari jendela) | `desktop_ui/features/<nama_fitur>/` |
| Tampilan (JS dan CSS) | `desktop_ui/web/features/<nama_fitur>/` |

Berkas tampilan harus berada di bawah `web/` karena jendela hanya memuat berkas dari folder itu.

## Menambah fitur baru

1. Buat `features/<nama>/api.py` berisi satu kelas, misalnya `NamaApi`.
2. Tambahkan kelas itu ke `class Api(...)` di `core/api.py`.
3. Buat `web/features/<nama>/` berisi JS dan CSS fitur.
4. Di `web/index.html` tambahkan tombol menu, `<link>` CSS, dan `<script>`.

## Fitur yang ada

- `remove_bg`: panel Remove BG (hapus latar, crop, ganti warna latar, unduh).
  Memakai skill backend `agent/nusantara_ai/skills/remove_bg`.
- `clipboard` (tampilan saja): Ctrl+V gambar ke chat atau Remove BG, dan salin hasil.
- `files`: preview dokumen di sisi kanan (dokumen, gambar, kode, ZIP, slide: preview, edit, salin, unduh).
  Memakai skill backend `agent/nusantara_ai/skills/file`.
- `thinking` (Python saja): teks indikator sesuai konteks permintaan.
- `memory` (Python saja): arsip riwayat lokal untuk ingatan lintas chat (`agent/nusantara_ai/recall.py`).
- `research` (tampilan saja): sumber yang ditelusuri (`agent/nusantara_ai/websearch.py`).
- `icons` (tampilan saja): ikon SVG jenis file dan sumber.
- `update`: ikon di header, panel kanan pembaruan, dan nomor versi di bawah kotak input.
  Sebelum rilis: naikkan `desktop_ui/VERSION` dan tulis catatan di `desktop_ui/UPDATE.md`.
- `prefs`: halaman Appearance, Capabilities, Notifications, Apps, dan fungsi desktopnya (notifikasi, folder unduhan, startup).
- `plugins`: halaman Settings > Plugins (kartu, izin, akun, daftar repo).
- `audit`: plugin GitHub/folder PC, izin, laporan, dan perbaikan. Skill ada di `agent/nusantara_ai/skills/audit` (hanya baca).
- `search` (tampilan saja): dialog Search dengan tab All, Progress, Artifacts, Sessions, Code, Project, Scheduled.
- `i18n`: bahasa tampilan Indonesia/English; teks baru ditambahkan di `dict.js`.
- `guide`: kerapian jawaban dan tombol "Lanjut yang mana?".
- `models`: pemilih model di bawah kotak chat.
