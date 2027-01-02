"""Studio Blender: siapkan kode, jalankan lewat MCP setelah diizinkan, lalu ambil screenshot."""
from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any

from .project import check_code

# fungsi siap pakai yang sudah diuji, supaya model lokal tidak menulis geometri dari nol
HELPERS = '''import bpy, math
from mathutils import Vector
col = bpy.data.collections.new("ONO_Model")
bpy.context.scene.collection.children.link(col)
def mat(nama, rgb, kasar=0.8):
    m = bpy.data.materials.new("ONO_" + nama)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = kasar
    m.diffuse_color = (*rgb, 1)
    return m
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
KAYU = mat("kayu", (0.23, 0.10, 0.04))
TUA = mat("kayu_tua", (0.07, 0.03, 0.015))
IJUK = mat("ijuk", (0.035, 0.028, 0.022), 0.95)
METAL = mat("atap_metal", (0.22, 0.04, 0.025), 0.5)
BATU = mat("batu", (0.22, 0.21, 0.19))
'''

HOUSE = '''
def rumah_panggung(nama, X, w, d, kolong, atap):
    t, y0, serambi = 2.8, -d/2, 1.8
    z, yw = kolong + 0.16, y0 + serambi
    nx, ny = int(w // 2.5) + 1, int(d // 2.5) + 1
    for i in range(nx):
        for j in range(ny):
            x, y = X - w/2 + 0.2 + i*(w-0.4)/(nx-1), y0 + 0.2 + j*(d-0.4)/(ny-1)
            box(nama+"_umpak", (x, y, 0.15), (0.5, 0.5, 0.3), BATU)
            box(nama+"_tiang", (x, y, (kolong+0.3)/2), (0.24, 0.24, kolong-0.3), KAYU)
    box(nama+"_lantai", (X, 0, kolong+0.08), (w+0.2, d+0.2, 0.16), KAYU)
    box(nama+"_dinding", (X, yw+(d-serambi)/2, z+t/2), (w-0.2, d-serambi, t), KAYU)
    for i in range(1, int((w-0.2)/0.3)):
        box(nama+"_papan", (X-(w-0.2)/2+i*0.3, yw-0.012, z+t/2), (0.025, 0.02, t), TUA)
    box(nama+"_pintu", (X, yw-0.05, z+1.1), (1.3, 0.08, 2.2), TUA)
    for s in (-1, 1):
        box(nama+"_jendela", (X+s*(w/4+0.15), yw-0.05, z+1.45), (1.0, 0.08, 1.3), TUA)
        for j in range(2):
            box(nama+"_jendela", (X+s*(w/2-0.08), yw+(j+0.5)*(d-serambi)/2, z+1.45), (0.08, 1.0, 1.3), TUA)
        for x in (X+s*(w/2-0.15), X+s*0.9):
            box(nama+"_tiang_serambi", (x, y0+0.15, z+t/2), (0.17, 0.17, t), TUA)
        a, b = X+s*0.9, X+s*(w/2-0.15)
        box(nama+"_pegangan", ((a+b)/2, y0+0.15, z+0.9), (abs(b-a), 0.09, 0.09), TUA)
        for i in range(int(abs(b-a)/0.22)):
            box(nama+"_jeruji", (a+s*0.22*i, y0+0.15, z+0.45), (0.06, 0.06, 0.9), KAYU)
    n = math.ceil(z/0.2)
    for i in range(n-1):
        box(nama+"_tangga", (X, y0-(n-1-i)*0.28+0.04, (i+1)*z/n-0.04), (1.6, 0.3, 0.08), KAYU)
    ze, a, b = z+t+0.1, w/2+0.7, d/2+0.7
    r = max(b-a, 0.5)
    v = [(X-a,-b,ze), (X+a,-b,ze), (X+a,b,ze), (X-a,b,ze), (X,-r,ze+3.4), (X,r,ze+3.4)]
    mesh(nama+"_atap", v, [(0,1,4), (1,2,5,4), (2,3,5), (3,0,4,5), (0,3,2,1)], atap)
    box(nama+"_bubungan", (X, 0, ze+3.4), (0.18, 2*r+0.2, 0.16), TUA)
'''
TYPES = {"pesagi": ("Lamban_Pesagi", 8, 8, 1.8, "IJUK"), "balak": ("Lamban_Balak", 9, 15, 2.0, "IJUK"),
         "modern": ("Lamban_Modern", 7, 12, 2.4, "METAL")}
FINISH = '''
sc = bpy.context.scene
cube = bpy.data.objects.get("Cube")
if cube:
    cube.hide_set(True)
    cube.hide_render = True
pts = [o.matrix_world @ Vector(c) for o in col.objects if o.type == "MESH" for c in (bpy.context.view_layer.update() or o.bound_box)]
if pts:
    mid = (Vector(map(min, zip(*pts))) + Vector(map(max, zip(*pts)))) / 2
    far = max((p - mid).length for p in pts)
    cam = bpy.data.objects.new("ONO_kamera", bpy.data.cameras.new("ONO_kamera"))
    cam.location = mid + Vector((0.55, -1, 0.45)).normalized() * far * 3.0
    cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam)
    sc.camera = cam
    sun = bpy.data.objects.new("ONO_matahari", bpy.data.lights.new("ONO_matahari", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(48), 0, math.radians(-30))
    col.objects.link(sun)
for win in bpy.context.window_manager.windows:
    for area in win.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.shading.type = "MATERIAL"
            area.spaces.active.region_3d.view_perspective = "CAMERA"
result = {"objek": len(col.objects)}
'''
SHOT = '''import bpy, os, tempfile
path = os.path.join(tempfile.gettempdir(), "onoai_blender.png")
bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
win = bpy.context.window_manager.windows[0]
area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=win, area=area):
    bpy.ops.screen.screenshot_area(filepath=path)
result = {"path": path}
'''
CODER = ("Anda ahli bpy. Tulis HANYA satu blok ```python berisi geometri untuk permintaan pengguna, memakai "
         "fungsi yang sudah ada: mat(nama, (r,g,b)), box(nama, pusat, ukuran, material), mesh(nama, titik, sisi, material) "
         "serta material KAYU, TUA, IJUK, METAL, BATU. Satuan meter, alas di z=0. Jangan mendefinisikan ulang fungsi "
         "itu, jangan menghapus object, jangan import selain bpy, math, mathutils, bmesh, random.")


def house_code(request: str) -> tuple[str, str] | None:
    text = request.lower()
    if not re.search(r"rumah panggung|lamban|pesagi|balak|sai ?batin", text):
        return None
    picked = [k for k in TYPES if re.search(rf"\b{k}\b", text)]
    if not picked:
        picked = list(TYPES) if re.search(r"\b(3|tiga|semua|ketiga\w*)\b", text) else ["pesagi"]
    code, x = HOUSE, 0.0
    for key in picked:
        name, w, d, kolong, roof = TYPES[key]
        code += f'rumah_panggung("{name}", {x + w / 2}, {w}, {d}, {kolong}, {roof})\n'
        x += w + 4
    return code, ", ".join(TYPES[k][0].replace("_", " ") for k in picked)


def blender_exe() -> str:
    found = os.environ.get("ONOAI_BLENDER") or shutil.which("blender")
    if found:
        return found
    base = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
    # versi terbaru dulu: "Blender 5.10" harus di atas "Blender 5.9"
    exes = sorted(base.glob("*/blender.exe"), key=lambda p: [int(n) for n in re.findall(r"\d+", p.parent.name)])
    return str(exes[-1]) if exes else ""


def port_open(port: int = 9876) -> bool:
    try:
        with socket.create_connection(("localhost", port), timeout=1):
            return True
    except OSError:
        return False


def blender_running() -> bool:
    if os.name != "nt":
        return False
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe", "/NH"], capture_output=True,
                         text=True, errors="ignore", creationflags=0x08000000).stdout
    return "blender.exe" in out.lower()


class Addon:
    """Bicara langsung ke add-on MCP Blender (JSON diakhiri byte nol), tanpa engine agen dan Memory Brain."""

    def __init__(self, port: int = 9876) -> None:
        self.port, self.mcp = port, self

    async def call(self, _: str, args: dict[str, Any]) -> dict[str, Any]:
        async def talk() -> bytes:
            reader, writer = await asyncio.open_connection("localhost", self.port)
            try:
                message = {"type": "execute", "code": args["code"], "strict_json": False}
                writer.write(json.dumps(message).encode() + b"\0")
                await writer.drain()
                data = b""
                while b"\0" not in data:
                    chunk = await reader.read(65536)
                    if not chunk:
                        raise ConnectionError("add-on Blender menutup sambungan sebelum membalas")
                    data += chunk
                return data.split(b"\0")[0]
            finally:
                writer.close()

        return json.loads(await asyncio.wait_for(talk(), 120))


async def direct() -> Addon:
    return Addon()


class Studio:
    def __init__(self) -> None:
        self.jobs: dict[str, str] = {}  # hanya kode yang disiapkan server yang bisa dijalankan

    async def problem(self, engine_getter: Any) -> str:
        """Kosong bila tersambung, selain itu alasan gagalnya."""
        try:
            engine = await engine_getter()
            reply = await engine.mcp.call("execute_blender_code", {"code": "result = {'ok': True}"})
            if reply.get("status") == "error":
                return str(reply.get("message") or reply)[:300]
            return ""
        except Exception as exc:
            return f"{type(exc).__name__}: {exc}"[:300]

    async def open_blender(self, engine_getter: Any) -> dict[str, Any]:
        """Buka Blender bila belum berjalan, lalu tunggu server MCP (autostart add-on)."""
        if not port_open() and not blender_running():
            exe = blender_exe()
            if not exe:
                return {"connected": False, "problem": "blender.exe tidak ditemukan. Isi variabel ONOAI_BLENDER."}
            subprocess.Popen([exe])
        problem = ""
        for _ in range(15):
            problem = await self.problem(engine_getter)
            if not problem:
                break
            await asyncio.sleep(2)
        return {"connected": not problem, "problem": problem}

    async def prepare(self, request: str, model: Any, engine_getter: Any) -> dict[str, Any]:
        template = house_code(request)
        if template:
            body, title = template
        else:
            answer = await model.chat([{"role": "system", "content": CODER}, {"role": "user", "content": request[:1500]}],
                                      num_predict=2500, temperature=0.15, use_context=False)
            block = re.search(r"```(?:python)?\s*\n(.*?)```", answer, re.S)
            errors = check_code(block[1]) if block else ["Model tidak mengembalikan kode lengkap."]
            if errors:
                raise ValueError("Kode belum lolos pemeriksaan: " + "; ".join(errors[:3]))
            body, title = block[1], "model dari permintaan Anda"
        code = HELPERS + body + FINISH
        job = secrets.token_hex(8)
        self.jobs[job] = code
        problem = await self.problem(engine_getter)
        return {"job": job, "title": title, "code": code, "template": bool(template),
                "connected": not problem, "problem": problem}

    async def run(self, job: str, engine_getter: Any) -> dict[str, Any]:
        code = self.jobs.get(job)
        if not code:
            raise ValueError("Kode sudah tidak ada (aplikasi dibuka ulang). Minta modelnya sekali lagi.")
        engine = await engine_getter()
        reply = await engine.mcp.call("execute_blender_code", {"code": code})
        if reply.get("status") == "error":
            raise ValueError("Blender menolak kode: " + str(reply.get("message") or reply)[:400])
        del self.jobs[job]  # jangan sampai dobel di scene
        image = ""
        try:
            shot = await engine.mcp.call("execute_blender_code", {"code": SHOT})
            found = shot.get("path") or (shot.get("result") or {}).get("path")
            image = "data:image/png;base64," + base64.b64encode(Path(found).read_bytes()).decode()
        except Exception:
            pass  # model tetap jadi walau screenshot gagal
        return {"objects": reply.get("objek") or (reply.get("result") or {}).get("objek"), "image": image}
