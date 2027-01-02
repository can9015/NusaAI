"""Membaca isi scene sebelum membuat sesuatu."""

CODE = '''import bpy
obj = [o for o in bpy.context.scene.objects if o.visible_get()]
result = {"jumlah": len(obj), "nama": [o.name for o in obj][:6],
          "model": sum(1 for c in bpy.data.collections if c.name.startswith("ONO_Model"))}
'''


def summary(info: dict) -> str:
    names = ", ".join(info.get("nama") or [])
    return f"{info.get('jumlah', 0)} objek terlihat" + (f": {names}" if names else "")
