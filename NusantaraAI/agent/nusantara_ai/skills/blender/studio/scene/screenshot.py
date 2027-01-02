"""Gambar dirender dari kamera scene, jadi tidak bergantung pada jendela yang belum digambar ulang."""

CODE = '''import bpy, os, tempfile, uuid
sc = bpy.context.scene
r = sc.render
folder = "F:/Downloads" if os.path.isdir("F:/Downloads") else os.path.join(os.path.expanduser("~"), "Downloads")
folder = os.path.join(folder, "OnoAI")
os.makedirs(folder, exist_ok=True)
path = os.path.join(folder, "render_" + uuid.uuid4().hex[:10] + ".jpg")
result = {"path": ""}
if sc.camera:
    lama = (r.engine, r.filepath, r.resolution_x, r.resolution_y, r.resolution_percentage,
            r.image_settings.file_format)
    dunia_lama, dunia = sc.world, bpy.data.worlds.new("ONO_langit")
    dunia.use_nodes = True
    latar = next(n for n in dunia.node_tree.nodes if n.type == "BACKGROUND")
    latar.inputs["Color"].default_value = (0.6, 0.72, 0.9, 1)
    latar.inputs["Strength"].default_value = 0.8
    try:
        sc.world = dunia_lama if dunia_lama and dunia_lama.name == "ONO_dunia" else dunia  # langit terang hanya untuk gambar, dikembalikan sesudahnya
        r.filepath, r.resolution_x, r.resolution_y, r.resolution_percentage = path, 960, 540, 100
        r.image_settings.file_format = "JPEG"
        bpy.context.view_layer.update()
        for mesin in ("BLENDER_EEVEE", "BLENDER_WORKBENCH"):
            try:
                r.engine = mesin
                bpy.ops.render.render(write_still=True)
                result = {"path": path}
                break
            except Exception:
                pass
    finally:
        r.engine, r.filepath, r.resolution_x, r.resolution_y, r.resolution_percentage = lama[:5]
        r.image_settings.file_format = lama[5]
        sc.world = dunia_lama
        bpy.data.worlds.remove(dunia)
'''
