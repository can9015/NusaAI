"""Proyek 3D bertahap dari 0 sampai selesai. Keadaan disimpan di disk supaya tidak lupa.

Kode Blender ditampilkan dulu dan baru dijalankan setelah pengguna mengetik `proyek jalankan`.
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Any

from ... import websearch
from .evidence import validate_python_code

COMMAND = re.compile(r"^\s*proyek\s+(baru|lanjut|jalankan|izinkan|status|referensi|lewati|bantuan)\b[\s:]*(.*)$", re.I | re.S)
RESULT = "\nimport bpy\nresult = {'objects': len(bpy.data.objects)}\n"  # MCP meminta variabel result
MODULES = {"bpy", "bmesh", "math", "mathutils", "random"}
STYLES = {"low poly": r"low.?poly", "kartun": r"kartun|cartoon", "semi realistis": r"(semi.?)?realist"}
TARGETS = {"game": r"\bgame\b", "video animasi": r"video|animasi|film"}
COMMON = [("Blockout", "bentuk dasar dengan skala nyata dalam meter dan posisi tiap bagian"),
          ("Model utama", "ganti blockout dengan bentuk yang benar, topologi bersih"),
          ("Detail", "bevel, bukaan, dan detail penting"),
          ("Material", "material prosedural Principled BSDF sesuai gaya")]
STAGES = {
    "game": COMMON + [("UV", "UV unwrap siap diberi tekstur"), ("Optimasi game", "origin, transform, versi LOD, dan collision sederhana")],
    "video animasi": COMMON + [("Pencahayaan", "lampu dan world"), ("Kamera dan animasi", "kamera, keyframe, frame range"),
                               ("Render", "pengaturan engine dan resolusi")],
}
HELP = ("**Perintah proyek**\n- `proyek baru: <ide, gaya, game atau video>`\n- `proyek lanjut` (boleh diberi catatan)\n"
        "- `proyek izinkan` lalu `proyek jalankan`\n- `proyek status`, `proyek referensi`, `proyek lewati`")
CODER = (
    "Anda ahli Blender Python (bpy). Tulis kode HANYA untuk tahap yang diminta, dalam satu blok ```python. "
    "Aturan: hanya import bpy, bmesh, math, mathutils, random; satuan meter dengan ukuran nyata; taruh object baru di "
    "collection 'ONO_PROJECT'; beri nama object yang jelas; gunakan object dari tahap sebelumnya bila ada; "
    "jangan menghapus apa pun; jangan membaca atau menulis file; jangan mengakses jaringan; maksimal 150 baris."
)
ADVISOR = ("Anda perancang 3D untuk game dan animasi. Beri tepat 3 saran singkat bernomor dalam bahasa Indonesia "
           "untuk ide ini: ukuran, gaya, performa, atau alur kerja. Satu kalimat per saran.")


def matches(text: str) -> bool:
    return bool(COMMAND.match(text or ""))


def check_code(code: str) -> list[str]:
    """Pemeriksaan awal, bukan sandbox: pengguna tetap membaca kode sebelum menjalankannya."""
    report = validate_python_code(code)
    errors = list(report.errors)
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return errors
    for node in ast.walk(tree):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
            [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
        errors += [f"Import di luar daftar: {n}" for n in names if n.split(".")[0] not in MODULES]
        if isinstance(node, ast.Attribute) and (node.attr.startswith("__") or node.attr in {"wm", "app", "utils", "preferences", "libraries"}):
            errors.append(f"Akses tidak diizinkan: {node.attr}")
        if isinstance(node, ast.Name) and (node.id.startswith("__") or node.id in {"getattr", "globals", "vars"}):
            errors.append(f"Nama tidak diizinkan: {node.id}")
    return list(dict.fromkeys(errors))


class ProjectBuilder:
    def __init__(self, runtime_dir: Path):
        self.file = Path(runtime_dir) / "blender_project.json"
        self.writable = False  # izin tulis hanya untuk sesi ini

    def load(self) -> dict[str, Any] | None:
        try:
            return json.loads(self.file.read_text("utf-8"))
        except (OSError, ValueError):
            return None

    def save(self, data: dict[str, Any]) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        temp = self.file.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
        temp.replace(self.file)

    async def handle(self, text: str, model: Any, engine_getter: Any) -> str:
        command, rest = COMMAND.match(text).groups()
        command, rest = command.lower(), rest.strip()
        if command == "bantuan":
            return HELP
        if command == "izinkan":
            self.writable = True
            return "Izin menulis ke Blender aktif sampai aplikasi ditutup. Kode tetap ditampilkan dulu."
        if command == "baru":
            return await self._new(rest, model)
        data = self.load()
        if not data:
            return "Belum ada proyek. Mulai dengan `proyek baru: <ide, gaya, game atau video>`."
        if command == "status":
            return self._status(data)
        index = data["index"]
        if index >= len(data["stages"]):
            return self._status(data) + "\n\nSemua tahap selesai. Simpan file .blend Anda di Blender."
        name, goal = data["stages"][index]
        if command == "referensi":
            found = await websearch.search("web", f"{data['idea']} {data['style']} {name} blender reference")
            return "\n".join(f"- [{s['title']}]({s['url']})" for s in found) or "Tidak ada referensi yang ditemukan."
        if command == "lewati":
            data.update(index=index + 1, code="", error="")
            self.save(data)
            return self._status(data)
        if command == "lanjut":
            return await self._write(data, rest, model, engine_getter)
        # jalankan
        if not data.get("code"):
            return "Belum ada kode untuk tahap ini. Ketik `proyek lanjut` dulu."
        if not self.writable:
            return "Blender masih mode baca saja. Ketik `proyek izinkan`, lalu `proyek jalankan`."
        errors = check_code(data["code"])
        if errors:
            return "Kode ditolak: " + "; ".join(errors)
        engine = await engine_getter()
        payload = await engine.mcp.call("execute_blender_code", {"code": data["code"] + RESULT})
        if payload.get("status") == "error":
            data["error"] = str(payload)[:600]
            self.save(data)
            return f"Blender menolak kodenya. Ketik `proyek lanjut` untuk memperbaiki.\n\n```\n{data['error']}\n```"
        data["done"].append(f"{name}: " + ", ".join(re.findall(r"name\s*=\s*['\"]([^'\"]+)", data["code"])[:12]))
        data.update(index=index + 1, code="", error="")
        self.save(data)
        return f"Tahap **{name}** sudah dijalankan. Periksa hasilnya di Blender.\n\n" + self._status(data)

    async def _new(self, idea: str, model: Any) -> str:
        style = next((k for k, p in STYLES.items() if re.search(p, idea, re.I)), "")
        target = next((k for k, p in TARGETS.items() if re.search(p, idea, re.I)), "")
        if len(idea) < 8 or not style or not target:
            return ("Agar hasilnya tepat, tulis ulang dengan lengkap:\n- **Apa** yang dibangun\n"
                    "- **Gaya:** low poly, kartun, atau semi realistis\n- **Untuk:** game atau video animasi\n\n"
                    "Contoh: `proyek baru: rumah panggung Lampung, low poly, game`")
        if self.load():  # proyek lama tidak hilang
            self.file.replace(self.file.with_name("blender_project.prev.json"))
        data = {"idea": idea[:1500], "style": style, "target": target, "stages": STAGES[target],
                "index": 0, "done": [], "code": "", "error": ""}
        self.save(data)
        tips = await model.chat([{"role": "system", "content": ADVISOR}, {"role": "user", "content": idea[:1500]}],
                                num_predict=350, temperature=0.3, use_context=False)
        return f"{self._status(data)}\n\n### Saran\n{tips.strip()}\n\nKetik `proyek lanjut` untuk tahap pertama."

    async def _write(self, data: dict, note: str, model: Any, engine_getter: Any) -> str:
        name, goal = data["stages"][data["index"]]
        try:
            _, live = await (await engine_getter())._preflight()
        except Exception:
            live = "Scene tidak bisa dibaca (Blender belum terhubung)."
        ask = (f"Proyek: {data['idea']}\nGaya: {data['style']}\nUntuk: {data['target']}\n"
               f"Sudah selesai: {data['done'] or 'belum ada'}\nScene: {live[:3000]}\n"
               f"TAHAP: {name} - {goal}\nCatatan pengguna: {note or '-'}\n")
        if data.get("error"):
            ask += f"Kode sebelumnya gagal: {data['error']}\n"
        errors: list[str] = []
        for _ in range(2):
            answer = await model.chat(
                [{"role": "system", "content": CODER},
                 {"role": "user", "content": ask + (f"Perbaiki: {errors}" if errors else "")}],
                num_predict=2500, temperature=0.15, use_context=False)
            block = re.search(r"```(?:python)?\s*\n(.*?)```", answer, re.S)
            errors = check_code(block[1]) if block else ["Tidak ada blok kode lengkap."]
            if not errors:
                data["code"] = block[1]
                self.save(data)
                return (f"### Tahap {data['index'] + 1}: {name}\n\n```python\n{block[1].rstrip()}\n```\n\n"
                        "Periksa kodenya, lalu ketik `proyek jalankan`.")
        return "Model belum menghasilkan kode yang lolos pemeriksaan: " + "; ".join(errors[:4])

    @staticmethod
    def _status(data: dict) -> str:
        rows = "\n".join(f"- {'✅' if i < data['index'] else '➡️' if i == data['index'] else '⬜'} {s[0]}"
                         for i, s in enumerate(data["stages"]))
        return f"### {data['idea']}\nGaya {data['style']}, untuk {data['target']}.\n\n{rows}"
