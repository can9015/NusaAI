"""Membungkus kode model: letakkan di sebelah model lama, atur kamera dan lampu, batalkan bila gagal."""
from textwrap import indent

PLACE = '''
sc = bpy.context.scene
cube = bpy.data.objects.get("Cube")
if cube:
    cube.hide_set(True)
    cube.hide_render = True
bpy.context.view_layer.update()
def titik(daftar):
    return [o.matrix_world @ Vector(c) for o in daftar if o.type == "MESH" for c in o.bound_box]
baru = list(_col.objects)
lama = titik(o for o in sc.objects if o not in baru and o.visible_get())
if GESER and lama and titik(baru):
    geser = max(p.x for p in lama) + 4 - min(p.x for p in titik(baru))
    for o in baru:
        if o.parent not in baru:
            o.location.x += geser
    bpy.context.view_layer.update()
semua = lama + titik(baru)
if semua:
    mid = (Vector(map(min, zip(*semua))) + Vector(map(max, zip(*semua)))) / 2
    jauh = max((p - mid).length for p in semua)
    cam = bpy.data.objects.get("ONO_kamera")
    if not cam:
        cam = bpy.data.objects.new("ONO_kamera", bpy.data.cameras.new("ONO_kamera"))
        _col.objects.link(cam)
    cam.location = mid + Vector((0.4, -1, 0.5)).normalized() * jauh * 3.0
    cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = jauh * 10
    sc.camera = cam
    if not bpy.data.objects.get("ONO_matahari"):
        sun = bpy.data.objects.new("ONO_matahari", bpy.data.lights.new("ONO_matahari", "SUN"))
        sun.data.energy = 3.0
        sun.rotation_euler = (math.radians(48), 0, math.radians(-30))
        _col.objects.link(sun)
for win in bpy.context.window_manager.windows:
    for area in win.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.shading.type = "SOLID"  # ringan di GPU kecil
            area.spaces.active.shading.color_type = "MATERIAL"
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.tag_redraw()
if not _col.objects:
    bpy.data.collections.remove(_col)
result = {"objek": len(baru)}
'''

CLEANUP = '''except Exception:
    for o in list(_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(_col)
    raise
'''


def wrap(header: str, body: str, shift: bool = True) -> str:
    # kode model berjalan di dalam fungsi, sehingga variabelnya tidak menimpa fungsi bantu
    inside = "def _buat():\n" + indent(body.strip("\n") + "\npass", "    ") + "\n_buat()\n"
    return header + "try:\n" + indent(f"GESER = {shift}\n" + inside + PLACE, "    ") + CLEANUP
