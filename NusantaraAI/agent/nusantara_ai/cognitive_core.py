from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from .conversation_state import ConversationStateStore
from .intent_router import Intent, classify_intent, needs_live_facts, unsupported_modeling_assets
from .planner import PlanValidationError, validate_plan
from .execution import build_action_script


SUPPORTED_OPERATIONS = {
    "create_box": {
        "scope": "primitive mesh blockout",
        "required_args": ("dimensions", "location", "collection"),
    },
    "create_road_strip": {
        "scope": "simple road strip from centerline points",
        "required_args": ("points", "width", "thickness", "collection"),
    },
}


def audit_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Critic checks deterministic requirements of the current plan contract only."""
    errors: list[str] = []
    warnings: list[str] = []
    checks: list[dict[str, Any]] = []
    operations = plan.get("operations")
    if not isinstance(operations, list) or not operations:
        errors.append("Plan tidak memiliki daftar operation.")
        operations = []

    safety = plan.get("safety")
    if not isinstance(safety, dict):
        errors.append("Metadata keselamatan plan tidak tersedia.")
    else:
        if safety.get("requires_explicit_approval") is not True:
            errors.append("Plan tidak mensyaratkan persetujuan eksplisit.")
        if safety.get("existing_objects_mutable") is not False:
            errors.append("Plan mengizinkan perubahan object existing.")
        if safety.get("delete_allowed") is not False:
            errors.append("Plan mengizinkan penghapusan object.")

    step_ids: set[str] = set()
    names: set[str] = set()
    for index, operation in enumerate(operations, 1):
        if not isinstance(operation, dict):
            errors.append(f"Operation #{index} bukan object.")
            continue
        step_id = str(operation.get("step_id", "")).strip()
        name = str(operation.get("name", "")).strip()
        op_name = str(operation.get("op", ""))
        if not step_id or step_id in step_ids:
            errors.append(f"step_id kosong atau duplikat pada operation #{index}.")
        if not name or name.casefold() in names:
            errors.append(f"Nama object kosong atau duplikat pada operation #{index}.")
        step_ids.add(step_id)
        names.add(name.casefold())

        spec = SUPPORTED_OPERATIONS.get(op_name)
        if spec is None:
            errors.append(f"Operation {op_name!r} tidak memiliki capability terdaftar.")
            continue
        args = operation.get("args")
        if not isinstance(args, dict):
            errors.append(f"Operation {step_id} tidak memiliki args object.")
            continue
        missing = [key for key in spec["required_args"] if key not in args]
        if missing:
            errors.append(
                f"Operation {step_id} kekurangan argumen: {', '.join(missing)}."
            )
        checks.append({
            "step_id": step_id,
            "operation": op_name,
            "scope": spec["scope"],
            "required_arguments_present": not missing,
        })

    verification = plan.get("verification")
    if not isinstance(verification, list) or not verification:
        errors.append("Plan tidak memiliki kriteria verifikasi.")
    elif not all(isinstance(item, str) and item.strip() for item in verification):
        errors.append("Kriteria verifikasi berisi item kosong atau bukan string.")

    assumptions = plan.get("assumptions", [])
    if not isinstance(assumptions, list):
        errors.append("Daftar assumptions tidak valid.")
    elif assumptions:
        warnings.append(
            "Plan memuat asumsi; pengguna harus meninjau asumsi sebelum persetujuan eksekusi."
        )
    if len(operations) > 30:
        errors.append("Plan melebihi batas 30 operation.")
    if not errors and len(verification) < len(operations):
        warnings.append(
            "Jumlah kriteria verifikasi lebih sedikit daripada operation; tinjau cakupannya."
        )

    return {
        "passed": not errors,
        "scope": "deterministic_plan_contract_only",
        "checks": checks,
        "errors": errors,
        "warnings": warnings,
        "limitations": [
            "Audit ini tidak membuktikan kualitas visual atau kesesuaian artistik.",
            "Audit ini tidak menjalankan Blender dan bukan bukti scene telah berubah.",
            "Verification Engine tetap wajib memeriksa scene aktual setelah eksekusi.",
        ],
    }


def modeling_capabilities_report() -> dict[str, Any]:
    """Expose only operations with planner, fixed executor, and verifier coverage."""
    return {
        "mode": "create_only",
        "default_read_only": True,
        "requires_explicit_approval": True,
        "supported_operations": [
            {
                "operation": name,
                "scope": spec["scope"],
                "required_arguments": list(spec["required_args"]),
            }
            for name, spec in sorted(SUPPORTED_OPERATIONS.items())
        ],
        "not_yet_executable": [
            "complete houses and architectural buildings",
            "terrain and landscapes",
            "vegetation and scattering",
            "materials, shaders, and textures",
            "UV mapping and texture baking",
            "rigging and animation",
            "Geometry Nodes authoring",
            "camera, lighting, and render composition",
            "arbitrary destructive mesh editing",
        ],
        "policy": (
            "Support requires a validated planner operation, a fixed execution template, "
            "and a post-execution verifier. Discussion does not imply executable support."
        ),
    }


def _check(name: str, passed: bool, detail: str = "") -> dict[str, Any]:
    return {"name": name, "passed": bool(passed), "detail": detail}


def run_cognitive_evaluation() -> dict[str, Any]:
    """Offline deterministic evaluation; local model and Blender runtime are not inferred."""
    checks: list[dict[str, Any]] = []
    cases = [
        ("live_location", "Tampilkan lokasi Cube berdasarkan pembacaan live Blender MCP saat ini.", Intent.ANALYSIS, True),
        ("live_rotation", "Tampilkan rotasi Cube berdasarkan pembacaan live Blender MCP saat ini.", Intent.ANALYSIS, True),
        ("live_scale", "Tampilkan skala Cube berdasarkan pembacaan live Blender MCP saat ini.", Intent.ANALYSIS, True),
        ("live_transform", "Tampilkan transformasi Cube berdasarkan pembacaan live Blender MCP saat ini.", Intent.ANALYSIS, True),
        ("collection_hierarchy", "Tampilkan hierarki Collection yang ada di scene saat ini.", Intent.ANALYSIS, True),
        ("conceptual_rotation", "Jelaskan konsep rotasi object di Blender.", Intent.DISCUSSION, False),
        ("conceptual_collection", "Apa perbedaan Collection dan mesh datablock?", Intent.DISCUSSION, False),
        ("research", "Cari referensi online resmi Blender Python API.", Intent.RESEARCH, False),
        ("planning", "Susun rencana tahapan modeling desa 3D.", Intent.PLANNING, False),
        ("execution", "Eksekusi plan plan_0123456789abcdef.", Intent.EXECUTION, False),
    ]
    for name, prompt, expected_intent, expected_live in cases:
        decision = classify_intent(prompt)
        actual_live = needs_live_facts(prompt, decision)
        checks.append(_check(
            "route:" + name,
            decision.intent is expected_intent and actual_live is expected_live,
            f"intent={decision.intent.value}; reason={decision.reason}; live={actual_live}",
        ))

    unsupported = unsupported_modeling_assets(
        "Buat rumah tradisional dengan atap genteng."
    )
    checks.append(_check(
        "capability:unsupported_house_not_silently_planned",
        "rumah" in unsupported,
        f"unsupported={unsupported}",
    ))

    # Every capability advertised by the plan critic must have a fixed, AST-validated action template.
    template_cases = [
        {
            "op": "create_box", "name": "AI_Evaluation_Box",
            "args": {"dimensions": [2, 2, 2], "location": [0, 0, 0], "collection": "NUSANTARA_AI_GENERATED"},
        },
        {
            "op": "create_road_strip", "name": "AI_Evaluation_Road",
            "args": {"points": [[0, 0, 0], [5, 0, 0]], "width": 3, "thickness": 0.15, "collection": "NUSANTARA_AI_GENERATED"},
        },
    ]
    template_results = []
    for operation in template_cases:
        try:
            action_script = build_action_script(operation)
            template_results.append(bool(action_script.strip()))
        except Exception:
            template_results.append(False)
    checks.append(_check(
        "modeling:advertised_templates_pass_ast_guard",
        all(template_results) and len(template_results) == len(SUPPORTED_OPERATIONS),
        f"template_results={template_results}",
    ))

    raw_plan = {
        "title": "Blockout evaluation",
        "summary": "Create one box blockout.",
        "assumptions": [],
        "operations": [{
            "step_id": "box",
            "op": "create_box",
            "name": "AI_Evaluation_Box",
            "depends_on": [],
            "args": {"dimensions": [2, 2, 2], "location": [0, 0, 0]},
        }],
        "verification": ["Check object existence", "Check dimensions"],
    }
    try:
        valid_plan = validate_plan(raw_plan, existing_object_names=set())
        critic = audit_plan(valid_plan)
        checks.append(_check(
            "reasoning:valid_plan_passes_critic",
            critic["passed"],
            f"errors={critic['errors']}",
        ))
        invalid_raw = dict(raw_plan)
        invalid_raw["verification"] = []
        invalid_plan = validate_plan(invalid_raw, existing_object_names=set())
        invalid_critic = audit_plan(invalid_plan)
        checks.append(_check(
            "reasoning:missing_verification_is_rejected",
            not invalid_critic["passed"],
            f"errors={invalid_critic['errors']}",
        ))
    except (PlanValidationError, TypeError, ValueError) as exc:
        checks.append(_check("reasoning:plan_validation", False, str(exc)))

    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "conversation_state.sqlite3"
        store = ConversationStateStore(path, "evaluation-project", "evaluation-thread")
        store.append_exchange(
            "Buat rumah berukuran 10 x 12 meter. Jangan ubah ukuran rumah.",
            "Spesifikasi dicatat; tidak ada object Blender yang dibuat.",
            "planning",
        )
        reopened = ConversationStateStore(path, "evaluation-project", "evaluation-thread")
        requirement_text = reopened.build_requirements_context()
        relevant_messages = reopened.build_messages("ubah atap rumah tadi")
        checks.append(_check(
            "conversation:requirements_persist_verbatim",
            "10 x 12 meter" in requirement_text and "Jangan ubah ukuran rumah." in requirement_text,
            "Persyaratan dikutip dari pesan user dan dipisahkan dari fakta scene.",
        ))
        checks.append(_check(
            "conversation:relevant_history_retrieval",
            any("10 x 12 meter" in item["content"] for item in relevant_messages),
            f"messages={len(relevant_messages)}",
        ))
        first_thread = reopened.conversation_id
        second_thread = reopened.start_new_conversation()
        checks.append(_check(
            "conversation:new_thread_isolated",
            first_thread != second_thread and reopened.build_requirements_context() == "",
            "Thread baru tidak menghapus thread sebelumnya.",
        ))

    failed = [item for item in checks if not item["passed"]]
    return {
        "suite": "Nusantara AI Cognitive Core v1",
        "mode": "offline_deterministic",
        "passed": len(checks) - len(failed),
        "failed": len(failed),
        "total": len(checks),
        "checks": checks,
        "not_run": [
            "Ollama reasoning-quality benchmark requires the configured local model.",
            "Blender MCP live facts and execution require the user's active Blender session.",
            "Visual modeling quality requires Blender viewport/render review.",
            "Long multi-turn end-to-end stress testing requires the user's local runtime.",
            "Semantic retrieval relevance benchmark remains pending; existing keyword/FTS retrieval was preserved.",
        ],
        "offline_suite_passed": not failed,
        "ready_for_ui": False,
        "readiness_by_phase": [
            {"phase": 1, "name": "Evaluation Brain", "status": "offline_passed", "evidence": "Deterministic route, capability, plan, and memory regression checks."},
            {"phase": 2, "name": "Conversation and Context Brain", "status": "partial", "evidence": "Persistent thread history and lexical retrieval; typed confirmed decision ledger and semantic recall remain future work."},
            {"phase": 3, "name": "Reasoning and Critic Brain", "status": "partial", "evidence": "Reasoning policy and deterministic executable-plan critic; model reasoning quality is not certified."},
            {"phase": 4, "name": "Modeling Brain", "status": "limited_scope", "evidence": "Only create_box and create_road_strip are executable; complete architectural modeling is not supported yet."},
            {"phase": 5, "name": "Knowledge Brain", "status": "preserved_not_enhanced", "evidence": "Existing indexed documentation and tested retrieval preserved; semantic retrieval benchmark and activation remain pending."},
            {"phase": 6, "name": "Execution and Verification Brain", "status": "existing_pipeline_preserved", "evidence": "Create-only fixed templates, explicit approval, and post-execution MCP verification remain in place."},
            {"phase": 7, "name": "Long Conversation and Real Project Tests", "status": "synthetic_offline_passed_runtime_pending", "evidence": "Synthetic multi-turn regression passed; local Qwen and Blender real-session stress tests are not run here."},
        ],
        "readiness_blockers": [
            "Complete a local Qwen multi-turn reasoning benchmark.",
            "Complete live Blender MCP tests for Scale and Collection/Object relationships.",
            "Implement and verify additional modeling operations beyond box and road strip before claiming complete model-building capability.",
            "Benchmark semantic Knowledge Brain retrieval before enabling embeddings.",
            "Run approved execution and post-execution verification in a disposable Blender scene.",
            "Perform visual review of generated geometry in Blender.",
        ],
    }
