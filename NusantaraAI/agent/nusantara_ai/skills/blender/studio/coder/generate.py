"""Kode untuk benda selain rumah panggung, ditulis oleh model AI, termasuk satu kali perbaikan."""
from __future__ import annotations

import re
from typing import Any

from ...project import check_code

PROMPT = ("Anda ahli bpy. Tulis HANYA satu blok ```python berisi geometri untuk permintaan pengguna (baris pertama), "
          "memakai fungsi yang sudah ada: mat(nama, (r,g,b)), box(nama, pusat, ukuran, material), "
          "mesh(nama, titik, sisi, material) serta material KAYU, TUA, IJUK, METAL, BATU. Buat material hanya dengan "
          "mat(); bpy.context.scene.materials tidak ada. Satuan meter, alas di z=0. Jangan mendefinisikan ulang "
          "fungsi itu, jangan menghapus object, jangan import selain bpy, math, mathutils, bmesh, random.")


async def write(model: Any, request: str, failed: str = "", error: str = "") -> str:
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": request[:1500]}]
    if error:
        messages += [{"role": "assistant", "content": f"```python\n{failed[-6000:]}\n```"},
                     {"role": "user", "content": f"Blender menolak: {error[-800:]}\nTulis ulang kode yang benar."}]
    answer = await model.chat(messages, num_predict=2500, temperature=0.15, use_context=False)
    block = re.search(r"```(?:python)?\s*\n(.*?)```", answer, re.S)
    errors = check_code(block[1]) if block else ["Model tidak mengembalikan kode lengkap."]
    if errors:
        raise ValueError("Kode belum lolos pemeriksaan: " + "; ".join(errors[:3]))
    return block[1]
