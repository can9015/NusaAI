# Pemberitahuan sumber dan lisensi

Paket Nusantara AI ini tidak menyertakan salinan dokumentasi Blender hasil unduhan atau source repository Blender MCP. Sinkronisasi dokumentasi dilakukan dari host resmi `docs.blender.org` ketika pengguna menjalankan perintah `nusantara-ai sync-docs`.

## Sumber resmi dan atribusi

- Blender Manual: halaman lisensi resmi menyatakan konten manual, kecuali materi yang dikecualikan, tersedia di bawah CC BY-SA 4.0. Atribusi yang disarankan: “The Blender [version] Manual by the Blender Documentation Team is licensed under CC-BY-SA v4.0.” Ikuti pengecualian untuk logo, merek dagang, ikon, source code dan Python scripts. https://docs.blender.org/manual/en/5.3/copyright.html
- Blender Developer Documentation: halaman lisensinya menyebut CC BY-SA 4.0 dengan pengecualian serupa dan meminta atribusi Developer Documentation Team. https://developer.blender.org/docs/license/
- Blender Python API 5.3 menyediakan arsip dokumentasi HTML offline. Halaman landing yang dipakai synchronizer: https://docs.blender.org/api/5.3/ . Jangan menyimpulkan lisensi semua item API atau contoh kode hanya dari lisensi software Blender; manifest sinkronisasi menyimpan pernyataan sumber dan lisensi spesifik yang diketahui.
- Blender software sendiri dilisensikan GPL; lisensi software tidak otomatis berlaku untuk semua konten website/dokumentasi. https://www.blender.org/about/license/

## Prinsip implementasi

1. Simpan URL halaman sumber, URL arsip, SHA-256 arsip, versi dokumentasi, waktu sync, atribusi dan catatan lisensi di manifest lokal.
2. Jangan distribusikan ulang dokumentasi atau contoh kode hasil sinkronisasi tanpa memeriksa lisensi item terkait.
3. Jangan memasukkan dokumentasi unduhan, arsip ZIP, database, file .blend, token, atau `.env` ke Git.
4. Sumber komunitas/third-party harus disertai lisensi dan atribusi masing-masing sebelum diindeks sebagai trusted evidence.
   a
