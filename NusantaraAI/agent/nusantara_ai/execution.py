from __future__ import annotations

import json
import re
from typing import Any

from .blender_mcp import BlenderMCP
from .evidence import validate_python_code
from .planner import PlanValidationError, validate_plan
from .verification import VerificationEngine


class ExecutionRejected(RuntimeError):
    pass


def _safe_python_literal(value: Any) -> str:
    # Plan validation permits only simple JSON values; repr is safe after validation.
    return repr(value)



def validate_approved_plan(plan: dict[str, Any], existing_object_names: set[str]) -> dict[str, Any]:
    """Revalidate persisted plan data immediately before any Blender mutation."""
    if not isinstance(plan, dict):
        raise ExecutionRejected("Plan tersimpan bukan object JSON.")
    safety = plan.get("safety", {})
    if not isinstance(safety, dict) or safety.get("requires_explicit_approval") is not True:
        raise ExecutionRejected("Plan tidak memiliki persetujuan eksplisit.")
    if safety.get("existing_objects_mutable") is not False or safety.get("delete_allowed") is not False:
        raise ExecutionRejected("Plan tidak memenuhi kebijakan create-only.")
    try:
        validated = validate_plan(plan, existing_object_names=existing_object_names)
    except (PlanValidationError, TypeError, ValueError) as exc:
        raise ExecutionRejected("Plan tersimpan gagal validasi ulang: " + str(exc)) from exc
    output = dict(plan)
    output["operations"] = validated["operations"]
    output["safety"] = validated["safety"]
    return output


def build_action_script(operation: dict[str, Any]) -> str:
    op = operation.get("op")
    if op not in {"create_box", "create_road_strip"}:
        raise ExecutionRejected("Jenis operasi tidak tersedia di Execution Engine: " + str(op))
    name = operation.get("name")
    args = operation.get("args")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_ .-]{0,63}", name):
        raise ExecutionRejected("Nama object tidak lolos whitelist.")
    if not isinstance(args, dict) or not isinstance(args.get("collection"), str):
        raise ExecutionRejected("Argumen operation belum dinormalisasi melalui Planner/Plan Validator.")
    spec = {"name": name, "collection": args["collection"], "args": args}
    spec_literal = _safe_python_literal(spec)
    common = f'''
import bpy

spec = {spec_literal}
name = spec["name"]
collection_name = spec["collection"]
if bpy.data.objects.get(name) is not None:
    raise RuntimeError("Nama object sudah ada: " + name)

collection = bpy.data.collections.get(collection_name)
if collection is None:
    collection = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(collection)
else:
    # Reuse only a collection already linked somewhere under the active scene.
    # Never relink/move an existing collection as a side effect of object creation.
    def _is_in_scene(parent, target):
        for child in parent.children:
            if child == target or _is_in_scene(child, target):
                return True
        return False
    if not _is_in_scene(bpy.context.scene.collection, collection):
        raise RuntimeError("Collection exists but is not linked to the active scene; refusing to relink it automatically.")
'''
    if op == "create_box":
        code = common + '''
args = spec["args"]
dx, dy, dz = args["dimensions"]
hx, hy, hz = dx / 2.0, dy / 2.0, dz / 2.0
vertices = [
    (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
    (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
]
faces = [
    (0, 3, 2, 1), (4, 5, 6, 7),
    (0, 1, 5, 4), (1, 2, 6, 5),
    (2, 3, 7, 6), (3, 0, 4, 7),
]
mesh = bpy.data.meshes.new(name + "_Mesh")
mesh.from_pydata(vertices, [], faces)
mesh.update()
obj = bpy.data.objects.new(name, mesh)
collection.objects.link(obj)
obj.location = args["location"]
result = {
    "status": "ok", "operation": "create_box", "object": obj.name,
    "mesh": mesh.name, "vertices": len(mesh.vertices), "polygons": len(mesh.polygons),
    "dimensions_requested": args["dimensions"], "location": list(obj.location),
    "collection": collection.name,
}
'''
    elif op == "create_road_strip":
        code = common + '''
args = spec["args"]
points = args["points"]
half_width = args["width"] / 2.0
thickness = args["thickness"]
vertices = []
for index, point in enumerate(points):
    if index == 0:
        dx = points[1][0] - point[0]
        dy = points[1][1] - point[1]
    elif index == len(points) - 1:
        dx = point[0] - points[index - 1][0]
        dy = point[1] - points[index - 1][1]
    else:
        dx = points[index + 1][0] - points[index - 1][0]
        dy = points[index + 1][1] - points[index - 1][1]
    length = (dx * dx + dy * dy) ** 0.5
    if length < 1e-6:
        raise RuntimeError("Centerline memiliki dua titik berurutan/arah tangent yang degeneratif.")
    nx, ny = -dy / length, dx / length
    lx, ly = point[0] + nx * half_width, point[1] + ny * half_width
    rx, ry = point[0] - nx * half_width, point[1] - ny * half_width
    z_top = point[2]
    z_bottom = z_top - thickness
    vertices.extend([(lx, ly, z_top), (rx, ry, z_top), (lx, ly, z_bottom), (rx, ry, z_bottom)])
faces = []
for index in range(len(points) - 1):
    a = index * 4
    b = (index + 1) * 4
    faces.extend([
        (a, a + 1, b + 1, b),
        (a, b, b + 2, a + 2),
        (a + 1, a + 3, b + 3, b + 1),
        (a + 2, b + 2, b + 3, a + 3),
    ])
faces.extend([(0, 2, 3, 1), ((len(points)-1)*4, (len(points)-1)*4+1, (len(points)-1)*4+3, (len(points)-1)*4+2)])
mesh = bpy.data.meshes.new(name + "_Mesh")
mesh.from_pydata(vertices, [], faces)
mesh.update()
obj = bpy.data.objects.new(name, mesh)
collection.objects.link(obj)
result = {
    "status": "ok", "operation": "create_road_strip", "object": obj.name,
    "mesh": mesh.name, "vertices": len(mesh.vertices), "polygons": len(mesh.polygons),
    "width_requested": args["width"], "thickness_requested": thickness,
    "centerline_points": len(points), "dimensions": list(obj.dimensions),
    "collection": collection.name,
}
'''
    else:
        raise ExecutionRejected("Jenis operasi tidak tersedia di Execution Engine: " + str(op))
    validation = validate_python_code(code)
    if not validation.safe:
        raise ExecutionRejected("Script generator gagal validasi: " + "; ".join(validation.errors))
    return code


class ExecutionEngine:
    """Create-only Blender execution through fixed templates, never raw LLM code."""

    def __init__(self, mcp: BlenderMCP):
        self.mcp = mcp
        self.verifier = VerificationEngine(mcp)

    async def execute_approved_plan(self, plan: dict[str, Any]) -> dict[str, Any]:
        if not plan.get("safety", {}).get("requires_explicit_approval"):
            raise ExecutionRejected("Plan tidak memiliki aturan persetujuan eksplisit.")
        if plan.get("safety", {}).get("existing_objects_mutable") is not False or plan.get("safety", {}).get("delete_allowed") is not False:
            raise ExecutionRejected("Plan tidak memenuhi kebijakan create-only.")
        if not self.mcp.tool_available("execute_blender_code"):
            raise ExecutionRejected("Tool execute_blender_code tidak tersedia pada MCP.")

        before_facts = await self.verifier.capture()
        before_names = [str(item.get("name")) for item in before_facts.get("objects", []) if item.get("name")]
        plan = validate_approved_plan(plan, set(before_names))
        before_details = await self.verifier.capture_details(before_names)
        executed: list[dict[str, Any]] = []
        for operation in plan.get("operations", []):
            script = build_action_script(operation)
            # Approval is handled one level above, before this method is called.
            payload = await self.mcp.call("execute_blender_code", {"code": script})
            if payload.get("status") == "error":
                raise RuntimeError("Blender gagal menjalankan action: " + str(payload))
            executed.append({"step_id": operation["step_id"], "operation": operation["op"], "object": operation["name"], "tool_result": payload})

        verification = await self.verifier.verify_plan(plan, before_facts, before_details)
        return {"executed": executed, "verification": verification, "verified": verification["verified"]}
