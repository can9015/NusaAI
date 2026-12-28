from __future__ import annotations

import hashlib
import json
import math
from typing import Any

from .blender_mcp import BlenderMCP
from live_facts import extract_live_facts


def _close(left: Any, right: Any, tolerance: float = 1e-4) -> bool:
    if not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
        return left == right
    return math.isclose(float(left), float(right), rel_tol=tolerance, abs_tol=tolerance)


def _same_vector(left: Any, right: Any, tolerance: float = 1e-4) -> bool:
    if not isinstance(left, (list, tuple)) or not isinstance(right, (list, tuple)) or len(left) != len(right):
        return left == right
    return all(_close(a, b, tolerance) for a, b in zip(left, right))


def _object_map(facts: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(item.get("name")): item for item in facts.get("objects", []) if item.get("name")}


def _expected_road_dimensions(points: list[list[float]], width: float, thickness: float) -> list[float]:
    """Compute expected road-strip bounding dimensions using the executor's offsets."""
    vertices: list[tuple[float, float, float]] = []
    for index, point in enumerate(points):
        if index == 0:
            dx, dy = points[1][0] - point[0], points[1][1] - point[1]
        elif index == len(points) - 1:
            dx, dy = point[0] - points[index - 1][0], point[1] - points[index - 1][1]
        else:
            dx = points[index + 1][0] - points[index - 1][0]
            dy = points[index + 1][1] - points[index - 1][1]
        length = math.hypot(dx, dy)
        if length < 1e-6:
            raise ValueError("Road centerline memiliki tangent degeneratif; tidak dapat diverifikasi.")
        nx, ny = -dy / length, dx / length
        half_width = width / 2.0
        left = (point[0] + nx * half_width, point[1] + ny * half_width)
        right = (point[0] - nx * half_width, point[1] - ny * half_width)
        vertices.extend([
            (left[0], left[1], point[2]),
            (right[0], right[1], point[2]),
            (left[0], left[1], point[2] - thickness),
            (right[0], right[1], point[2] - thickness),
        ])
    return [
        max(vertex[axis] for vertex in vertices) - min(vertex[axis] for vertex in vertices)
        for axis in range(3)
    ]


class VerificationEngine:
    def __init__(self, mcp: BlenderMCP):
        self.mcp = mcp

    async def capture(self) -> dict[str, Any]:
        payloads = await self.mcp.preflight()
        facts = extract_live_facts(payloads)
        canonical = json.dumps(facts, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
        facts["fingerprint"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return facts

    async def capture_details(self, object_names: list[str]) -> dict[str, dict[str, Any]]:
        details: dict[str, dict[str, Any]] = {}
        for name in object_names:
            details[name] = await self.mcp.object_detail(name)
        return details

    def compare_existing(self, before: dict[str, dict[str, Any]], after: dict[str, dict[str, Any]]) -> list[str]:
        errors: list[str] = []
        for name, old in before.items():
            new = after.get(name)
            if new is None:
                errors.append(f"Object lama hilang dari scene: {name}")
                continue
            for field in ("type", "parent", "data_name"):
                if old.get(field) != new.get(field):
                    errors.append(f"Object lama {name}: field {field} berubah ({old.get(field)!r} -> {new.get(field)!r}).")
            for field in ("location", "rotation", "scale", "dimensions"):
                if not _same_vector(old.get(field), new.get(field)):
                    errors.append(f"Object lama {name}: {field} berubah.")
            for field in ("materials", "collections", "mesh", "modifiers", "constraints", "visibility"):
                # Compare these structured properties when the MCP detail tool
                # actually supplied them in the stored baseline. Missing fields
                # are not guessed; an unavailable property is not fabricated.
                if field in old and old.get(field) != new.get(field):
                    errors.append(f"Object lama {name}: {field} berubah atau tidak lagi tersedia.")
        return errors

    def verify_created(self, plan: dict[str, Any], after_facts: dict[str, Any], after_details: dict[str, dict[str, Any]]) -> list[str]:
        errors: list[str] = []
        after_objects = _object_map(after_facts)
        for operation in plan.get("operations", []):
            name = operation["name"]
            item = after_objects.get(name)
            if not item:
                errors.append(f"Object hasil tidak ditemukan setelah eksekusi: {name}")
                continue
            expected_type = "MESH" if operation["op"] in {"create_box", "create_road_strip"} else None
            if expected_type and item.get("type") != expected_type:
                errors.append(f"Object {name} memiliki tipe {item.get('type')}, diharapkan {expected_type}.")
            detail = after_details.get(name)
            if not detail:
                errors.append(f"Detail object hasil tidak tersedia: {name}")
                continue
            dimensions = detail.get("dimensions")
            if not isinstance(dimensions, list) or len(dimensions) != 3 or any(not isinstance(n, (int, float)) or not math.isfinite(float(n)) for n in dimensions):
                errors.append(f"Dimensi object {name} tidak valid atau tidak terbaca.")
                continue
            if any(float(n) <= 0 for n in dimensions):
                errors.append(f"Object {name} memiliki dimensi nol/negatif: {dimensions}.")
            expected_collection = operation.get("args", {}).get("collection")
            actual_collections = detail.get("collections")
            if expected_collection and isinstance(actual_collections, list) and expected_collection not in actual_collections:
                errors.append(f"Object {name} tidak terhubung ke collection yang direncanakan: {expected_collection}.")
            if operation["op"] == "create_box":
                expected = operation["args"]["dimensions"]
                if not _same_vector(dimensions, expected, tolerance=1e-3):
                    errors.append(f"Dimensi {name} tidak sesuai. Expected={expected}, actual={dimensions}.")
            elif operation["op"] == "create_road_strip":
                expected_dimensions = _expected_road_dimensions(
                    operation["args"]["points"],
                    float(operation["args"]["width"]),
                    float(operation["args"]["thickness"]),
                )
                if not _same_vector(dimensions, expected_dimensions, tolerance=1e-3):
                    errors.append(f"Dimensi road strip {name} tidak sesuai centerline/width/thickness. Expected={expected_dimensions}, actual={dimensions}.")
            meshes = detail.get("mesh")
            if isinstance(meshes, dict):
                verts = meshes.get("vertices")
                polys = meshes.get("polygons")
                if isinstance(verts, int) and verts < 3:
                    errors.append(f"Mesh {name} mempunyai kurang dari 3 vertex.")
                if isinstance(polys, int) and polys < 1:
                    errors.append(f"Mesh {name} tidak mempunyai polygon.")
                if operation["op"] == "create_box":
                    if isinstance(verts, int) and verts != 8:
                        errors.append(f"Mesh box {name} seharusnya memiliki 8 vertex; ditemukan {verts}.")
                    if isinstance(polys, int) and polys != 6:
                        errors.append(f"Mesh box {name} seharusnya memiliki 6 polygon; ditemukan {polys}.")
                elif operation["op"] == "create_road_strip":
                    point_count = len(operation["args"]["points"])
                    if isinstance(verts, int) and verts != point_count * 4:
                        errors.append(f"Mesh road {name} memiliki jumlah vertex tidak sesuai centerline.")
                    if isinstance(polys, int) and polys != (point_count - 1) * 4 + 2:
                        errors.append(f"Mesh road {name} memiliki jumlah polygon tidak sesuai centerline.")
        return errors

    async def verify_plan(self, plan: dict[str, Any], before_facts: dict[str, Any], before_details: dict[str, dict[str, Any]]) -> dict[str, Any]:
        after_facts = await self.capture()
        after_names = [str(item.get("name")) for item in after_facts.get("objects", []) if item.get("name")]
        after_details = await self.capture_details(after_names)
        errors = self.compare_existing(before_details, after_details)
        errors.extend(self.verify_created(plan, after_facts, after_details))
        before_names = set(_object_map(before_facts))
        after_names = set(_object_map(after_facts))
        expected_created = {op["name"] for op in plan.get("operations", [])}
        actual_created = after_names - before_names
        unexpected = actual_created - expected_created
        missing = expected_created - actual_created
        if unexpected:
            errors.append("Object tambahan di luar plan terdeteksi: " + ", ".join(sorted(unexpected)))
        if missing:
            errors.append("Object yang direncanakan tidak muncul sebagai object baru: " + ", ".join(sorted(missing)))
        before_fingerprint = before_facts.get("fingerprint")
        after_fingerprint = after_facts.get("fingerprint")
        return {
            "verified": not errors,
            "errors": errors,
            "before_object_count": before_facts.get("object_count"),
            "after_object_count": after_facts.get("object_count"),
            "created_objects": [op["name"] for op in plan.get("operations", [])],
            "before_fingerprint": before_fingerprint,
            "after_fingerprint": after_fingerprint,
            "existing_object_count_checked": len(before_details),
        }
