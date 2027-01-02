"""Kode untuk benda selain rumah panggung, ditulis oleh model AI, termasuk satu kali perbaikan."""
from __future__ import annotations

import re
from typing import Any

from ...project import check_code

PROMPT = ("Anda ahli pemodelan 3D dengan bpy. Blender sedang terbuka dan ISI SCENE diberikan. Buat benda apa pun "
          "sebagai bagian-bagian terpisah yang diberi nama jelas, dengan proporsi nyata dan detail cukup. Untuk "
          "mengubah atau menganimasikan benda yang sudah ada, ambil lewat bpy.data.objects memakai nama di ISI "
          "SCENE (keyframe_insert untuk animasi) dan jangan membuat salinannya. Tersedia juga "
          "silinder(nama, pusat, radius, tinggi, material, radius_atas=None) dan bola(nama, pusat, radius, "
          "material, skala=(1,1,1)). Boleh memakai bmesh dan modifier. Jangan menimpa nama fungsi bantu. "
          "Tulis HANYA satu blok ```python berisi geometri untuk permintaan pengguna (baris pertama), "
          "memakai fungsi yang sudah ada: mat(nama, (r,g,b)), box(nama, pusat, ukuran, material), "
          "mesh(nama, titik, sisi, material) serta material KAYU, TUA, IJUK, METAL, BATU. Buat material hanya dengan "
          "mat(); bpy.context.scene.materials tidak ada. Satuan meter, alas di z=0. Jangan mendefinisikan ulang "
          "fungsi itu, jangan menghapus object, jangan import selain bpy, math, mathutils, bmesh, random.")


async def write(model: Any, request: str, scene: list[str] | None = None, failed: str = "", error: str = "") -> str:
    context = "\n".join(scene or [])[:3000] or "(kosong)"
    messages = [{"role": "system", "content": PROMPT},
                {"role": "user", "content": f"PERMINTAAN (baris pertama terbaru):\n{request[:1500]}\n\nISI SCENE:\n{context}"}]
    if error:
        messages += [{"role": "assistant", "content": f"```python\n{failed[-6000:]}\n```"},
                     {"role": "user", "content": f"Blender menolak: {error[-800:]}\nTulis ulang kode yang benar."}]
    for _ in range(2):  # model kecil kadang lupa pagar kode
        answer = await model.chat(messages, num_predict=4000, temperature=0.15, use_context=False)
        block = re.search(r"```(?:python)?[ \t]*\n(.*?)(?:```|\Z)", answer, re.S)
        code = block[1] if block else answer.strip()
        errors = check_code(code) if re.search(r"\b(box|mesh|silinder|bola|bpy)\b", code) else ["Model tidak mengembalikan kode."]
        if not errors:
            return code
        messages.append({"role": "user", "content": "Jawab HANYA satu blok ```python lengkap. Kesalahan: " + errors[0]})
    raise ValueError("Saya belum bisa menulis kode untuk itu: " + "; ".join(errors[:3]) + ". Sebutkan bendanya lebih rinci.")
