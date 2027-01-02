"""Tekstur foto CC0 dari Poly Haven, disimpan di folder Downloads lalu dipasang ke material OnoAI."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import httpx

API = "https://api.polyhaven.com"
AGENT = {"User-Agent": "OnoAI/1.0 (NusantaraAI desktop)"}  # syarat API: identitas aplikasi
# material ONO_: (kata di pesan, kata pencarian, lebar satu ubin dalam meter)
WANTED = {"kayu": ("kayu|dinding|lantai|rumah", "wood planks", 2.0), "kayu_tua": ("kayu|rumah", "dark wood", 2.0),
          "ijuk": ("ijuk|atap|rumah", "thatch", 2.0), "atap_metal": ("seng|metal|atap", "corrugated", 2.0),
          "batu": ("batu|umpak|rumah", "rock", 1.5), "rumput": ("rumput", "grass", 3.0),
          "tanah": ("tanah|jalan desa", "dirt", 3.0), "aspal": ("aspal|aspan", "asphalt", 3.0),
          "batang": ("batang|pohon", "bark", 1.0)}
ASK = re.compile(r"\b(pasang\w*|beri\w*|tambah\w*|pakai\w*|gunakan|dengan)\b.{0,30}\btek(s)?tur|tek(s)?tur (foto|asli|nyata)|poly ?haven")


def wants(request: str) -> bool:
    now = request.lower().split("\n")[0]
    return bool(ASK.search(now)) and "berbeda" not in now  # "beda tekstur" = desain rumah lain


def pick(assets: dict[str, dict], words: str) -> str:
    """Aset terpopuler yang nama, tag, atau kategorinya memuat semua kata."""
    found = []
    for key, info in assets.items():
        text = " ".join([key, str(info.get("name", "")), *info.get("tags", []), *info.get("categories", [])]).lower()
        if all(w.rstrip("s") in text for w in words.split()):
            found.append((info.get("download_count", 0), key))
    return max(found)[1] if found else ""


def folder() -> Path:
    base = Path("F:/Downloads")
    return (base if base.is_dir() else Path.home() / "Downloads") / "OnoAI" / "tekstur"


async def fetch(request: str, target: Path | None = None, client: Any = None) -> dict[str, str]:
    """Nama material -> berkas jpg 1k. Berkas yang sudah ada tidak diunduh lagi."""
    now = request.lower().split("\n")[0]
    names = [n for n, (words, _, _) in WANTED.items() if re.search(rf"\b({words})\b", now)] or list(WANTED)
    target = target or folder()
    target.mkdir(parents=True, exist_ok=True)
    result = {n: str(target / f"{n}.jpg") for n in names if (target / f"{n}.jpg").is_file()}
    missing = [n for n in names if n not in result]
    if not missing:
        return result
    own = client is None
    client = client or httpx.AsyncClient(headers=AGENT, timeout=30, follow_redirects=True)
    try:
        assets = (await client.get(f"{API}/assets?type=textures")).raise_for_status().json()
        for name in missing:
            asset = pick(assets, WANTED[name][1])
            if not asset:
                continue
            files = (await client.get(f"{API}/files/{asset}")).raise_for_status().json()
            maps = next((v for k, v in files.items() if k.lower() in ("diffuse", "diff", "color")), None)
            url = ((maps or {}).get("1k") or {}).get("jpg", {}).get("url", "")
            if not url.startswith("https://dl.polyhaven.org/"):
                continue
            data = (await client.get(url)).raise_for_status().content
            path = target / f"{name}.jpg"
            path.with_suffix(".tmp").write_bytes(data)
            path.with_suffix(".tmp").replace(path)  # unduhan putus tidak meninggalkan berkas rusak
            result[name] = str(path)
    except (httpx.HTTPError, ValueError) as exc:
        if not result:
            raise ValueError(f"Tekstur Poly Haven tidak bisa diunduh: {type(exc).__name__}. Periksa internet.") from exc
    finally:
        if own:
            await client.aclose()
    if not result:
        raise ValueError("Tidak ada tekstur yang cocok di Poly Haven.")
    return result


def code(paths: dict[str, str]) -> str:
    sizes = {n: WANTED[n][2] for n in paths}
    return f'''def tekstur(berkas, ukuran):
    terpasang = 0
    for m in bpy.data.materials:
        nama = m.name.split(".")[0][4:]
        if not m.name.startswith("ONO_") or nama not in berkas:
            continue
        n, l = m.node_tree.nodes, m.node_tree.links
        b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
        gambar = n.get("ONO_foto") or n.new("ShaderNodeTexImage")
        gambar.name = "ONO_foto"
        gambar.image = bpy.data.images.load(berkas[nama], check_existing=True)
        gambar.image.pack()  # file .blend tetap utuh bila folder dipindah
        gambar.projection, gambar.projection_blend = "BOX", 0.2
        koordinat = n.get("ONO_koordinat") or n.new("ShaderNodeNewGeometry")
        koordinat.name = "ONO_koordinat"
        skala = n.get("ONO_skala") or n.new("ShaderNodeVectorMath")
        skala.name, skala.operation = "ONO_skala", "SCALE"
        skala.inputs["Scale"].default_value = 1 / ukuran[nama]
        l.new(koordinat.outputs["Position"], skala.inputs[0])
        l.new(skala.outputs["Vector"], gambar.inputs["Vector"])
        l.new(gambar.outputs["Color"], b.inputs["Base Color"])
        terpasang += 1
    if not terpasang:
        raise RuntimeError("Belum ada model OnoAI yang bisa diberi tekstur.")
tekstur({paths!r}, {sizes!r})
'''
