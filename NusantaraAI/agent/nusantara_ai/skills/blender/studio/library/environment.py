"""Cahaya dan lingkungan low poly. Benda berulang berbagi satu mesh, jadi file tetap ringan."""
from __future__ import annotations

import re

from . import actions

# kata: (kunci, jumlah bawaan)
ITEMS = {"rumput": ("rumput", 500), "bunga": ("bunga", 60), "kelapa": ("kelapa", 4), "pisang": ("pisang", 4),
         "pohon": ("pohon", 5), "ayam": ("ayam", 4), "sapi": ("sapi", 2), "kambing": ("kambing", 3), "sumur": ("sumur", 1),
         "pagar": ("pagar", 12), "tiang lampu|lampu jalan": ("tiang", 3), "orang|karakter|warga": ("orang", 2), "motor": ("motor", 1),
         "mobil": ("mobil", 1), "gerobak|grobak|pedati": ("gerobak", 1), "meja": ("meja", 1), "kursi": ("kursi", 2),
         "tanah": ("tanah", 1), "aspal|aspan|jalan raya": ("aspal", 1), "jalan tanah|jalan berlubang|jalan desa": ("jalan", 1),
         "sungai": ("sungai", 1), "genangan|bercak air": ("genangan", 8)}
LIGHTS = {"malam": "malam", "sore|senja|pagi": "sore", "siang|cahaya|pencahayaan|lighting|lampu|matahari": "siang"}
EDIT = re.compile(r"\b(ubah|ganti|edit|pindah\w*|geser|putar|perbesar|perkecil|warnai|animasi\w*|hapus|perbaiki)")


def plan(request: str) -> tuple[str, str] | None:
    action = actions.plan(request)
    if action:
        return action
    now = re.sub(r"\bpohon (?=kelapa|pisang)", "", request.lower().split("\n")[0])
    light = next((v for k, v in LIGHTS.items() if re.search(rf"\b({k})\b", re.sub(r"tiang lampu|lampu jalan", "", now))), "")
    items = []
    if not EDIT.search(now):
        rest = now
        for words, (key, default) in sorted(ITEMS.items(), key=lambda i: "jalan" not in i[0]):
            found = re.search(rf"(?:(\d+)\s+)?\b({words})\b", rest)
            if found:
                items.append((key, min(int(found[1] or default), 2000)))
                rest = rest.replace(found[0], " ")
    if not items and not light:
        return None
    code = CODE + "".join(f'tambah("{k}", {n})\n' for k, n in items) + (f'cahaya("{light}")\n' if light else "")
    title = ", ".join([f"{k} {n}" if n > 1 else k for k, n in items] + ([f"cahaya {light}"] if light else []))
    return code, title


def wants_house(request: str) -> bool:
    return bool(re.search(r"\b(buat\w*|bikin\w*)\s+(\S+\s+){0,3}?rumah", request.lower().split("\n")[0]))


CODE = r'''import bmesh, random
from mathutils import Matrix
def warna(nama, rgb, kasar=0.9, bercak=False):
    m = bpy.data.materials.get("ONO_" + nama)
    if m:
        return m
    m = mat(nama, rgb, kasar)
    if bercak:
        n, l = m.node_tree.nodes, m.node_tree.links
        b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
        noise, ramp = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
        noise.inputs["Scale"].default_value = 40
        ramp.color_ramp.elements[0].color = (*(c * 0.6 for c in rgb), 1)
        ramp.color_ramp.elements[1].color = (*(min(c * 1.4, 1) for c in rgb), 1)
        l.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m
HIJAU, DAUN = warna("rumput", (0.08, 0.22, 0.03), bercak=True), warna("daun", (0.04, 0.15, 0.03))
BATANG, COKLAT = warna("batang", (0.12, 0.07, 0.03)), warna("tanah", (0.16, 0.09, 0.04), bercak=True)
HITAM, MERAH = warna("hitam", (0.015, 0.015, 0.018), 0.6), warna("merah", (0.35, 0.02, 0.02), 0.4)
PUTIH, KUNING = warna("putih", (0.8, 0.8, 0.75)), warna("kuning", (0.85, 0.55, 0.02))
AIR, ASPAL = warna("air", (0.03, 0.12, 0.18), 0.05), warna("aspal", (0.045, 0.045, 0.05), bercak=True)
# bagian: (bentuk, posisi, ukuran, material, miring)  bentuk: k=kotak s=silinder c=kerucut b=bola
def daun(z, n, panjang, lebar, turun):
    return [("k", (math.cos(a)*panjang/2, math.sin(a)*panjang/2, z), (panjang, lebar, 0.04), DAUN, (0, turun, a))
            for a in (i*math.tau/n for i in range(n))]
def roda(x, y, r, lebar=0.12):
    return ("s", (x, y, r), (2*r, 2*r, lebar), HITAM, (math.pi/2, 0, 0))
BENDA = {
    "rumput": lambda: [("c", (x, y, 0.09), (0.035, 0.035, 0.18), HIJAU, (x*3, y*3, 0))
                       for x, y in ((0, 0), (0.07, 0.04), (-0.06, 0.05), (0.02, -0.07))],
    "bunga": lambda: [("s", (0, 0, 0.14), (0.02, 0.02, 0.28), HIJAU), ("b", (0, 0, 0.3), (0.13, 0.13, 0.07), MERAH),
                      ("b", (0, 0, 0.33), (0.05, 0.05, 0.04), KUNING)],
    "kelapa": lambda: [("c", (0, 0, 3), (0.45, 0.45, 6), BATANG)] + daun(6, 9, 2.8, 0.55, 0.35)
                      + [("b", (x, y, 5.75), (0.3, 0.3, 0.32), HIJAU) for x, y in ((0.2, 0), (-0.1, 0.18), (-0.1, -0.18))],
    "pisang": lambda: [("s", (0, 0, 1.1), (0.22, 0.22, 2.2), HIJAU)] + daun(2.3, 7, 1.5, 0.6, 0.15),
    "pohon": lambda: [("c", (0, 0, 1.5), (0.5, 0.5, 3), BATANG)] + [("b", p, (2.4, 2.4, 2), DAUN)
                      for p in ((0, 0, 3.6), (0.9, 0.3, 3.1), (-0.8, -0.4, 3.2))],
    "ayam": lambda: [("b", (0, 0, 0.28), (0.34, 0.22, 0.24), PUTIH), ("b", (0.18, 0, 0.45), (0.13, 0.12, 0.13), PUTIH),
                     ("c", (0.27, 0, 0.44), (0.06, 0.06, 0.08), KUNING, (0, math.pi/2, 0)),
                     ("b", (0.18, 0, 0.53), (0.08, 0.03, 0.07), MERAH), ("s", (0, 0.05, 0.09), (0.02, 0.02, 0.18), KUNING),
                     ("s", (0, -0.05, 0.09), (0.02, 0.02, 0.18), KUNING)],
    "sapi": lambda: ternak(1.0, COKLAT),
    "kambing": lambda: ternak(0.6, PUTIH),
    "sumur": lambda: [("s", (0, 0, 0.4), (1.3, 1.3, 0.8), BATU), ("s", (0, 0, 0.81), (1.0, 1.0, 0.02), AIR)]
                     + [("k", (x, 0, 1.4), (0.1, 0.1, 1.3), BATANG) for x in (-0.6, 0.6)] + [("c", (0, 0, 2.25), (1.8, 1.8, 0.5), MERAH)],
    "pagar": lambda: [("k", (x, 0, 0.45), (0.08, 0.08, 0.9), BATANG) for x in (-0.75, -0.25, 0.25, 0.75)]
                     + [("k", (0, 0, z), (2, 0.05, 0.08), BATANG) for z in (0.35, 0.7)],
    "tiang": lambda: [("s", (0, 0, 1.8), (0.12, 0.12, 3.6), HITAM), ("b", (0, 0, 3.7), (0.35, 0.35, 0.3), KUNING)],
    "orang": lambda: [("s", (0, y, 0.42), (0.17, 0.17, 0.84), HITAM) for y in (-0.11, 0.11)]
                     + [("c", (0, 0, 1.15), (0.5, 0.4, 0.66), MERAH), ("b", (0, 0, 1.64), (0.28, 0.28, 0.3), BATANG)]
                     + [("s", (0, y, 1.14), (0.1, 0.1, 0.62), MERAH) for y in (-0.28, 0.28)],
    "motor": lambda: [roda(-0.65, 0, 0.3), roda(0.65, 0, 0.3), ("k", (0, 0, 0.55), (0.9, 0.28, 0.3), MERAH),
                      ("k", (-0.2, 0, 0.75), (0.65, 0.24, 0.1), HITAM), ("s", (0.55, 0, 0.7), (0.07, 0.07, 0.8), HITAM, (0, -0.35, 0)),
                      ("s", (0.42, 0, 1.08), (0.05, 0.05, 0.65), HITAM, (math.pi/2, 0, 0))],
    "mobil": lambda: [roda(x, y, 0.34, 0.24) for x in (-1.25, 1.25) for y in (-0.8, 0.8)]
                     + [("k", (0, 0, 0.72), (3.9, 1.65, 0.6), MERAH), ("k", (-0.25, 0, 1.3), (2.1, 1.55, 0.58), MERAH),
                        ("k", (-0.25, 0, 1.33), (1.9, 1.58, 0.38), AIR)],
    "gerobak": lambda: [roda(0, -0.65, 0.4), roda(0, 0.65, 0.4), ("k", (0, 0, 0.7), (1.5, 1.1, 0.4), BATANG),
                        ("k", (1.25, 0.4, 0.7), (1.1, 0.07, 0.07), BATANG), ("k", (1.25, -0.4, 0.7), (1.1, 0.07, 0.07), BATANG)],
    "meja": lambda: [("k", (0, 0, 0.75), (1.4, 0.8, 0.07), BATANG)] + [("k", (x, y, 0.36), (0.07, 0.07, 0.72), BATANG)
                     for x in (-0.62, 0.62) for y in (-0.32, 0.32)],
    "kursi": lambda: [("k", (0, 0, 0.45), (0.45, 0.45, 0.06), BATANG), ("k", (-0.2, 0, 0.75), (0.05, 0.45, 0.55), BATANG)]
                     + [("k", (x, y, 0.22), (0.05, 0.05, 0.44), BATANG) for x in (-0.19, 0.19) for y in (-0.19, 0.19)],
}
def ternak(k, m):
    bagian = [("b", (0, 0, 0.95), (1.7, 0.75, 0.8), m), ("b", (0.95, 0, 1.25), (0.5, 0.4, 0.42), m),
              ("s", (-0.86, 0, 0.9), (0.06, 0.06, 0.7), HITAM)]
    bagian += [("s", (x, y, 0.35), (0.17, 0.17, 0.7), m) for x in (-0.55, 0.55) for y in (-0.22, 0.22)]
    bagian += [("c", (0.95, y, 1.52), (0.09, 0.09, 0.22), HITAM) for y in (-0.14, 0.14)]
    return [(b, tuple(v * k for v in p), tuple(v * k for v in u), w) for b, p, u, w in bagian]
def rakit(nama):
    me = bpy.data.meshes.get("ONO_asset_" + nama)
    if me:
        return me
    me, bm = bpy.data.meshes.new("ONO_asset_" + nama), bmesh.new()
    bahan = []
    for bentuk, pos, ukuran, m, *miring in BENDA[nama]():
        sebelum = set(bm.faces)
        M = Matrix.LocRotScale(Vector(pos), Euler(miring[0] if miring else (0, 0, 0)), Vector(ukuran))
        if bentuk == "k":
            bmesh.ops.create_cube(bm, size=1, matrix=M)
        elif bentuk == "b":
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.5, matrix=M)
        else:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.5, radius2=0.5 if bentuk == "s" else 0.15, depth=1, matrix=M)
        if m not in bahan:
            bahan.append(m)
        for f in set(bm.faces) - sebelum:
            f.material_index = bahan.index(m)
    bm.to_mesh(me)
    bm.free()
    for m in bahan:
        me.materials.append(m)
    return me
from mathutils import Euler
BATU, AIR = warna("batu", (0.22, 0.21, 0.19)), warna("air", (0.03, 0.12, 0.18), 0.05)
bpy.context.view_layer.update()
def batas():
    p = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects
         if o.type == "MESH" and o.visible_get() and not o.get("ono_alas") and o.dimensions.z > 1.5 for c in o.bound_box]
    if not p:
        return (-5, -5, 5, 5)
    return (min(v.x for v in p), min(v.y for v in p), max(v.x for v in p), max(v.y for v in p))
x0, y0, x1, y1 = batas()
def taruh(nama, data, pos, alas=False):
    o = bpy.data.objects.new("ONO_" + nama, data)
    o.location = pos
    o["ono_alas"] = alas
    col.objects.link(o)
    return o
def lempeng(nama, pos, ukuran, m):
    o = box("ONO_" + nama, pos, ukuran, m)
    o["ono_alas"] = True
def tambah(nama, n):
    lx, cx = x1 - x0 + 16, (x0 + x1) / 2
    if nama == "tanah":
        lempeng("tanah", (cx, (y0+y1)/2, -0.11), (lx, y1-y0+24, 0.2), HIJAU)
    elif nama in ("aspal", "jalan"):
        y = y0 - 6
        lempeng(nama, (cx, y, 0.02), (lx, 4, 0.04), ASPAL if nama == "aspal" else COKLAT)
        if nama == "jalan":
            for i in range(14):
                lempeng("lubang", (random.uniform(cx-lx/2+1, cx+lx/2-1), y + random.uniform(-1.4, 1.4), 0.045),
                        (random.uniform(0.3, 0.9), random.uniform(0.2, 0.6), 0.005), HITAM if i % 2 else AIR)
        else:
            for i in range(int(lx//2)):
                lempeng("marka", (cx-lx/2+1+i*2, y, 0.045), (1, 0.12, 0.005), PUTIH)
    elif nama == "sungai":
        lempeng("sungai", (cx, y1 + 8, 0.03), (lx, 5, 0.04), AIR)
        for s in (-2.7, 2.7):
            lempeng("tepi", (cx, y1 + 8 + s, 0.08), (lx, 0.5, 0.18), COKLAT)
    elif nama == "genangan":
        for i in range(n):
            lempeng("genangan", (random.uniform(x0-3, x1+3), random.uniform(y0-4, y0-1), 0.01 + i*0.0005),
                    (random.uniform(0.5, 1.4), random.uniform(0.3, 0.9), 0.005), AIR)
    else:
        data = rakit(nama)
        jauh = 3.5 if nama in ("kelapa", "pohon", "pisang") else 0.5
        for i in range(n):
            for _ in range(30):
                x, y = random.uniform(x0-7, x1+7), random.uniform(y0-(3 if jauh > 1 else 5), y1+6)
                if not (x0-jauh < x < x1+jauh and y0-jauh < y < y1+jauh):
                    break
            if nama == "pagar":  # satu deret rapi di depan
                x, y = x0 - 2 + i * 2, y0 - 2
            elif nama == "tiang":
                x, y = x0 + i * max((x1 - x0) / max(n - 1, 1), 4), y0 - 3.8
            elif nama in ("motor", "mobil", "gerobak", "orang", "meja", "kursi", "ayam"):
                if nama == "ayam":
                    x, y = random.uniform(x0, x1), y0 - random.uniform(1.5, 3)
                else:  # berjajar, tidak menumpuk walau ditambah berkali-kali
                    nomor = sum(1 for o in bpy.context.scene.objects if o.get("ono_jejer"))
                    x, y = x0 + nomor * 4.5, y0 - 3.2
            o = taruh(nama, data, (x, y, 0))
            if nama in ("motor", "mobil", "gerobak", "orang", "meja", "kursi"):
                o["ono_jejer"] = True
            if nama in ("rumput", "bunga", "kelapa", "pisang", "pohon", "ayam", "kambing", "sapi"):
                k = random.uniform(0.8, 1.2)
                o.scale, o.rotation_euler.z = (k, k, k), random.uniform(0, math.tau)
def cahaya(waktu):
    energi, rgb, sudut, langit, kuat = {"siang": (3.5, (1, 0.96, 0.9), 45, (0.55, 0.7, 0.95), 0.8),
        "sore": (2.5, (1, 0.5, 0.2), 78, (0.9, 0.45, 0.25), 0.6), "malam": (0.25, (0.4, 0.55, 1), 35, (0.008, 0.012, 0.035), 1)}[waktu]
    sun = bpy.data.objects.get("ONO_matahari")
    if not sun:
        sun = bpy.data.objects.new("ONO_matahari", bpy.data.lights.new("ONO_matahari", "SUN"))
        col.objects.link(sun)
    sun.data.energy, sun.data.color = energi, rgb
    sun.rotation_euler = (math.radians(sudut), 0, math.radians(-30))
    w = bpy.data.worlds.get("ONO_dunia") or bpy.data.worlds.new("ONO_dunia")
    w.use_nodes = True
    latar = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND")
    latar.inputs["Color"].default_value, latar.inputs["Strength"].default_value = (*langit, 1), kuat
    bpy.context.scene.world = w
    lama = [o for o in bpy.context.scene.objects if o.name.startswith("ONO_lampu")]
    for o in lama:
        o.hide_viewport = o.hide_render = waktu != "malam"
    if waktu == "malam" and not lama:
        for x in (x0 + 1, x1 - 1):
            lampu = taruh("lampu", bpy.data.lights.new("ONO_lampu", "POINT"), (x, y0 - 0.6, 3))
            lampu.data.energy, lampu.data.color = 120, (1, 0.6, 0.25)
'''
