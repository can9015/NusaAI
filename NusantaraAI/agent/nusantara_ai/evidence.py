from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from typing import Any


DANGEROUS_IMPORTS = {"os", "sys", "subprocess", "socket", "requests", "urllib", "pathlib", "shutil", "ctypes"}
DANGEROUS_CALLS = {"eval", "exec", "compile", "open", "__import__", "input"}
DANGEROUS_ATTRS = {"remove", "unlink", "delete", "save_as_mainfile", "open_mainfile", "quit_blender", "read_factory_settings"}
KNOWN_INVALID_CALLS = {
    "scene.collection.objects.add": "CollectionObjects adalah collection.objects dan method yang benar adalah .link(obj), bukan .add(obj).",
    "bpy.context.scene.collection.objects.add": "Gunakan bpy.context.scene.collection.objects.link(obj).",
    "obj.link": "Object bukan pemilik method link untuk menghubungkan object ke collection. Gunakan collection.objects.link(obj).",
    "mesh_obj.link": "Object bukan pemilik method link untuk menghubungkan object ke collection. Gunakan collection.objects.link(obj).",
    "layers_collections.add": "ViewLayer.layer_collection bukan API untuk menambahkan Collection. Gunakan parent_collection.children.link(new_collection).",
    "new_collection.uid": "Collection UID bukan API yang digunakan CollectionObjects.link pada Blender Python API yang dirujuk di katalog ini.",
}


@dataclass
class ValidationReport:
    safe: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checked_code_blocks: int = 0
    api_calls: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "safe": self.safe,
            "errors": self.errors,
            "warnings": self.warnings,
            "checked_code_blocks": self.checked_code_blocks,
            "api_calls": self.api_calls,
        }


def _attribute_path(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _attribute_path(node.value)
        return (parent + "." if parent else "") + node.attr
    return ""


def _has_required_call_arguments(node: ast.Call, required: set[str], allowed: set[str]) -> tuple[bool, str | None]:
    positional_names = list(required)[:len(node.args)]
    supplied = set(positional_names)
    for keyword in node.keywords:
        if keyword.arg is None:
            return False, "Pemanggilan API dengan **kwargs tidak dapat diverifikasi secara statis."
        supplied.add(keyword.arg)
    unknown = supplied - allowed
    if unknown:
        return False, "Parameter API tidak dikenal: " + ", ".join(sorted(unknown))
    missing = required - supplied
    if missing:
        return False, "Parameter wajib belum diberikan: " + ", ".join(sorted(missing))
    if len(node.args) > len(allowed):
        return False, "Jumlah argumen positional melebihi signature yang dikurasi."
    return True, None


def _infer_static_blender_type(node: ast.AST, known: dict[str, str]) -> str | None:
    if isinstance(node, ast.Name):
        return known.get(node.id)
    if isinstance(node, ast.Attribute):
        if _attribute_path(node) in {"bpy.context.scene.collection", "bpy.context.collection"}:
            return "Collection"
        return None
    if isinstance(node, ast.Call):
        path = _attribute_path(node.func)
        if path.endswith("collections.new") or path.endswith("collections.get"):
            return "Collection"
        if path.endswith("objects.new") or path.endswith("objects.get"):
            return "Object"
        if path.endswith("meshes.new") or path.endswith("meshes.get"):
            return "Mesh"
        if path.endswith("materials.new") or path.endswith("materials.get"):
            return "Material"
    return None


def _infer_module_assignment_types(tree: ast.Module) -> dict[str, str]:
    """Infer only obvious top-level Blender datablock constructors and aliases."""
    known: dict[str, str] = {}
    for _ in range(3):
        changed = False
        for statement in tree.body:
            if isinstance(statement, ast.Assign):
                targets = statement.targets
                value = statement.value
            elif isinstance(statement, ast.AnnAssign):
                targets = [statement.target]
                value = statement.value
            else:
                continue
            if value is None:
                continue
            inferred = _infer_static_blender_type(value, known)
            if inferred is None:
                continue
            for target in targets:
                if isinstance(target, ast.Name) and known.get(target.id) != inferred:
                    known[target.id] = inferred
                    changed = True
        if not changed:
            break
    return known


def validate_python_code(code: str) -> ValidationReport:
    report = ValidationReport(safe=True, checked_code_blocks=1)
    if not code.strip():
        report.safe = False
        report.errors.append("Kode kosong.")
        return report
    if len(code) > 20000:
        report.safe = False
        report.errors.append("Kode melebihi batas 20.000 karakter.")
        return report
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as exc:
        report.safe = False
        report.errors.append(f"Sintaks Python tidak valid: {exc}")
        return report

    inferred_types = _infer_module_assignment_types(tree)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".", 1)[0]
                if root in DANGEROUS_IMPORTS:
                    report.errors.append(f"Import berisiko tidak diizinkan: {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".", 1)[0]
            if root in DANGEROUS_IMPORTS:
                report.errors.append(f"Import berisiko tidak diizinkan: {node.module}")
        elif isinstance(node, ast.Name) and node.id in DANGEROUS_CALLS:
            report.errors.append(f"Pemanggilan nama berisiko tidak diizinkan: {node.id}")
        elif isinstance(node, ast.Call):
            path = _attribute_path(node.func)
            if path in DANGEROUS_ATTRS or path.rsplit(".", 1)[-1] in DANGEROUS_ATTRS:
                report.errors.append(f"Operasi mutasi/destruktif ditolak oleh pemeriksaan awal: {path}")
            for invalid_path, explanation in KNOWN_INVALID_CALLS.items():
                if path == invalid_path or path.endswith("." + invalid_path):
                    report.errors.append(f"API Blender tidak valid: {path}. {explanation}")
            if path.endswith("from_pydata"):
                ok, message = _has_required_call_arguments(node, {"vertices", "edges", "faces"}, {"vertices", "edges", "faces", "shade_flat"})
                if not ok:
                    report.errors.append("Mesh.from_pydata: " + str(message))
            if path.endswith("objects.link"):
                ok, message = _has_required_call_arguments(node, {"object"}, {"object"})
                if not ok:
                    report.errors.append("CollectionObjects.link: " + str(message))
                elif node.args:
                    argument_type = _infer_static_blender_type(node.args[0], inferred_types)
                    if argument_type is not None and argument_type != "Object":
                        report.errors.append(
                            "CollectionObjects.link mengharapkan Object, tetapi argumen diketahui bertipe "
                            + argument_type + ". Gunakan collection.objects.link(object), bukan Collection atau Mesh."
                        )
                receiver = node.func.value if isinstance(node.func, ast.Attribute) else None
                owner = receiver.value if isinstance(receiver, ast.Attribute) and receiver.attr == "objects" else None
                owner_type = _infer_static_blender_type(owner, inferred_types) if owner is not None else None
                if owner_type is not None and owner_type != "Collection":
                    report.errors.append(
                        "Pemilik .objects.link diketahui bertipe " + owner_type + "; API ini harus dipanggil pada Collection."
                    )
            if path.endswith("children.link"):
                ok, message = _has_required_call_arguments(node, {"child"}, {"child"})
                if not ok:
                    report.errors.append("CollectionChildren.link: " + str(message))
                elif node.args:
                    argument_type = _infer_static_blender_type(node.args[0], inferred_types)
                    if argument_type is not None and argument_type != "Collection":
                        report.errors.append(
                            "CollectionChildren.link mengharapkan Collection, tetapi argumen diketahui bertipe "
                            + argument_type + ". Gunakan parent_collection.children.link(child_collection)."
                        )
                receiver = node.func.value if isinstance(node.func, ast.Attribute) else None
                owner = receiver.value if isinstance(receiver, ast.Attribute) and receiver.attr == "children" else None
                owner_type = _infer_static_blender_type(owner, inferred_types) if owner is not None else None
                if owner_type is not None and owner_type != "Collection":
                    report.errors.append(
                        "Pemilik .children.link diketahui bertipe " + owner_type + "; API ini harus dipanggil pada Collection."
                    )
            if path.endswith("meshes.new"):
                ok, message = _has_required_call_arguments(node, {"name"}, {"name"})
                if not ok:
                    report.errors.append("BlendDataMeshes.new: " + str(message))
            if path.endswith("objects.new"):
                ok, message = _has_required_call_arguments(node, {"name", "object_data"}, {"name", "object_data"})
                if not ok:
                    report.errors.append("BlendDataObjects.new: " + str(message))
            if path.endswith("objects.add"):
                report.errors.append("CollectionObjects.add bukan method Blender Python API. Gunakan collection.objects.link(obj).")
            if any(token in path for token in ("bpy.data", "bpy.context", "bmesh")):
                report.api_calls.append(path)

    report.errors = list(dict.fromkeys(report.errors))
    report.safe = not report.errors
    if report.safe:
        report.warnings.append("Pemeriksaan AST berhasil; ini bukan sandbox dan bukan bukti bahwa seluruh API runtime valid.")
    return report


def validate_answer(answer: str) -> ValidationReport:
    report = ValidationReport(safe=True)
    blocks = re.findall(r"```(?:python|py)\s*\n(.*?)```", answer, flags=re.IGNORECASE | re.DOTALL)
    report.checked_code_blocks = len(blocks)
    for index, block in enumerate(blocks, 1):
        result = validate_python_code(block)
        for error in result.errors:
            report.errors.append(f"Blok kode {index}: {error}")
        for warning in result.warnings:
            report.warnings.append(f"Blok kode {index}: {warning}")
        report.api_calls.extend(result.api_calls)
    report.api_calls = list(dict.fromkeys(report.api_calls))
    report.errors = list(dict.fromkeys(report.errors))
    report.safe = not report.errors
    if not blocks:
        report.warnings.append("Tidak ada blok Python yang diperiksa; validasi hanya mencakup sintaks/kode contoh, bukan seluruh klaim prose.")
    return report
