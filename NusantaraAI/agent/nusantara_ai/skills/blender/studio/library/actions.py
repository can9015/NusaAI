"""Animasi dan hapus. Hanya object buatan OnoAI yang disentuh."""
from __future__ import annotations

import re

# kata: awalan nama object di Blender
NAMES = {"rumah": "Lamban", "rumput": "ONO_rumput", "bunga": "ONO_bunga", "kelapa": "ONO_kelapa", "pisang": "ONO_pisang",
         "pohon": "ONO_pohon", "ayam": "ONO_ayam", "sapi": "ONO_sapi", "kambing": "ONO_kambing", "orang": "ONO_orang",
         "motor": "ONO_motor", "mobil": "ONO_mobil", "gerobak": "ONO_gerobak", "meja": "ONO_meja", "kursi": "ONO_kursi",
         "pagar": "ONO_pagar", "sumur": "ONO_sumur", "tiang lampu": "ONO_tiang", "sungai": "ONO_sungai|ONO_tepi",
         "genangan": "ONO_genangan", "jalan": "ONO_jalan|ONO_aspal|ONO_lubang|ONO_marka", "tanah": "ONO_tanah"}
MOVABLE = ("orang", "motor", "mobil", "gerobak", "ayam", "sapi", "kambing", "kelapa", "pisang", "pohon")
DELETE = re.compile(r"\b(hapus|hilangkan|buang)\b")
ANIMATE = re.compile(r"\b(animasi\w*|gerakkan|bergerak|berjalan)\b")
ORBIT = re.compile(r"\b(kamera\s+(keliling|berputar|memutar)|(putar|putarkan)\s+kamera)\b")


def plan(request: str) -> tuple[str, str] | None:
    now = re.sub(r"\bpohon (?=kelapa|pisang)", "", request.lower().split("\n")[0])
    found = [k for k in NAMES if re.search(rf"\b{k}\b", now)]
    if DELETE.search(now):
        if not found and not re.search(r"\bsemua\b", now):
            return None
        pattern = "|".join(NAMES[k] for k in found) if found else "ONO_|Lamban"
        return HAPUS + f'hapus("{pattern}")\n', "hapus " + (", ".join(found) or "semua model OnoAI")
    orbit = bool(ORBIT.search(now))
    moving = [k for k in found if k in MOVABLE]
    animate = bool(ANIMATE.search(ORBIT.sub("", now)))  # "kamera berputar" saja bukan animasi benda
    if not orbit and not animate:
        return None
    code, titles = GERAK, []
    if animate:
        keys = moving or list(MOVABLE)
        code += f"gerakkan({keys!r})\n"
        titles.append("animasi " + (", ".join(moving) or "isi scene"))
    if orbit:
        code += "kamera_keliling()\n"
        titles.append("kamera keliling")
    return code, ", ".join(titles)


HAPUS = '''import re
def hapus(pola):
    for o in list(bpy.context.scene.objects):
        if re.match(pola, o.name) and any(c.name.startswith("ONO_Model") for c in o.users_collection):
            bpy.data.objects.remove(o, do_unlink=True)
'''

GERAK = '''AKHIR = 240
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, AKHIR
sc.render.fps = 24
def kunci(o, f, lokasi=None, putar=None):
    if lokasi is not None:
        o.location = lokasi
        o.keyframe_insert("location", frame=f)
    if putar is not None:
        o.rotation_euler = putar
        o.keyframe_insert("rotation_euler", frame=f)
def gerakkan(jenis):
    for nomor, o in enumerate(x for x in list(sc.objects) if x.name.startswith("ONO_")):
        nama = o.name[4:].split(".")[0]
        if nama not in jenis:
            continue
        if "ono_awal" not in o:  # diulang tidak membuat benda makin jauh
            o["ono_awal"] = [*o.location, o.rotation_euler.z]
        x, y, z, arah = o["ono_awal"]
        o.animation_data_clear()
        for f in range(1, AKHIR + 1, 12):
            t = (f - 1) / (AKHIR - 1)
            if nama in ("motor", "mobil", "gerobak"):
                jauh = {"motor": 14, "mobil": 12, "gerobak": 5}[nama]
                kunci(o, f, (x + jauh * t, y, z))
            elif nama in ("kelapa", "pisang", "pohon"):
                kunci(o, f, putar=(0.035 * math.sin(t * 6 * math.pi + nomor), 0, arah))
            else:  # orang dan hewan berjalan bolak-balik
                s = math.sin(t * 2 * math.pi)
                maju = math.cos(t * 2 * math.pi) >= 0
                kunci(o, f, (x + 2 * s, y, z + 0.05 * (f // 12 % 2)), (0, 0, 0 if maju else math.pi))
def kamera_keliling():
    benda = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == "MESH" and o.visible_get() for c in o.bound_box]
    if not benda:
        return
    tengah = (Vector(map(min, zip(*benda))) + Vector(map(max, zip(*benda)))) / 2
    jauh = max((p - tengah).length for p in benda) * 2.4
    cam = bpy.data.objects.get("ONO_kamera")
    if not cam:
        cam = bpy.data.objects.new("ONO_kamera", bpy.data.cameras.new("ONO_kamera"))
        col.objects.link(cam)
        sc.camera = cam
    cam.animation_data_clear()
    cam.data.clip_end = jauh * 10
    sebelum = None
    for i in range(17):
        a = i * math.tau / 16 - math.pi / 2
        pos = tengah + Vector((math.cos(a), math.sin(a), 0.55)) * jauh
        q = (tengah - pos).to_track_quat("-Z", "Y")
        sebelum = q.to_euler("XYZ", sebelum) if sebelum else q.to_euler()
        kunci(cam, 1 + i * (AKHIR - 1) // 16, pos, sebelum)
'''
