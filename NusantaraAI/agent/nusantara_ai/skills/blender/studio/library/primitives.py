"""Bentuk dasar yang dipakai semua model."""

CODE = '''import bpy, math
from mathutils import Vector
try:
    bpy.ops.ed.undo_push(message="Sebelum OnoAI")
except Exception:
    pass
col = bpy.data.collections.new("ONO_Model")
bpy.context.scene.collection.children.link(col)
_col = col  # dipakai pembungkus, tidak terpengaruh kode model
def _mesh(nama, titik, sisi, m):
    me = bpy.data.meshes.new(nama)
    me.from_pydata(titik, [], sisi)
    me.materials.append(m)
    o = bpy.data.objects.new(nama, me)
    _col.objects.link(o)
    return o
mesh = _mesh
def box(nama, pusat, ukuran, m):
    x, y, z = pusat
    a, b, c = (u / 2 for u in ukuran)
    v = [(x+i*a, y+j*b, z+k*c) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
    return _mesh(nama, v, [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)], m)
def silinder(nama, pusat, radius, tinggi, m, sisi=24, radius_atas=None):
    x, y, z = pusat
    atas = radius if radius_atas is None else radius_atas
    v = [(x+r*math.cos(i*math.tau/sisi), y+r*math.sin(i*math.tau/sisi), z+h)
         for r, h in ((radius, -tinggi/2), (atas, tinggi/2)) for i in range(sisi)]
    f = [(i, (i+1)%sisi, sisi+(i+1)%sisi, sisi+i) for i in range(sisi)]
    return _mesh(nama, v, f + [tuple(range(sisi))[::-1], tuple(range(sisi, 2*sisi))], m)
def bola(nama, pusat, radius, m, skala=(1, 1, 1), sisi=24, cincin=12):
    v, f = [], []
    for j in range(cincin+1):
        a = math.pi*j/cincin
        for i in range(sisi):
            b = i*math.tau/sisi
            v.append(tuple(p + radius*s*k for p, s, k in zip(pusat, skala,
                     (math.sin(a)*math.cos(b), math.sin(a)*math.sin(b), -math.cos(a)))))
    for j in range(cincin):
        for i in range(sisi):
            p, q = j*sisi+i, j*sisi+(i+1)%sisi
            f.append((p, q, q+sisi, p+sisi))
    o = _mesh(nama, v, f, m)
    for poly in o.data.polygons:
        poly.use_smooth = True
    return o
'''
