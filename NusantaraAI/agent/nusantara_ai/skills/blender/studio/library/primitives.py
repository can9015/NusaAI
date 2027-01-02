"""Bentuk dasar yang dipakai semua model."""

CODE = '''import bpy, math
from mathutils import Vector
col = bpy.data.collections.new("ONO_Model")
bpy.context.scene.collection.children.link(col)
def mesh(nama, titik, sisi, m):
    me = bpy.data.meshes.new(nama)
    me.from_pydata(titik, [], sisi)
    me.materials.append(m)
    o = bpy.data.objects.new(nama, me)
    col.objects.link(o)
    return o
def box(nama, pusat, ukuran, m):
    x, y, z = pusat
    a, b, c = (u / 2 for u in ukuran)
    v = [(x+i*a, y+j*b, z+k*c) for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
    return mesh(nama, v, [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)], m)
'''
