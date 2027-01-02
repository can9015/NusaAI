"""Memilih ukuran dan atap. Permintaan berikutnya otomatis mendapat desain yang berbeda."""
from __future__ import annotations

import re

from . import body, roofs

# kunci: (nama, lebar, panjang, tinggi kolong, bahan atap)
TYPES = {"pesagi": ("Lamban_Pesagi", 8, 8, 1.8, "IJUK"), "balak": ("Lamban_Balak", 9, 15, 2.0, "IJUK"),
         "modern": ("Lamban_Modern", 7, 12, 2.4, "METAL")}
ROOFS = ("limas", "tumpang", "pelana")
HOUSE = re.compile(r"rumah panggung|lamban|pesagi|sai ?batin")
# kata yang tidak menyebut benda baru, sehingga topik diambil dari pesan sebelumnya
FILLER = set("buat buatkan bikin lagi langsung di ke blender ya model 3d dengan desain yang berbeda beda lain dan "
             "jangan tumpuk ditumpuk object objek sebelumnya sebelah sebelahnya mantap tolong satu 1 2 3 semi "
             "realistis rea ukuran besar kecil lebih yg rumah panggung tekstur tektur mcp melalui melalu saja variasi lanjut lanjutkan".split())


EDIT = re.compile(r"\b(ubah|ganti|edit|pindah\w*|geser|putar|perbesar|perkecil|warnai|animasi\w*|perbaiki|rapikan)")


GABUNG = '''def gabung(bagian, nama):
    kelompok = {}
    for o in sorted(bagian, key=lambda o: o.name):
        kelompok.setdefault(o.data.materials[0], []).append(o)
    hasil = []
    for m, daftar in kelompok.items():
        titik, sisi = [], []
        for o in daftar:
            awal = len(titik)
            titik += [tuple(v.co) for v in o.data.vertices]
            sisi += [[awal + i for i in p.vertices] for p in o.data.polygons]
            data = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.meshes.remove(data)
        hasil.append(mesh(nama + "_" + m.name[4:], titik, sisi, m))
    return hasil
'''


def is_house(request: str) -> bool:
    now, _, before = request.lower().partition("\n")
    if EDIT.search(now):
        return False  # mengubah yang sudah ada ditangani model AI, bukan membuat rumah baru
    if HOUSE.search(now):
        return True
    return set(re.findall(r"\w+", now)) <= FILLER and bool(HOUSE.search(before))


def house_code(request: str, built: int = 0) -> tuple[str, str] | None:
    """built = jumlah model yang sudah ada di scene."""
    if not is_house(request):
        return None
    now = request.lower().split("\n")[0]
    picked = [k for k in TYPES if re.search(rf"\b{k}\b", now)]
    if not picked and re.search(r"\b(3|tiga|semua|ketiga\w*)\b", now):
        picked = list(TYPES)
    if not picked:
        picked = [list(TYPES)[built % 3]]
    asked = next((r for r in ROOFS if re.search(rf"\b{r}\b", now)), "")
    scale, size = 1.0, ""
    if re.search(r"\bkecil\b", now):
        scale, size = 0.75, " kecil"
    elif re.search(r"\bbesar\b", now):
        scale, size = 1.3, " besar"
    elif re.search(r"\bukuran\b", now):
        scale, size = (1.3, " besar") if built % 2 else (0.75, " kecil")
    code, titles, x = body.CODE + roofs.CODE + GABUNG, [], 0.0
    for i, key in enumerate(picked):
        name, w, d, kolong, material = TYPES[key]
        w, d, kolong = round(w * scale, 2), round(d * scale, 2), round(kolong * max(scale, 0.9), 2)
        roof = asked or ROOFS[(built + i + (built + i) // 3) % 3]
        code += (f'awal = set(col.objects)\nrumah_panggung("{name}", {w}, {d}, {kolong}, {roof}, {material})\n'
                 f'for o in gabung(set(col.objects) - awal, "{name}"):\n    o.location.x += {x + w / 2}\n')
        titles.append(f"{name.replace('_', ' ')} atap {roof}{size}")
        x += w + 4
    return code, ", ".join(titles)
