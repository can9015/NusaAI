from __future__ import annotations

import asyncio
import json
import math
import shutil
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# Project layout:
# AIProjects/
#   NusantaraAI/
#     agent/test_scene_facts_reader_portable.py
#     blender_mcp/mcp/pyproject.toml
MCP_DIRECTORY = Path(__file__).resolve().parents[1] / "blender_mcp" / "mcp"
OUTPUT_FILE = Path(__file__).resolve().parent / "latest_scene_facts.json"
CURRENT_STAGE = "inisialisasi"


BLENDER_READ_ONLY_SCRIPT = r'''import bpy
import json
import math


def safe_value(value):
    """Convert Blender values into JSON-safe Python values."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if hasattr(value, "to_list"):
        try:
            return [safe_value(item) for item in value.to_list()]
        except Exception:
            pass
    if hasattr(value, "__len__") and not isinstance(value, (str, bytes, dict)):
        try:
            return [safe_value(item) for item in value]
        except Exception:
            pass
    try:
        return float(value)
    except Exception:
        return str(value)


def rotation_degrees(euler):
    return [round(math.degrees(float(axis)), 6) for axis in euler]


def socket_value(socket):
    try:
        return safe_value(socket.default_value)
    except Exception:
        return None


def material_facts(material):
    result = {
        "name": material.name,
        "users": int(material.users),
        "use_nodes": bool(material.use_nodes),
        "diffuse_color": safe_value(material.diffuse_color),
        "metallic_legacy": safe_value(getattr(material, "metallic", None)),
        "roughness_legacy": safe_value(getattr(material, "roughness", None)),
        "nodes": [],
    }
    if not material.use_nodes or material.node_tree is None:
        return result

    for node in material.node_tree.nodes:
        node_info = {
            "name": node.name,
            "type": node.bl_idname,
            "label": node.label,
            "inputs": {},
        }
        for socket in node.inputs:
            entry = {"value": socket_value(socket)}
            try:
                links = []
                for link in socket.links:
                    links.append({
                        "from_node": link.from_node.name,
                        "from_socket": link.from_socket.name,
                    })
                if links:
                    entry["links"] = links
            except Exception:
                pass
            node_info["inputs"][socket.name] = entry
        result["nodes"].append(node_info)
    return result


def object_facts(obj):
    item = {
        "name": obj.name,
        "type": obj.type,
        "data_name": getattr(getattr(obj, "data", None), "name", None),
        "location": safe_value(obj.location),
        "rotation_euler_radians": safe_value(obj.rotation_euler),
        "rotation_euler_degrees": rotation_degrees(obj.rotation_euler),
        "scale": safe_value(obj.scale),
        "dimensions": safe_value(obj.dimensions),
        "parent": obj.parent.name if obj.parent else None,
        "collections": sorted(collection.name for collection in obj.users_collection),
        "visible_viewport": not bool(obj.hide_viewport),
        "visible_render": not bool(obj.hide_render),
        "selected": bool(obj.select_get()),
        "materials": [],
    }

    data = getattr(obj, "data", None)
    if obj.type == "MESH" and data is not None:
        item["mesh"] = {
            "vertices": len(data.vertices),
            "edges": len(data.edges),
            "polygons": len(data.polygons),
            "loops": len(data.loops),
            "materials": [slot.material.name if slot.material else None for slot in obj.material_slots],
            "users": int(data.users),
        }
    elif obj.type == "CAMERA" and data is not None:
        item["camera"] = {
            "type": data.type,
            "lens_mm": safe_value(data.lens),
            "sensor_width_mm": safe_value(data.sensor_width),
            "sensor_height_mm": safe_value(data.sensor_height),
            "clip_start": safe_value(data.clip_start),
            "clip_end": safe_value(data.clip_end),
            "dof_enabled": bool(data.dof.use_dof),
            "dof_focus_object": data.dof.focus_object.name if data.dof.focus_object else None,
            "dof_aperture_fstop": safe_value(data.dof.aperture_fstop),
        }
    elif obj.type == "LIGHT" and data is not None:
        item["light"] = {
            "type": data.type,
            "color": safe_value(data.color),
            "energy": safe_value(data.energy),
            "use_shadow": safe_value(getattr(data, "use_shadow", None)),
            "shadow_soft_size": safe_value(getattr(data, "shadow_soft_size", None)),
            "angle": safe_value(getattr(data, "angle", None)),
            "shape": safe_value(getattr(data, "shape", None)),
            "size": safe_value(getattr(data, "size", None)),
            "size_y": safe_value(getattr(data, "size_y", None)),
            "spot_size_radians": safe_value(getattr(data, "spot_size", None)),
            "spot_size_degrees": safe_value(math.degrees(data.spot_size)) if hasattr(data, "spot_size") else None,
            "spot_blend": safe_value(getattr(data, "spot_blend", None)),
        }

    for slot in obj.material_slots:
        item["materials"].append(slot.material.name if slot.material else None)
    return item


def collection_tree(collection):
    return {
        "name": collection.name,
        "objects_direct": sorted(obj.name for obj in collection.objects),
        "children": [collection_tree(child) for child in sorted(collection.children, key=lambda c: c.name)],
    }


def world_facts(world):
    if world is None:
        return None
    result = {
        "name": world.name,
        "use_nodes": bool(world.use_nodes),
        "color": safe_value(world.color),
        "nodes": [],
    }
    if world.use_nodes and world.node_tree:
        for node in world.node_tree.nodes:
            node_info = {"name": node.name, "type": node.bl_idname, "inputs": {}}
            for socket in node.inputs:
                entry = {"value": socket_value(socket)}
                try:
                    links = [{"from_node": link.from_node.name, "from_socket": link.from_socket.name} for link in socket.links]
                    if links:
                        entry["links"] = links
                except Exception:
                    pass
                node_info["inputs"][socket.name] = entry
            result["nodes"].append(node_info)
    return result


scene = bpy.context.scene
view_layer = bpy.context.view_layer
active_obj = view_layer.objects.active if view_layer else None

materials = [material_facts(material) for material in sorted(bpy.data.materials, key=lambda m: m.name)]
objects = [object_facts(obj) for obj in sorted(scene.objects, key=lambda o: o.name)]

render = scene.render
engine = getattr(scene, "render", None)
render_facts = {
    "engine": scene.render.engine,
    "resolution_x": render.resolution_x,
    "resolution_y": render.resolution_y,
    "resolution_percentage": render.resolution_percentage,
    "pixel_aspect_x": render.pixel_aspect_x,
    "pixel_aspect_y": render.pixel_aspect_y,
    "fps": render.fps,
    "fps_base": render.fps_base,
    "image_format": render.image_settings.file_format,
    "color_mode": render.image_settings.color_mode,
    "film_transparent": render.film_transparent,
}

facts = {
    "schema_version": 1,
    "captured_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
    "blender_version": bpy.app.version_string,
    "file": {
        "filepath": bpy.data.filepath,
        "is_saved": bool(bpy.data.is_saved),
        "is_dirty": bool(bpy.data.is_dirty),
        "file_name": bpy.path.basename(bpy.data.filepath) if bpy.data.filepath else None,
    },
    "context": {
        "scene": scene.name,
        "workspace": bpy.context.workspace.name if bpy.context.workspace else None,
        "view_layer": view_layer.name if view_layer else None,
        "active_object": active_obj.name if active_obj else None,
        "selected_objects": sorted(obj.name for obj in bpy.context.selected_objects),
    },
    "scene": {
        "name": scene.name,
        "frame_current": scene.frame_current,
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "unit_system": scene.unit_settings.system,
        "length_unit": scene.unit_settings.length_unit,
        "scale_length": scene.unit_settings.scale_length,
        "gravity": safe_value(scene.gravity),
        "camera": scene.camera.name if scene.camera else None,
        "render": render_facts,
        "world": world_facts(scene.world),
    },
    "objects": objects,
    "collections": collection_tree(scene.collection),
    "materials": materials,
    "datablock_counts": {
        "objects": len(bpy.data.objects),
        "meshes": len(bpy.data.meshes),
        "curves": len(bpy.data.curves),
        "cameras": len(bpy.data.cameras),
        "lights": len(bpy.data.lights),
        "materials": len(bpy.data.materials),
        "collections": len(bpy.data.collections),
        "images": len(bpy.data.images),
        "worlds": len(bpy.data.worlds),
        "actions": len(bpy.data.actions),
        "scenes": len(bpy.data.scenes),
    },
}

result = {"scene_facts": facts}
'''


def _tool_error_text(tool_result: Any) -> str:
    """Return readable details from an MCP error response."""
    parts: list[str] = []
    for content in getattr(tool_result, "content", []) or []:
        text_value = getattr(content, "text", None)
        if text_value:
            parts.append(text_value)
    structured = getattr(tool_result, "structuredContent", None)
    if structured is None:
        structured = getattr(tool_result, "structured_content", None)
    if structured is not None:
        parts.append(json.dumps(structured, ensure_ascii=False, default=str))
    return "\n".join(parts) or repr(tool_result)


def _unwrap_scene_facts(value: Any) -> dict[str, Any] | None:
    """Unwrap supported Blender MCP response shapes without guessing scene facts."""
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            decoded = json.loads(stripped)
        except json.JSONDecodeError:
            return None
        return _unwrap_scene_facts(decoded)

    if not isinstance(value, dict):
        return None

    # MCP add-on returns {status: "ok", result: {...}} or {status: "error", message: ...}.
    if value.get("status") == "error":
        raise RuntimeError(str(value.get("message") or value))

    nested = value.get("scene_facts")
    if isinstance(nested, dict):
        return nested

    # Some MCP SDK versions expose the result as structuredContent; others serialize
    # the tool return value in content[0].text. Support both forms.
    nested_result = value.get("result")
    if nested_result is not None:
        found = _unwrap_scene_facts(nested_result)
        if found is not None:
            return found

    # Some MCP versions wrap the add-on response as JSON inside a text field.
    for key in ("structuredContent", "structured_content", "output", "text"):
        nested_value = value.get(key)
        if nested_value is not None:
            found = _unwrap_scene_facts(nested_value)
            if found is not None:
                return found

    # The payload itself is the scene facts only when its expected top-level shape exists.
    if "objects" in value and "scene" in value and "datablock_counts" in value:
        return value

    return None


def parse_facts(tool_result: Any) -> dict[str, Any]:
    """Parse the execute_blender_code result, not captured stdout markers."""
    structured = getattr(tool_result, "structuredContent", None)
    if structured is None:
        structured = getattr(tool_result, "structured_content", None)
    if structured is not None:
        facts = _unwrap_scene_facts(structured)
        if facts is not None:
            return facts

    raw_text_parts: list[str] = []
    for content in getattr(tool_result, "content", []) or []:
        text_value = getattr(content, "text", None)
        if text_value:
            raw_text_parts.append(text_value)
            facts = _unwrap_scene_facts(text_value)
            if facts is not None:
                return facts

    preview = "\n--- MCP content ---\n".join(raw_text_parts)
    if not preview:
        preview = "<MCP tidak mengirim content text atau structuredContent>"
    raise RuntimeError(
        "Respons execute_blender_code tidak memuat objek scene_facts. "
        "Respons mentah (maksimal 5000 karakter):\n" + preview[-5000:]
    )


async def run_reader() -> dict[str, Any]:
    global CURRENT_STAGE
    CURRENT_STAGE = "memeriksa direktori MCP dan executable uv"
    if not MCP_DIRECTORY.is_dir():
        raise FileNotFoundError(
            f"Folder MCP tidak ditemukan: {MCP_DIRECTORY}\n"
            "Pastikan folder blender_mcp berada sejajar dengan folder agent di dalam NusantaraAI."
        )

    uv_path = shutil.which("uv")
    if not uv_path:
        raise FileNotFoundError("Perintah 'uv' tidak ditemukan. Buka PowerShell baru dan periksa instalasi uv.")

    server = StdioServerParameters(
        command=uv_path,
        args=["--directory", str(MCP_DIRECTORY), "run", "blender-mcp", "--transport", "stdio"],
        env=None,
    )

    CURRENT_STAGE = "menjalankan MCP server melalui STDIO"
    async with stdio_client(server) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            CURRENT_STAGE = "inisialisasi sesi MCP"
            await session.initialize()
            CURRENT_STAGE = "membaca daftar tools MCP"
            listing = await session.list_tools()
            tool = next((item for item in listing.tools if item.name == "execute_blender_code"), None)
            if tool is None:
                available = ", ".join(item.name for item in listing.tools)
                raise RuntimeError(f"Tool execute_blender_code tidak ditemukan. Tools: {available}")

            properties = (tool.inputSchema or {}).get("properties", {})
            required = (tool.inputSchema or {}).get("required", [])
            code_key = next((key for key in ("code", "python_code", "script") if key in properties), None)
            if code_key is None:
                string_keys = [
                    key for key, definition in properties.items()
                    if definition.get("type") == "string"
                ]
                code_key = string_keys[0] if len(string_keys) == 1 else None
            if code_key is None:
                raise RuntimeError(
                    "Tidak dapat memastikan parameter kode pada schema execute_blender_code. "
                    f"Schema properties: {json.dumps(properties, ensure_ascii=False)}"
                )

            arguments: dict[str, Any] = {code_key: BLENDER_READ_ONLY_SCRIPT}
            missing_required = [key for key in required if key not in arguments]
            if missing_required:
                raise RuntimeError(
                    "Tool execute_blender_code memerlukan parameter tambahan yang belum diatur: "
                    + ", ".join(missing_required)
                )

            CURRENT_STAGE = "mengirim skrip read-only ke Blender melalui execute_blender_code"
            result = await session.call_tool("execute_blender_code", arguments=arguments)
            if getattr(result, "isError", False):
                raise RuntimeError("Blender MCP melaporkan error:\n" + _tool_error_text(result))
            CURRENT_STAGE = "memproses structured result dari execute_blender_code"
            return parse_facts(result)


def print_exception_tree(exc: BaseException, indent: str = "") -> None:
    """Print nested AnyIO/ExceptionGroup errors, including the original cause."""
    print(f"{indent}{type(exc).__name__}: {exc}", file=sys.stderr)
    tb = exc.__traceback__
    if tb is not None:
        traceback.print_tb(tb, file=sys.stderr)
    children = getattr(exc, "exceptions", None)
    if children:
        for index, child in enumerate(children, start=1):
            print(f"{indent}  [sub-exception {index}]", file=sys.stderr)
            print_exception_tree(child, indent + "    ")
    cause = getattr(exc, "__cause__", None)
    if cause is not None and not children:
        print(f"{indent}  [direct cause]", file=sys.stderr)
        print_exception_tree(cause, indent + "    ")


def main() -> int:
    print("NUSANTARA AI — DETERMINISTIC BLENDER SCENE FACTS READER v1.3")
    print(f"MCP directory : {MCP_DIRECTORY}")
    print(f"Output JSON   : {OUTPUT_FILE}")
    print("Mode          : READ ONLY (tidak membuat/mengubah/menghapus objek)")
    print()
    print("Pastikan Blender terbuka, file project yang benar sedang aktif, dan MCP Add-on aktif.")
    try:
        compile(BLENDER_READ_ONLY_SCRIPT, "<blender_read_only_script>", "exec")
    except SyntaxError as syntax_error:
        print("[ERROR] Skrip internal Blender tidak lolos pemeriksaan sintaks:")
        print(f"  Baris : {syntax_error.lineno}")
        print(f"  Kolom : {syntax_error.offset}")
        print(f"  Pesan : {syntax_error.msg}")
        return 2
    print("[OK] Sintaks skrip internal Blender valid.")
    print("[INFO] Output dikembalikan melalui variabel MCP `result` (bukan parsing print/stdout).")
    confirmation = input("Ketik YA untuk membaca data scene Blender: ").strip()
    if confirmation != "YA":
        print("Dibatalkan. Tidak ada perintah yang dikirim ke Blender.")
        return 0

    try:
        facts = asyncio.run(run_reader())
        OUTPUT_FILE.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
        objects = facts.get("objects", [])
        print("\n[OK] Data scene berhasil dibaca.")
        print(f"[OK] Blender       : {facts.get('blender_version')}")
        print(f"[OK] Scene         : {facts.get('context', {}).get('scene')}")
        print(f"[OK] File          : {facts.get('file', {}).get('filepath') or '(belum disimpan)'}")
        print(f"[OK] Jumlah objek  : {len(objects)}")
        print(f"[OK] Jumlah mesh   : {facts.get('datablock_counts', {}).get('meshes')}")
        print(f"[OK] Jumlah material: {len(facts.get('materials', []))}")
        print(f"[OK] JSON tersimpan: {OUTPUT_FILE}")
        print("\nObjek dalam scene aktif:")
        for obj in objects:
            dims = obj.get("dimensions")
            print(f"  - {obj.get('name')} | {obj.get('type')} | dimensions={dims}")
        return 0
    except BaseException as exc:
        print(f"\n[ERROR] Tahap gagal: {CURRENT_STAGE}", file=sys.stderr)
        print_exception_tree(exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
