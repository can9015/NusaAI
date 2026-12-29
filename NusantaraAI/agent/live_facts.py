"""Deterministic extraction and answers for live Blender MCP facts.

This module contains no Blender mutations and no LLM calls. It converts known
MCP read-tool results into stable facts and answers narrow factual questions
without asking the language model to reconstruct counts or object lists.
Python 3.10+.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any


def _unwrap_result(value: Any) -> Any:
    """Unwrap common MCP `{status, result}` envelopes without guessing fields."""
    current = value
    for _ in range(4):
        if not isinstance(current, dict) or "result" not in current:
            break
        if current.get("status") not in (None, "ok"):
            break
        nested = current.get("result")
        if not isinstance(nested, dict):
            break
        current = nested
    return current


def parse_mcp_result(result: Any) -> dict[str, Any]:
    """Extract a JSON dictionary from structuredContent or text content."""
    is_error = getattr(result, "isError", getattr(result, "is_error", False))
    if is_error:
        raise ValueError("MCP menandai hasil sebagai error.")

    structured = getattr(
        result,
        "structuredContent",
        getattr(result, "structured_content", None),
    )
    if isinstance(structured, dict):
        parsed: Any = structured
    else:
        parsed = None
        for block in getattr(result, "content", []) or []:
            text_value = getattr(block, "text", None)
            if not text_value:
                continue
            try:
                candidate = json.loads(text_value)
            except (TypeError, json.JSONDecodeError):
                continue
            if isinstance(candidate, dict):
                parsed = candidate
                break
    if not isinstance(parsed, dict):
        raise ValueError("Hasil MCP tidak berisi object JSON yang dapat dibaca.")
    unwrapped = _unwrap_result(parsed)
    if not isinstance(unwrapped, dict):
        raise ValueError("Payload MCP setelah unwrap bukan object.")
    if unwrapped.get("status") not in (None, "ok"):
        raise ValueError(f"Status MCP bukan ok: {unwrapped.get('status')!r}")
    return unwrapped


def _walk_collection_tree(nodes: Any, output: list[dict[str, Any]]) -> None:
    if not isinstance(nodes, list):
        return
    for node in nodes:
        if not isinstance(node, dict):
            continue
        output.append(node)
        objects = node.get("objects")
        if isinstance(objects, list):
            for item in objects:
                if isinstance(item, dict) and isinstance(item.get("name"), str):
                    output.append({"_object": True, **item})
        _walk_collection_tree(node.get("children"), output)


def _normalize_collection_tree(nodes: Any, parent_path: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    if not isinstance(nodes, list):
        return normalized
    for node in nodes:
        if not isinstance(node, dict) or not isinstance(node.get("name"), str):
            continue
        name = node["name"]
        path = parent_path + (name,)
        direct_objects: list[dict[str, Any]] = []
        raw_objects = node.get("objects")
        if isinstance(raw_objects, list):
            for item in raw_objects:
                if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                    continue
                direct_objects.append({"name": item["name"], "type": item.get("type")})
        normalized.append({
            "name": name,
            "path": list(path),
            "objects": direct_objects,
            "children": _normalize_collection_tree(node.get("children"), path),
        })
    return normalized


def _flatten_collection_tree(nodes: Any, output: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    rows = output if output is not None else []
    if not isinstance(nodes, list):
        return rows
    for node in nodes:
        if not isinstance(node, dict):
            continue
        rows.append(node)
        _flatten_collection_tree(node.get("children"), rows)
    return rows


def extract_live_facts(tool_payloads: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Normalize the three preflight tool payloads into an explicit fact model."""
    objects_summary = tool_payloads.get("get_objects_summary", {})
    datablock_summary = tool_payloads.get("get_blendfile_summary_datablocks", {})
    path_summary = tool_payloads.get("get_blendfile_summary_path_info", {})

    # Some wrappers have already been unwrapped; tolerate one extra envelope.
    objects_summary = _unwrap_result(objects_summary)
    datablock_summary = _unwrap_result(datablock_summary)
    path_summary = _unwrap_result(path_summary)

    collection_tree = _normalize_collection_tree(objects_summary.get("collections", []))
    collection_entries = _flatten_collection_tree(collection_tree)
    memberships: dict[str, list[str]] = {}
    for collection in collection_entries:
        path_text = " / ".join(collection.get("path", []))
        for member in collection.get("objects", []):
            member_name = member.get("name")
            if isinstance(member_name, str):
                memberships.setdefault(member_name, []).append(path_text)

    raw_objects: list[dict[str, Any]] = []
    flat_objects = objects_summary.get("objects")
    if isinstance(flat_objects, list):
        raw_objects.extend(item for item in flat_objects if isinstance(item, dict))
    else:
        tree = objects_summary.get("collections", [])
        walked: list[dict[str, Any]] = []
        _walk_collection_tree(tree, walked)
        raw_objects.extend(item for item in walked if item.get("_object"))

    # De-duplicate objects if the server exposes both flat and nested views.
    objects: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for item in raw_objects:
        name = item.get("name")
        object_type = item.get("type")
        if not isinstance(name, str) or not isinstance(object_type, str):
            continue
        if name in seen_names:
            continue
        seen_names.add(name)
        provided_collections = item.get("collections")
        member_paths = list(memberships.get(name, []))
        if isinstance(provided_collections, list):
            member_paths.extend(value for value in provided_collections if isinstance(value, str))
        elif isinstance(item.get("collection"), str):
            member_paths.append(item["collection"])
        unique_member_paths = list(dict.fromkeys(member_paths))
        objects.append({
            "name": name,
            "type": object_type,
            "data_name": item.get("data_name"),
            "selected": item.get("selected") if isinstance(item.get("selected"), bool) else None,
            "visible": item.get("visible") if isinstance(item.get("visible"), bool) else None,
            "collection": item.get("collection") or (unique_member_paths[0] if unique_member_paths else None),
            "collections": unique_member_paths,
        })

    counts = datablock_summary.get("datablock_counts")
    if not isinstance(counts, dict):
        counts = {}
    clean_counts = {
        str(key): value
        for key, value in counts.items()
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0
    }

    collections_tree: list[dict[str, Any]] = []
    _walk_collection_tree(objects_summary.get("collections", []), collections_tree)
    collection_node_names = [
        item.get("name") for item in collection_entries
        if isinstance(item.get("name"), str)
    ]

    selected_values = [item["selected"] for item in objects if item["selected"] is not None]
    selected_names = [item["name"] for item in objects if item["selected"] is True]

    return {
        "available": bool(tool_payloads),
        "scene_name": objects_summary.get("scene_name"),
        "active_workspace": objects_summary.get("active_workspace"),
        "active_object": objects_summary.get("active_object"),
        "object_mode": objects_summary.get("object_mode"),
        "camera_object": objects_summary.get("camera_object"),
        "objects": objects,
        "object_count": len(objects),
        "object_type_counts": _count_types(objects),
        "selected_object_names": selected_names,
        "selected_object_count": len(selected_names) if len(selected_values) == len(objects) else None,
        "selection_complete": len(selected_values) == len(objects),
        "datablock_counts": clean_counts,
        "collections": collection_tree,
        "collections_in_hierarchy": collection_node_names,
        "file": {
            "filepath": path_summary.get("filepath"),
            "is_saved": path_summary.get("is_saved"),
            "is_dirty": path_summary.get("is_dirty"),
            "age_seconds": path_summary.get("age_seconds"),
            "file_size_bytes": path_summary.get("file_size_bytes"),
            "backups": path_summary.get("backups"),
        },
        "tools_succeeded": sorted(tool_payloads.keys()),
    }


def _count_types(objects: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in objects:
        kind = item["type"]
        counts[kind] = counts.get(kind, 0) + 1
    return dict(sorted(counts.items()))


def build_live_context_text(facts: dict[str, Any]) -> str:
    """Render only extracted facts; label missing values explicitly."""
    if not facts.get("available"):
        return "FAKTA LIVE: tidak tersedia; jangan mengklaim keadaan scene saat ini."
    lines = [
        "=== FAKTA LIVE BLENDER (PREFLIGHT MCP GILIRAN INI) ===",
        f"Scene: {facts.get('scene_name')!r}",
        f"Workspace aktif: {facts.get('active_workspace')!r}",
        f"Object aktif: {facts.get('active_object')!r}",
        f"Jumlah object dari daftar object unik: {facts.get('object_count')}",
        "Daftar object (nama dan tipe):",
    ]
    for item in facts.get("objects", []):
        lines.append(
            f"- {item['name']} | {item['type']} | selected={item.get('selected')} "
            f"| collections={item.get('collections', [])}"
        )
    lines.append("Hierarki Collection yang dilaporkan MCP:")
    collection_entries = _flatten_collection_tree(facts.get("collections", []))
    if collection_entries:
        for item in collection_entries:
            depth = max(0, len(item.get("path", [])) - 1)
            lines.append(
                f"- {'  ' * depth}{item.get('name')} | direct_objects="
                f"{len(item.get('objects', []))} | path={' / '.join(item.get('path', []))}"
            )
    else:
        lines.append("- Tidak tersedia dari payload live.")
    lines.append(f"Selected object names: {facts.get('selected_object_names')}")
    lines.append(f"Selection complete: {facts.get('selection_complete')}")
    lines.append("Jumlah datablock yang benar-benar diberikan tool:")
    if facts.get("datablock_counts"):
        for key, value in sorted(facts["datablock_counts"].items()):
            lines.append(f"- {key}: {value}")
    else:
        lines.append("- Tidak tersedia dari tool live.")
    file_info = facts.get("file", {})
    lines.extend([
        "Status file live:",
        f"- filepath: {file_info.get('filepath')!r}",
        f"- is_saved: {file_info.get('is_saved')!r}",
        f"- is_dirty: {file_info.get('is_dirty')!r}",
        "PERINGATAN: jumlah datablock mesh bukan jumlah object MESH.",
        "Jangan mengarang nama material, mesh datablock, atau properti yang tidak ada di payload live.",
        "=== AKHIR FAKTA LIVE BLENDER ===",
    ])
    return "\n".join(lines)


def _format_datablock_counts(facts: dict[str, Any]) -> str:
    counts = facts.get("datablock_counts", {})
    if not counts:
        return "Jumlah datablock tidak tersedia dari hasil live MCP."
    preferred = ["all_ids", "objects", "meshes", "curves", "cameras", "lights", "materials", "collections", "images", "libraries", "scenes", "worlds", "actions", "texts", "screens", "workspaces"]
    rows = [f"- {key}: {counts[key]}" for key in preferred if key in counts]
    rows.extend(f"- {key}: {value}" for key, value in sorted(counts.items()) if key not in preferred)
    return "Jumlah datablock LIVE dari `get_blendfile_summary_datablocks`:\n" + "\n".join(rows) + "\n\nCatatan: `meshes` adalah jumlah mesh datablock, bukan jumlah object bertipe MESH. `collections` mengikuti angka datablock yang dilaporkan Blender; root `Scene Collection` pada hierarchy tidak otomatis dihitung sebagai datablock collection."


def _format_objects(facts: dict[str, Any]) -> str:
    objects = facts.get("objects", [])
    if not objects:
        return "Tool live belum memberikan daftar object yang dapat diverifikasi."
    rows = ["Daftar object LIVE dari `get_objects_summary`:"]
    for index, item in enumerate(objects, 1):
        rows.append(f"{index}. {item['name']} — {item['type']}")
    rows.append(f"Total object terdaftar: {len(objects)}")
    rows.append("Jumlah object per tipe: " + ", ".join(f"{k}={v}" for k, v in facts.get("object_type_counts", {}).items()))
    if facts.get("selection_complete"):
        rows.append(f"Object terpilih: {facts.get('selected_object_names')} (total {facts.get('selected_object_count')})")
    else:
        rows.append("Status selected tidak lengkap dari payload live; jumlah object terpilih belum dapat diverifikasi.")
    return "\n".join(rows)


def _format_collection_hierarchy(facts: dict[str, Any]) -> str:
    entries = _flatten_collection_tree(facts.get("collections", []))
    if not entries:
        reported_count = facts.get("datablock_counts", {}).get("collections")
        count_note = (
            f" Blender melaporkan {reported_count} datablock Collection."
            if isinstance(reported_count, int) else ""
        )
        return (
            "Hierarki dan keanggotaan Collection tidak tersedia pada payload live MCP."
            + count_note
            + " Jumlah datablock tidak memberikan nama, struktur parent-child, atau daftar anggota; "
            "hal ini bukan bukti bahwa Collection kosong."
        )
    lines = ["Hierarki Collection LIVE:"]
    for item in entries:
        depth = max(0, len(item.get("path", [])) - 1)
        members = item.get("objects", [])
        lines.append(f"{'  ' * depth}- {item.get('name')} (object langsung: {len(members)})")
        for member in members:
            lines.append(
                f"{'  ' * (depth + 1)}• {member.get('name')} | "
                f"{member.get('type') or 'tipe tidak dilaporkan'}"
            )
    return "\n".join(lines)


def _format_collection_members(user_text: str, facts: dict[str, Any]) -> str:
    query = " " + _normalize_task_match(user_text) + " "
    entries = _flatten_collection_tree(facts.get("collections", []))
    if not entries:
        reported_count = facts.get("datablock_counts", {}).get("collections")
        count_note = (
            f" MCP hanya melaporkan {reported_count} datablock Collection."
            if isinstance(reported_count, int) else ""
        )
        return (
            "Hierarki dan keanggotaan Collection tidak tersedia pada payload live Blender MCP."
            + count_note
            + " Jumlah datablock tidak membuktikan nama, parent-child, atau anggota Collection; "
            "Collection tidak boleh dianggap kosong."
        )

    if re.search(r"\b(?:NAMA_COLLECTION|NAMA\s+COLLECTION|<COLLECTION_NAME>)\b", user_text, flags=re.IGNORECASE):
        available = ", ".join(str(item.get("name")) for item in entries if item.get("name"))
        return (
            "NAMA_COLLECTION masih merupakan placeholder, bukan nama Collection yang bisa dicari. "
            "Nama Collection yang dilaporkan live: " + (available or "tidak tersedia") + "."
        )

    matches = [
        item for item in entries
        if item.get("name")
        and _normalize_task_match(str(item["name"])) != "collection"
        and f" {_normalize_task_match(str(item['name']))} " in query
    ]
    if not matches:
        # Permit the literal generic name only when the live hierarchy actually
        # contains a Collection named exactly 'Collection'.
        generic = [
            item for item in entries
            if item.get("name") and str(item["name"]).casefold() == "collection"
            and re.search(r"\bcollection\b", user_text, flags=re.IGNORECASE)
        ]
        matches = generic
    if not matches:
        available = ", ".join(str(item.get("name")) for item in entries if item.get("name"))
        return (
            "Tidak ada nama Collection yang cocok dengan permintaan pada hierarki live. "
            "Collection yang dilaporkan: " + (available or "tidak tersedia") + "."
        )
    # Prefer the most specific full name when a prompt contains both the word
    # Collection and a named Collection such as AI_QWEN_TEST.
    item = max(
        matches,
        key=lambda value: (
            len(_normalize_task_match(str(value.get("name", ""))).split()),
            len(_normalize_task_match(str(value.get("name", "")))),
        ),
    )
    lines = [
        f"Anggota langsung Collection LIVE: {item.get('name')}",
        f"- Path: {' / '.join(item.get('path', []))}",
    ]
    members = item.get("objects", [])
    if members:
        lines.extend(
            f"- {member.get('name')} | {member.get('type') or 'tipe tidak dilaporkan'}"
            for member in members
        )
    else:
        lines.append("- Tidak ada object langsung yang dilaporkan pada Collection ini.")
    children = item.get("children", [])
    if children:
        lines.append("Collection anak: " + ", ".join(child.get("name", "") for child in children))
    return "\n".join(lines)


def _format_object_collection_membership(user_text: str, facts: dict[str, Any]) -> str | None:
    query = " " + _normalize_task_match(user_text) + " "
    for item in facts.get("objects", []):
        name = str(item.get("name") or "")
        normalized = _normalize_task_match(name)
        if normalized and f" {normalized} " in query:
            collections = item.get("collections", [])
            if collections:
                return f"Collection LIVE untuk object {name}:\n" + "\n".join(f"- {value}" for value in collections)
            return (
                f"Tool live tidak melaporkan keanggotaan Collection untuk object {name}. "
                "Saya tidak akan menyimpulkan Collection dari nama object."
            )
    return None


def _format_file(facts: dict[str, Any]) -> str:
    info = facts.get("file", {})
    filepath = info.get("filepath")
    is_saved = info.get("is_saved")
    is_dirty = info.get("is_dirty")
    if is_saved is None and filepath is None:
        return "Informasi file live tidak tersedia dari MCP."
    path_text = filepath if filepath else "(filepath kosong / belum memiliki path tersimpan)"
    lines = [
        "Informasi file Blender LIVE dari `get_blendfile_summary_path_info`:",
        f"- Filepath: {path_text}",
        f"- Is saved: {is_saved}",
        f"- Is dirty: {is_dirty}",
    ]
    if is_saved is False:
        lines.append("- Kesimpulan: file belum disimpan ke lokasi .blend.")
    if is_dirty is True:
        lines.append("- Kesimpulan: ada perubahan pada sesi yang belum disimpan.")
    for key in ("age_seconds", "file_size_bytes", "backups"):
        if info.get(key) is not None:
            lines.append(f"- {key}: {info[key]}")
    return "\n".join(lines)


def _format_decisions(memory: Any, project_id: str) -> str:
    decisions = memory.list_decisions(project_id, statuses={"approved"}, limit=50)
    if not decisions:
        return "Belum ada keputusan desain berstatus APPROVED di memori proyek."
    lines = ["Keputusan desain APPROVED (data SQLite):"]
    for idx, item in enumerate(decisions, 1):
        lines.append(f"{idx}. [{item['status'].upper()}] {item['category']} — {item['title']}: {item['content']}")
    return "\n".join(lines)


def _format_tasks(memory: Any, project_id: str) -> str:
    tasks = memory.list_tasks(project_id, statuses={"planned", "in_progress", "blocked"}, limit=50)
    if not tasks:
        return "Tidak ada task aktif (planned, in_progress, blocked) di memori proyek."
    lines = ["Task aktif dari SQLite (bukan bukti object sudah dibuat):"]
    for idx, item in enumerate(tasks, 1):
        lines.append(f"{idx}. [{item['status'].upper()}] {item['title']}: {item['description']}")
    return "\n".join(lines)


def _format_source_distinction(facts: dict[str, Any], memory: Any, project_id: str) -> str:
    latest = memory.get_latest_snapshot(project_id)
    if latest:
        snapshot_time = latest.get("captured_at_utc")
        try:
            dt = datetime.fromisoformat(str(snapshot_time).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            age = max(0, int((datetime.now(timezone.utc) - dt.astimezone(timezone.utc)).total_seconds()))
            age_text = f"{age // 60} menit {age % 60} detik"
        except (TypeError, ValueError):
            age_text = "umur tidak dapat dihitung"
    else:
        snapshot_time = None
        age_text = "belum ada snapshot tersimpan"
    return "\n".join([
        "1. FAKTA LIVE BLENDER: hasil pembacaan MCP pada giliran ini; dipakai untuk object, jumlah datablock, dan status file saat ini.",
        f"   - Tool live berhasil: {', '.join(facts.get('tools_succeeded', [])) or 'tidak ada'}.",
        f"   - Object yang terdeteksi sekarang: {facts.get('object_count', 'tidak diketahui')}.",
        "2. SNAPSHOT JSON / SNAPSHOT SQLITE: rekaman historis saat diambil, bukan kondisi live.",
        f"   - Waktu capture snapshot terakhir: {snapshot_time or 'belum tersedia'}; umur sekarang: {age_text}.",
        "   - Snapshot tidak boleh digunakan untuk mengoreksi fakta live yang berbeda.",
        "3. MEMORI PROYEK: keputusan desain dan status task yang tersimpan di SQLite; bukan fakta geometri Blender.",
        "   - Keputusan APPROVED menjadi batasan desain; task PLANNED/IN_PROGRESS bukan bukti implementasi.",
        "   - Gunakan live MCP untuk fakta keberadaan object, SQLite untuk keputusan dan task.",
    ])


def _normalize_task_match(value: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", str(value).casefold(), flags=re.UNICODE))


def format_live_object_detail(detail: dict[str, Any], object_name: str, user_text: str = "") -> str:
    """Display only properties returned by the read-only Blender MCP detail tool."""
    if not isinstance(detail, dict):
        return f"Detail object {object_name} tidak tersedia dalam bentuk data yang dapat dibaca."
    nested = detail.get("object")
    if isinstance(nested, dict):
        detail = {**detail, **nested}
    if not detail.get("name"):
        detail = {**detail, "name": object_name}

    q = user_text.casefold()
    requested: set[str] = set()
    if any(term in q for term in ("dimensi", "dimensions", "ukuran", "posisi", "position", "lokasi", "location", "rotasi", "rotation", "skala", "scale", "transformasi")):
        requested.update(("location", "rotation", "scale", "dimensions"))
    if "material" in q:
        requested.add("materials")
    if "modifier" in q:
        requested.add("modifiers")
    if "collection" in q or "koleksi" in q or "parent" in q:
        requested.update(("collections", "parent"))
    if any(term in q for term in ("mesh", "topologi", "vertex", "polygon")):
        requested.update(("mesh", "data_name"))
    if any(term in q for term in ("visibility", "visible", "terlihat")):
        requested.add("visibility")

    fields = [
        ("name", "Nama"),
        ("type", "Tipe"),
        ("data_name", "Data datablock"),
        ("parent", "Parent"),
        ("location", "Location (nilai dari MCP)"),
        ("rotation", "Rotation (nilai dari MCP)"),
        ("scale", "Scale"),
        ("dimensions", "Dimensions (nilai dari MCP)"),
        ("collections", "Collection"),
        ("materials", "Material"),
        ("mesh", "Statistik mesh"),
        ("modifiers", "Modifier"),
        ("constraints", "Constraint"),
        ("visibility", "Visibility"),
    ]
    selected = [
        (key, label) for key, label in fields
        if key in detail and (not requested or key in requested or key in {"name", "type"})
    ]
    lines = [f"DETAIL OBJECT LIVE dari Blender MCP: {object_name}"]
    if selected:
        for key, label in selected:
            value = detail[key]
            rendered = json.dumps(value, ensure_ascii=False, default=str) if isinstance(value, (dict, list)) else str(value)
            lines.append(f"- {label}: {rendered}")
    else:
        lines.append("Tool detail tidak mengembalikan properti yang dapat ditampilkan untuk pertanyaan ini.")
    missing = [label for key, label in fields if requested and key in requested and key not in detail]
    if missing:
        lines.append("Properti yang diminta tetapi tidak dilaporkan MCP: " + ", ".join(missing) + ".")
    lines.append("Catatan: hanya nilai yang dikembalikan tool live yang ditampilkan; tidak ada properti yang diperkirakan.")
    return "\n".join(lines)


def _format_saved_task_lookup(user_text: str, memory: Any, project_id: str) -> str:
    """Return saved task state from SQLite, preferring an exact title mentioned by the user."""
    tasks = memory.list_tasks(project_id, statuses=None, limit=100)
    query = " " + _normalize_task_match(user_text) + " "
    for item in tasks:
        title = str(item.get("title") or "").strip()
        normalized_title = _normalize_task_match(title)
        if normalized_title and f" {normalized_title} " in query:
            lines = [
                "STATUS TASK TERSIMPAN (sumber: SQLite Memory Brain)",
                f"- Judul: {title}",
                f"- Status: {str(item.get('status') or 'unknown').upper()}",
            ]
            for field, label in (
                ("task_id", "Task ID"),
                ("description", "Deskripsi"),
                ("result", "Hasil"),
                ("created_at", "Dibuat"),
                ("updated_at", "Diperbarui"),
            ):
                value = item.get(field)
                if value not in (None, ""):
                    lines.append(f"- {label}: {value}")
            evidence = item.get("evidence_json")
            if evidence:
                try:
                    decoded = json.loads(evidence) if isinstance(evidence, str) else evidence
                except (TypeError, json.JSONDecodeError):
                    decoded = None
                if decoded:
                    lines.append(f"- Evidence tersimpan: {json.dumps(decoded, ensure_ascii=False)}")
            lines.append("Catatan: status task berasal dari memori proyek; ini bukan bukti bahwa perubahan sudah dibuat di Blender.")
            return "\n".join(lines)

    if not tasks:
        return "Tidak ada task yang tersimpan di SQLite Memory Brain untuk project ini."

    active_only = any(word in user_text.casefold() for word in ("aktif", "belum selesai", "planned", "in_progress", "blocked"))
    selected = [
        item for item in tasks
        if not active_only or item.get("status") in {"planned", "in_progress", "blocked"}
    ]
    if not selected:
        return "Tidak ada task aktif (planned, in_progress, blocked) di SQLite Memory Brain."
    heading = "Task aktif yang tersimpan di SQLite:" if active_only else "Daftar task tersimpan di SQLite:"
    lines = [heading]
    for index, item in enumerate(selected, 1):
        lines.append(
            f"{index}. [{str(item.get('status') or 'unknown').upper()}] "
            f"{item.get('title', '(tanpa judul)')}: {item.get('description', '')}"
        )
    lines.append("Status task bukan bukti bahwa object atau perubahan tersebut sudah ada di Blender.")
    return "\n".join(lines)


def answer_deterministic_query(
    user_text: str,
    live_facts: dict[str, Any],
    memory: Any,
    project_id: str,
) -> str | None:
    """Answer narrow fact/memory queries from data; return None for creative tasks."""
    text = re.sub(r"\s+", " ", user_text.casefold()).strip()
    if not text:
        return None

    # Check memory queries before looking for modeling verbs in a saved task title.
    words = set(re.findall(r"[^\W_]+", text, flags=re.UNICODE))
    task_lookup_cues = (
        "status", "tersimpan", "aktif", "belum selesai", "planned",
        "in progress", "blocked", "riwayat", "detail", "rincian",
        "daftar", "judul", "lihat",
    )
    if ({"task", "tugas"} & words) and any(cue in text for cue in task_lookup_cues):
        return _format_saved_task_lookup(user_text, memory, project_id)

    if ("keputusan" in text and any(word in text for word in ("desain", "memori", "tersimpan", "approved"))) or "decision" in text:
        return _format_decisions(memory, project_id)

    # Never fabricate an empty/current scene report when no live MCP payload was read.
    if not live_facts.get("available"):
        return None

    asks_source_comparison = (
        (("bedakan" in text or "perbedaan" in text or "bandingkan" in text)
         and all(term in text for term in ("live", "snapshot", "memori")))
        or ("hasil pembacaan" in text and "mcp" in text and "snapshot" in text)
        or (
            "mcp" in text
            and ("snapshot" in text or "historis" in text)
            and any(cue in text for cue in ("berasal", "sumber", "asal"))
        )
    )
    if asks_source_comparison:
        return _format_source_distinction(live_facts, memory, project_id)

    if "audit" in text and ("scene" in text or "blender" in text):
        return "AUDIT LIVE SCENE (data deterministik MCP)\n\n" + "\n\n".join((
            _format_objects(live_facts),
            _format_datablock_counts(live_facts),
            _format_file(live_facts),
        ))

    collection_words = "collection" in text or "koleksi" in text
    asks_collection_members = collection_words and any(
        cue in text for cue in (
            "anggota", "isi", "berisi", "object dalam", "objek dalam",
            "object di", "objek di", "di collection", "dalam collection",
        )
    )
    if asks_collection_members:
        collection_answer = _format_collection_members(user_text, live_facts)
        if collection_answer is not None:
            return collection_answer
    if collection_words:
        object_answer = _format_object_collection_membership(user_text, live_facts)
        if object_answer is not None:
            return object_answer
    asks_collection_hierarchy = collection_words and any(
        cue in text for cue in ("hierarki", "struktur", "daftar", "semua", "apa saja", "di scene", "dalam scene", "saat ini", "sekarang")
    )
    if asks_collection_hierarchy:
        return _format_collection_hierarchy(live_facts)

    asks_object_list = (
        ("object" in text or "objek" in text)
        and any(word in text for word in ("nama", "jenis", "tipe", "daftar", "semua", "ada", "berapa"))
        and not any(word in text for word in ("material", "modifier", "detail", "dimensi", "ukuran", "collection", "koleksi"))
    )
    if asks_object_list:
        return _format_objects(live_facts)

    if "datablock" in text and any(word in text for word in ("jumlah", "berapa", "count", "rincian", "total")):
        return _format_datablock_counts(live_facts)

    if ("file" in text and any(word in text for word in ("blender", "blend", "status", "informasi", "path", "simpan"))) or "is_saved" in text:
        return _format_file(live_facts)

    if ("keputusan" in text and any(word in text for word in ("desain", "memori", "tersimpan", "approved"))) or "decision" in text:
        return _format_decisions(memory, project_id)

    if ("task" in text or "tugas" in text) and any(word in text for word in ("aktif", "tersisa", "belum selesai", "planned", "berjalan")):
        return _format_tasks(memory, project_id)

    if "object terpilih" in text or "selected object" in text or "yang terpilih" in text:
        if live_facts.get("selection_complete"):
            return f"Object terpilih menurut live MCP: {live_facts.get('selected_object_names')} (jumlah {live_facts.get('selected_object_count')})."
        return "Informasi selection belum lengkap pada payload live MCP; belum dapat diverifikasi."

    return None
