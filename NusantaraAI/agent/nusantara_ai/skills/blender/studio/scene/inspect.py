"""Membaca isi scene sebelum membuat sesuatu."""

CODE = '''import bpy
obj = [o for o in bpy.context.scene.objects if o.visible_get()]
rinci = [f"{o.name} [{o.type}] posisi={tuple(round(v, 1) for v in o.location)} ukuran={tuple(round(v, 1) for v in o.dimensions)}"
         for o in sorted(obj, key=lambda o: -max(o.dimensions))[:40]]
result = {"jumlah": len(obj), "nama": [o.name for o in obj][:6], "rinci": rinci,
          "model": sum(1 for c in bpy.data.collections if c.name.startswith("ONO_Model"))}
'''


def summary(info: dict) -> str:
    names = ", ".join(info.get("nama") or [])
    return f"{info.get('jumlah', 0)} objek terlihat" + (f": {names}" if names else "")
