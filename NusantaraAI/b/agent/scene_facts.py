"""Deterministic loader, validator, and context formatter for Blender scene facts.

This module never connects to Blender and never edits a .blend file. It reads the
JSON snapshot produced by the deterministic MCP Scene Facts Reader.
Compatible with Python 3.10+ and schema_version=1.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class SceneFactsError(ValueError):
    """Raised when a scene-facts snapshot cannot be trusted or parsed."""


REQUIRED_TOP_LEVEL = {
    "schema_version",
    "captured_at_utc",
    "blender_version",
    "file",
    "context",
    "scene",
    "objects",
    "collections",
    "materials",
    "datablock_counts",
}


def load_scene_facts(path: str | Path) -> dict[str, Any]:
    """Load and validate a JSON snapshot from disk."""
    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise SceneFactsError(f"File snapshot tidak ditemukan: {source}")

    try:
        raw = source.read_text(encoding="utf-8")
    except OSError as exc:
        raise SceneFactsError(f"Tidak dapat membaca snapshot: {exc}") from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SceneFactsError(
            f"JSON tidak valid pada baris {exc.lineno}, kolom {exc.colno}: {exc.msg}"
        ) from exc

    issues = validate_scene_facts(data)
    if issues:
        joined = "\n- ".join(issues)
        raise SceneFactsError(f"Snapshot tidak memenuhi kontrak schema:\n- {joined}")
    return data


def validate_scene_facts(data: Any) -> list[str]:
    """Return validation errors. Warnings are reported by summarize_scene_facts."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["Akar JSON harus berupa object/dictionary."]

    missing = sorted(REQUIRED_TOP_LEVEL - set(data.keys()))
    if missing:
        errors.append("Field wajib tidak ditemukan: " + ", ".join(missing))

    version = data.get("schema_version")
    if version != 1:
        errors.append(f"schema_version harus 1; ditemukan {version!r}.")

    for key in ("captured_at_utc", "blender_version"):
        if not isinstance(data.get(key), str) or not data.get(key).strip():
            errors.append(f"{key} harus berupa string tidak kosong.")

    for key in ("file", "context", "scene", "collections", "datablock_counts"):
        if key in data and not isinstance(data[key], dict):
            errors.append(f"{key} harus berupa object/dictionary.")

    for key in ("objects", "materials"):
        value = data.get(key)
        if not isinstance(value, list):
            errors.append(f"{key} harus berupa array/list.")
        elif any(not isinstance(item, dict) for item in value):
            errors.append(f"Semua item pada {key} harus berupa object/dictionary.")

    objects = data.get("objects")
    if isinstance(objects, list):
        seen: set[str] = set()
        for index, item in enumerate(objects):
            if not isinstance(item, dict):
                continue
            name = item.get("name")
            object_type = item.get("type")
            if not isinstance(name, str) or not name.strip():
                errors.append(f"objects[{index}].name harus berupa string tidak kosong.")
            elif name in seen:
                errors.append(f"Nama object duplikat pada snapshot: {name!r}.")
            else:
                seen.add(name)
            if not isinstance(object_type, str) or not object_type.strip():
                errors.append(f"objects[{index}].type harus berupa string tidak kosong.")
            dimensions = item.get("dimensions")
            if dimensions is not None:
                if not isinstance(dimensions, (list, tuple)) or len(dimensions) != 3:
                    errors.append(f"objects[{index}].dimensions harus berisi 3 angka.")
                elif not all(_is_number(v) for v in dimensions):
                    errors.append(f"objects[{index}].dimensions mengandung nilai non-numerik.")

    materials = data.get("materials")
    if isinstance(materials, list):
        for index, item in enumerate(materials):
            if isinstance(item, dict) and item.get("name") is not None and not isinstance(item.get("name"), str):
                errors.append(f"materials[{index}].name harus berupa string atau null.")

    counts = data.get("datablock_counts")
    if isinstance(counts, dict):
        for key, value in counts.items():
            if not isinstance(value, int) or value < 0:
                errors.append(f"datablock_counts.{key} harus integer >= 0.")

    return errors


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _fmt_vector(value: Any, digits: int = 3) -> str:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        return "tidak tersedia"
    if not all(_is_number(v) for v in value):
        return "tidak valid"
    return "(" + ", ".join(f"{float(v):.{digits}f}" for v in value) + ")"


def _safe_text(value: Any, fallback: str = "tidak tersedia") -> str:
    if value is None or value == "":
        return fallback
    if isinstance(value, (str, int, float, bool)):
        return str(value)
    return json.dumps(value, ensure_ascii=False, default=str)


def fingerprint_scene_facts(data: dict[str, Any]) -> str:
    """Stable SHA-256 fingerprint; capture timestamp is intentionally excluded."""
    stable = dict(data)
    stable.pop("captured_at_utc", None)
    encoded = json.dumps(
        stable,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def summarize_scene_facts(
    data: dict[str, Any],
    *,
    max_objects: int = 50,
    max_materials: int = 30,
) -> dict[str, Any]:
    """Build a deterministic, compact summary from verified JSON fields."""
    errors = validate_scene_facts(data)
    if errors:
        raise SceneFactsError("Snapshot tidak valid: " + "; ".join(errors))

    file_info = data.get("file", {})
    context = data.get("context", {})
    scene = data.get("scene", {})
    counts = data.get("datablock_counts", {})
    objects = data.get("objects", [])
    materials = data.get("materials", [])

    object_rows: list[dict[str, Any]] = []
    for item in objects[:max_objects]:
        object_rows.append({
            "name": item.get("name"),
            "type": item.get("type"),
            "dimensions": item.get("dimensions"),
            "location": item.get("location"),
            "rotation_euler_degrees": item.get("rotation_euler_degrees"),
            "scale": item.get("scale"),
            "data_name": item.get("data_name"),
            "collections": item.get("collections", []),
            "materials": item.get("materials", []),
            "mesh": item.get("mesh"),
        })

    material_rows: list[dict[str, Any]] = []
    for item in materials[:max_materials]:
        material_rows.append({
            "name": item.get("name"),
            "users": item.get("users"),
            "use_nodes": item.get("use_nodes"),
            "roughness_legacy": item.get("roughness_legacy"),
            "metallic_legacy": item.get("metallic_legacy"),
            "nodes": item.get("nodes", []),
        })

    warnings: list[str] = []
    reported_object_count = counts.get("objects")
    if isinstance(reported_object_count, int) and reported_object_count != len(objects):
        warnings.append(
            "Jumlah objects dalam array berbeda dari datablock_counts.objects; "
            "gunakan daftar objects sebagai jumlah object scene yang dibaca."
        )

    summary = {
        "schema_version": data.get("schema_version"),
        "captured_at_utc": data.get("captured_at_utc"),
        "blender_version": data.get("blender_version"),
        "file": {
            "filepath": file_info.get("filepath"),
            "file_name": file_info.get("file_name"),
            "is_saved": file_info.get("is_saved"),
            "is_dirty": file_info.get("is_dirty"),
        },
        "context": {
            "scene": context.get("scene"),
            "workspace": context.get("workspace"),
            "view_layer": context.get("view_layer"),
            "active_object": context.get("active_object"),
            "selected_objects": context.get("selected_objects", []),
        },
        "scene": {
            "name": scene.get("name"),
            "frame_current": scene.get("frame_current"),
            "frame_start": scene.get("frame_start"),
            "frame_end": scene.get("frame_end"),
            "unit_system": scene.get("unit_system"),
            "length_unit": scene.get("length_unit"),
            "scale_length": scene.get("scale_length"),
            "gravity": scene.get("gravity"),
            "camera": scene.get("camera"),
            "render": scene.get("render"),
            "world": scene.get("world"),
        },
        "object_count": len(objects),
        "object_type_counts": _count_object_types(objects),
        "objects": object_rows,
        "objects_omitted": max(0, len(objects) - len(object_rows)),
        "materials": material_rows,
        "materials_omitted": max(0, len(materials) - len(material_rows)),
        "collections": data.get("collections", {}),
        "datablock_counts": counts,
        "warnings": warnings,
        "fingerprint": fingerprint_scene_facts(data),
    }
    return summary


def _count_object_types(objects: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in objects:
        kind = str(item.get("type", "UNKNOWN"))
        counts[kind] = counts.get(kind, 0) + 1
    return dict(sorted(counts.items()))


def build_scene_context_text(data: dict[str, Any], *, max_chars: int = 7_000) -> str:
    """Produce an explicit-facts-only prompt section for the local LLM."""
    summary = summarize_scene_facts(data)
    file_info = summary["file"]
    scene = summary["scene"]
    context = summary["context"]

    lines = [
        "=== FAKTA SCENE BLENDER (HASIL PEMBACAAN DETERMINISTIK MCP) ===",
        "ATURAN: Semua butir di bawah berasal dari snapshot JSON. Jangan menebak data yang tidak tercantum.",
        f"Snapshot UTC: {summary['captured_at_utc']}",
        f"Blender: {summary['blender_version']}",
        f"File .blend: {_safe_text(file_info.get('file_name'))}",
        f"Path: {_safe_text(file_info.get('filepath'))}",
        f"Tersimpan: {_safe_text(file_info.get('is_saved'))}; perubahan belum disimpan: {_safe_text(file_info.get('is_dirty'))}",
        f"Scene: {_safe_text(scene.get('name'))}; workspace: {_safe_text(context.get('workspace'))}; view layer: {_safe_text(context.get('view_layer'))}",
        f"Satuan: {_safe_text(scene.get('unit_system'))} / {_safe_text(scene.get('length_unit'))}; scale_length: {_safe_text(scene.get('scale_length'))}",
        f"Object aktif: {_safe_text(context.get('active_object'))}; terpilih: {_safe_text(context.get('selected_objects', []))}",
        f"Jumlah object dalam scene aktif: {summary['object_count']}",
        "Rincian object (dimensi dan transformasi sesuai snapshot):",
    ]

    for item in summary["objects"]:
        lines.append(
            "- {name} | {kind} | dimensions={dims} | location={loc} | rotation_deg={rot} | scale={scale} | data={data} | collections={collections} | materials={materials}".format(
                name=_safe_text(item.get("name")),
                kind=_safe_text(item.get("type")),
                dims=_fmt_vector(item.get("dimensions")),
                loc=_fmt_vector(item.get("location")),
                rot=_fmt_vector(item.get("rotation_euler_degrees")),
                scale=_fmt_vector(item.get("scale")),
                data=_safe_text(item.get("data_name")),
                collections=_safe_text(item.get("collections", [])),
                materials=_safe_text(item.get("materials", [])),
            )
        )

    lines.append("Material yang tercatat:")
    for material in summary["materials"]:
        lines.append(
            f"- {_safe_text(material.get('name'))} | users={_safe_text(material.get('users'))} | use_nodes={_safe_text(material.get('use_nodes'))} | roughness_legacy={_safe_text(material.get('roughness_legacy'))} | metallic_legacy={_safe_text(material.get('metallic_legacy'))}"
        )

    lines.append("Jumlah datablock:")
    for key, value in sorted(summary["datablock_counts"].items()):
        lines.append(f"- {key}: {value}")

    if summary["warnings"]:
        lines.append("Catatan validasi:")
        lines.extend(f"- {warning}" for warning in summary["warnings"])

    lines.append(
        "PENTING: snapshot menunjukkan kondisi saat waktu capture, bukan jaminan kondisi scene setelahnya. "
        "Sebelum mengubah scene, baca ulang fakta terbaru bila ada kemungkinan scene berubah."
    )

    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[: max_chars - 80] + "\n...[fakta dipotong untuk batas konteks model]"
    return text
