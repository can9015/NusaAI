"""Deterministic Blender 5.3 API facts for common mesh/object creation.

This module deliberately routes known API-signature questions away from the LLM.
Local KB IDs/paths are attached only when the indexed local source page and its
method signature are actually present in the knowledge database.
"""
from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import Any

API_ENTRIES: dict[str, dict[str, Any]] = {
    "bpy.data.meshes.new": {
        "signature": "bpy.data.meshes.new(name)",
        "page": "bpy.types.BlendDataMeshes.html",
        "url": "https://docs.blender.org/api/5.3/bpy.types.BlendDataMeshes.html",
        "anchor": "new",
        "summary": "Membuat mesh data-block baru di database utama Blender. Ini belum membuat Object dan belum memasukkan apa pun ke Collection.",
        "parameters": [("name", "str", "Nama data-block mesh; tidak boleh None.")],
        "result": "Mesh data-block baru (tipe bpy.types.Mesh).",
        "example": 'mesh_data = bpy.data.meshes.new("AccessPathMesh")',
    },
    "mesh.from_pydata": {
        "signature": "mesh.from_pydata(vertices, edges, faces, shade_flat=True)",
        "page": "bpy.types.Mesh.html",
        "url": "https://docs.blender.org/api/5.3/bpy.types.Mesh.html",
        "anchor": "from_pydata",
        "summary": "Mengisi geometri pada Mesh yang sudah dibuat, menggunakan daftar koordinat vertex serta indeks edge dan face yang merujuk ke daftar vertex.",
        "parameters": [
            ("vertices", "Iterable[Sequence[float]]", "Koordinat XYZ untuk setiap vertex."),
            ("edges", "Iterable[Sequence[int]]", "Pasangan indeks vertex; iterable kosong dapat digunakan bila edge ingin diinferensikan dari polygon."),
            ("faces", "Iterable[Sequence[int]]", "Setiap face berisi indeks vertex (minimal tiga indeks)."),
            ("shade_flat", "bool", "Parameter opsional; default True."),
        ],
        "result": "Mengisi data geometri pada Mesh yang dipanggil; bukan membuat Mesh atau Object baru.",
        "example": "mesh_data.from_pydata(vertices, edges, faces)",
    },
    "bpy.data.objects.new": {
        "signature": "bpy.data.objects.new(name, object_data)",
        "page": "bpy.types.BlendDataObjects.html",
        "url": "https://docs.blender.org/api/5.3/bpy.types.BlendDataObjects.html",
        "anchor": "new",
        "summary": "Membuat Object data-block baru dan mengaitkannya dengan object_data yang diberikan. Untuk object mesh, object_data biasanya Mesh data-block.",
        "parameters": [
            ("name", "str", "Nama Object; tidak boleh None."),
            ("object_data", "ID | None", "Data object seperti Mesh, atau None untuk Empty."),
        ],
        "result": "Object data-block baru. Pembuatan Object tidak otomatis menautkannya ke Collection scene.",
        "example": 'obj = bpy.data.objects.new("AccessPath", mesh_data)',
    },
    "collection.objects.link": {
        "signature": "collection.objects.link(object)",
        "page": "bpy.types.CollectionObjects.html",
        "url": "https://docs.blender.org/api/5.3/bpy.types.CollectionObjects.html",
        "anchor": "link",
        "summary": "Menautkan Object yang sudah ada ke Collection ini. Collection harus sudah tersedia; method ini bukan pembuat Collection.",
        "parameters": [("object", "bpy.types.Object", "Object yang akan ditambahkan ke Collection; tidak boleh None.")],
        "result": "Operasi penautan Object ke Collection; jangan mengandalkan nilai return untuk identifikasi Object.",
        "example": "target_collection.objects.link(obj)",
    },
    "collection.children.link": {
        "signature": "collection.children.link(child)",
        "page": "bpy.types.CollectionChildren.html",
        "url": "https://docs.blender.org/api/5.3/bpy.types.CollectionChildren.html",
        "anchor": "link",
        "summary": "Menautkan sebuah Collection sebagai child dari Collection induk. Ini membentuk hierarki Collection, bukan memasukkan Object.",
        "parameters": [("child", "bpy.types.Collection", "Collection anak yang akan ditautkan; tidak boleh None.")],
        "result": "Operasi penautan Collection anak ke Collection induk.",
        "example": "parent_collection.children.link(child_collection)",
    },
}

FLOW_ORDER = [
    "bpy.data.meshes.new",
    "mesh.from_pydata",
    "bpy.data.objects.new",
    "collection.objects.link",
]

ALIASES = {
    "bpy.data.meshes.new": ("bpy.data.meshes.new", "meshes.new"),
    "mesh.from_pydata": ("mesh.from_pydata", "from_pydata"),
    "bpy.data.objects.new": ("bpy.data.objects.new", "objects.new"),
    "collection.objects.link": (
        "collection.objects.link",
        "collectionobjects.link",
        "objects.link",
    ),
    "collection.children.link": (
        "collection.children.link",
        "collectionchildren.link",
        "children.link",
    ),
}


def _alias_matches(query: str, alias: str) -> bool:
    # Token boundaries prevent CollectionObjects.link from being mistaken for
    # the substring objects.link, while still matching parent.objects.link.
    pattern = r"(?<![a-z0-9_])" + re.escape(alias) + r"(?![a-z0-9_])"
    return re.search(pattern, query, flags=re.IGNORECASE) is not None


def _find_symbols(query: str) -> list[str]:
    found: list[str] = []
    for key in API_ENTRIES:
        if any(_alias_matches(query, alias) for alias in ALIASES.get(key, ())):
            found.append(key)
    return found


def _looks_like_mesh_creation_flow(query: str) -> bool:
    q = query.casefold()
    has_create = any(word in q for word in ("buat", "membuat", "create", "creating", "pembuatan"))
    has_mesh = "mesh" in q or "meshes" in q
    has_object = "object" in q or "objek" in q
    return has_create and has_mesh and has_object


def _local_citation(knowledge: Any, symbol: str) -> str | None:
    """Return real indexed chunk id/path only after exact page+signature match."""
    if knowledge is None:
        return None
    entry = API_ENTRIES[symbol]
    # For API symbols search() uses the canonical API-page route. Validate its
    # output instead of assuming a BM25 hit is authoritative.
    try:
        hits = knowledge.search(symbol, top_k=8, version="Blender 5.3")
    except Exception:
        return None
    method_fragment = {
        "bpy.data.meshes.new": "new(name)",
        "mesh.from_pydata": "from_pydata(vertices, edges, faces",
        "bpy.data.objects.new": "new(name, object_data)",
        "collection.objects.link": "link(object)",
        "collection.children.link": "link(child)",
    }[symbol]
    expected = entry["page"].casefold()
    for hit in hits:
        path = str(hit.get("source_path", ""))
        content = str(hit.get("content", "")).casefold()
        if PurePosixPath(path.replace("\\", "/")).name.casefold() != expected:
            continue
        if method_fragment not in content:
            continue
        return f"KB row id={hit.get('id')} | {path} | lines {hit.get('line_start')}-{hit.get('line_end')}"
    return None


def _format_entry(symbol: str, knowledge: Any = None) -> str:
    item = API_ENTRIES[symbol]
    lines = [f"### {symbol}", f"Signature pada katalog API terkurasi Blender 5.3: `{item['signature']}`", item["summary"], "Parameter:"]
    for name, type_name, description in item["parameters"]:
        lines.append(f"- `{name}` ({type_name}): {description}")
    lines.append(f"Keterangan hasil: {item['result']}")
    lines.append(f"Contoh minimal: `{item['example']}`")
    citation = _local_citation(knowledge, symbol)
    if citation:
        lines.append(f"Sumber lokal terverifikasi: {citation}")
    else:
        lines.append(f"Sumber resmi Blender 5.3: {item['url']} (halaman: `{item['page']}`).")
        lines.append("Status lokal: halaman+signature belum dapat diverifikasi dari indeks KB saat ini.")
    return "\n".join(lines)


def _flow_answer(knowledge: Any = None) -> str:
    sections = [
        "ALUR API TERverifikasi — PEMBUATAN OBJECT MESH (BLENDER 5.3)",
        "Urutan yang benar adalah membuat Mesh data-block, mengisi geometri, membuat Object, lalu menautkan Object ke Collection.",
    ]
    for index, symbol in enumerate(FLOW_ORDER, 1):
        sections.append(f"\n{index}. {_format_entry(symbol, knowledge)}")
    sections.extend([
        "\nContoh gabungan yang benar (belum dijalankan):",
        "```python",
        "import bpy",
        "",
        'mesh_data = bpy.data.meshes.new("AccessPathMesh")',
        "vertices = [(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 1.0, 0.0), (0.0, 1.0, 0.0)]",
        "edges = []",
        "faces = [(0, 1, 2, 3)]",
        "mesh_data.from_pydata(vertices, edges, faces)",
        "mesh_data.update()",
        'obj = bpy.data.objects.new("AccessPath", mesh_data)',
        "target_collection = bpy.context.scene.collection",
        "target_collection.objects.link(obj)",
        "```",
        "PENTING: `scene.collection.objects.link(obj)` adalah pemanggilan method pada collection.objects. Bukan `scene.collection.objects.add(obj)`, bukan `obj.link(collection)`, dan bukan `collection.objects.link(collection_uid, obj)`.",
        "Kode di atas hanya contoh penjelasan dan tidak dijalankan oleh Agent.",
    ])
    return "\n".join(sections)


def _collection_link_comparison(knowledge: Any = None) -> str:
    return "\n".join([
        "## Perbandingan Collection.children.link dan Collection.objects.link",
        "",
        "| API | Target yang ditautkan | Kegunaan |",
        "|---|---|---|",
        "| `collection.children.link(child)` | `Collection` | Menempatkan Collection sebagai anak dari Collection induk; membentuk hierarki di Outliner. |",
        "| `collection.objects.link(object)` | `Object` | Menempatkan Object (misalnya mesh, camera, atau light) ke dalam Collection. |",
        "",
        "**Perbedaan penting:** `CollectionChildren.link` menerima sebuah Collection, sedangkan `CollectionObjects.link` menerima sebuah Object. Keduanya bukan method yang saling menggantikan.",
        "",
        "### 1. collection.children.link",
        _format_entry("collection.children.link", knowledge),
        "",
        "### 2. collection.objects.link",
        _format_entry("collection.objects.link", knowledge),
        "",
        "**Kapan digunakan:** gunakan `parent_collection.children.link(child_collection)` ketika menyusun Collection bertingkat. Gunakan `target_collection.objects.link(obj)` ketika memasukkan Object ke Collection yang sudah ada.",
    ])


def answer_verified_api_query(query: str, knowledge: Any = None) -> str | None:
    """Answer well-known mesh/object-creation API questions deterministically.

    Returns None for questions outside the curated API set so the normal Qwen/RAG
    path can handle them. This router never invokes Blender or mutates a scene.
    """
    if not isinstance(query, str) or not query.strip():
        return None
    q = query.casefold().strip()
    symbols = _find_symbols(q)
    if "collection.children.link" in symbols and "collection.objects.link" in symbols:
        return _collection_link_comparison(knowledge)
    if _looks_like_mesh_creation_flow(q) or len(symbols) >= 3 or (
        "urutan" in q and len(symbols) >= 2
    ):
        return _flow_answer(knowledge)
    if len(symbols) == 1:
        return _format_entry(symbols[0], knowledge)
    return None
