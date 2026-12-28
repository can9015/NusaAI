# Nusantara AI — Paket Fondasi Terpadu v1.0.0

Paket ini adalah migrasi modular dari repository privat `can9015/NusaAI`, branch `main`, baseline commit `f47e7386bb1da14588bcc27d63751b83dc2590bf` yang diaudit pada 28 Desember 2026. Paket source menyatukan fondasi Reasoning, Knowledge, Memory, Planner, Execution, Verification, dan Flutter Windows local client.

## Isi utama

- `NusantaraAI/agent/`: Python engine, CLI, MCP bridge, online docs synchronizer, SQLite FTS5, exact API registry, optional semantic search, evidence validator, memory extensions, planner, fixed-template execution, verifier, loopback desktop API, dan 80 unit tests.
- `NusantaraAI/desktop_app/`: Flutter Windows chat client dan local API service connector.
- `.vscode/tasks.json`: task untuk review Git; tidak melakukan commit/push otomatis.
- `THIRD_PARTY_NOTICES_ID.md`: sumber dan lisensi dokumentasi.

## Data lama yang harus dipertahankan

Paket sengaja tidak menyertakan data runtime lokal agar database pengguna tidak tertimpa. Pada instalasi, pertahankan tanpa dipindahkan/dihapus:

- `NusantaraAI/agent/runtime/nusantara_memory.sqlite3`
- `NusantaraAI/agent/runtime/blender_knowledge.sqlite3`
- `NusantaraAI/agent/knowledge_sources/`
- `NusantaraAI/agent/latest_scene_facts.json`
- `NusantaraAI/blender_mcp/` (checkout eksternal yang menghubungkan MCP ke Blender)

Default Project ID tetap `nusantara-test`, agar keputusan `Pertahankan AI_Test_Foundation` dan task `Tambahkan jalur akses` tetap terbaca.

## Cara migrasi

Ikuti `NusantaraAI/agent/MIGRATION_GUIDE_ID.md` secara berurutan. Untuk daftar kandidat file lama yang dapat diarsipkan setelah acceptance test, lihat `NusaAI_UNUSED_FILES_SUMMARY_ID.md` dan `NusantaraAI/agent/FILE_CLEANUP_ID.md`. Kerjakan di branch `feature/nusantara-engine-v1`, backup database terlebih dahulu, lalu salin folder source dari paket ke workspace. Jangan menghapus fallback/legacy sampai acceptance test lokal selesai.

## Batas kemampuan rilis

Ini adalah fondasi terpadu versi 1.0, bukan klaim bahwa seluruh jenis modeling Blender sudah selesai. Execution allow-list saat ini hanya menyediakan `create_box` dan `create_road_strip`. Rumah/arsitektur detail, pohon/vegetasi, terrain, material/shader, UV, rigging/animasi, dan Geometry Nodes belum dieksekusi otomatis karena belum memiliki generator serta verifier yang lengkap. Permintaan campuran tidak diturunkan diam-diam menjadi box atau jalan.

READ-ONLY aktif secara default. Setiap eksekusi memerlukan mode mutasi yang dinyalakan secara sadar, plan valid yang belum stale, dan persetujuan eksplisit. Eksekutor hanya menjalankan template Python tetap, bukan kode bebas dari Qwen. Partial failure mengunci plan sebagai `needs_review`; tidak ada rollback otomatis.

## Validasi paket

Pada container build, 78 unit tests lulus, `compileall` lulus, CLI help dapat diimpor, dan SQLite FTS5 tersedia. Belum dilakukan live end-to-end test terhadap Blender 5.3.1 + Blender MCP pada PC pengguna, dan Flutter Windows belum dibuild dalam lingkungan ini. Langkah smoke test workstation ada di migration guide.
