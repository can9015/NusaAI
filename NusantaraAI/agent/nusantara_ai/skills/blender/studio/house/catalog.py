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
             "realistis rea tekstur tektur mcp melalui melalu saja variasi lanjut lanjutkan".split())


def is_house(request: str) -> bool:
    now, _, before = request.lower().partition("\n")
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
    code, titles, x = body.CODE + roofs.CODE, [], 0.0
    for i, key in enumerate(picked):
        name, w, d, kolong, material = TYPES[key]
        roof = asked or ROOFS[(built + i + (built + i) // 3) % 3]
        code += (f'awal = set(col.objects)\nrumah_panggung("{name}", {w}, {d}, {kolong}, {roof}, {material})\n'
                 f'for o in set(col.objects) - awal:\n    o.location.x += {x + w / 2}\n')
        titles.append(f"{name.replace('_', ' ')} atap {roof}")
        x += w + 4
    return code, ", ".join(titles)
