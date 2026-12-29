# Nusantara AI Cognitive Core v1

## Purpose

Cognitive Core v1 adds persistent conversation history, a verbatim user-requirement candidate ledger, a deterministic plan critic, a truthful modeling capability report, and an offline evaluation command.

## Storage isolation

The conversation database is stored separately at runtime/conversation_state.sqlite3. It does not migrate, rewrite, or import into the existing Memory Brain or Knowledge Brain databases. If its integrity check fails, the agent falls back to the existing in-memory history and reports a warning; it does not overwrite the damaged file.

Set NUSA_CONVERSATION_ID to select a named conversation thread. The active thread selection is persisted across CLI restarts. The CLI command /newchat starts an isolated new thread without deleting earlier conversation history.

## Offline evaluation

Run from NusantaraAI/agent:

    uv run nusantara-ai cognitive-audit

The deterministic suite checks routing, capability boundaries, plan criticism, conversation persistence, relevant history retrieval, and thread isolation. It does not claim the local Ollama model, Blender MCP live scene, actual Blender execution, or visual quality passed.

## Conversation guarantees

- Exchanges are scoped by project and conversation ID.
- User requirement candidates are exact quotations from user messages.
- Assistant text is never promoted into the user requirement ledger.
- Conversation retrieval uses recent and lexical-relevant exchanges with message and character budgets.
- Conversation text is not a source of current Blender scene facts.
- Conflicting old and new requirements must be surfaced instead of silently guessed.

## Reasoning critic

The deterministic critic checks the supported operation registry, required arguments, unique names and step IDs, create-only safety flags, explicit approval, and verification criteria. It does not prove visual quality, API behavior beyond existing validators, or actual scene state.

## Modeling capability boundary

Only create_box and create_road_strip are currently covered by the planner validator, fixed execution templates, and post-execution verifier. Complete buildings, terrain, vegetation, materials, UV, rigging, animation, Geometry Nodes, camera, lighting, render composition, and destructive edits remain unsupported for automatic execution. This report is intentionally conservative.

## Before UI readiness

The offline suite is necessary but insufficient. Final readiness also requires:
- local tests with the configured Qwen/Ollama model;
- long multi-turn end-to-end conversation tests;
- live Blender MCP inspection including object transforms and Collection relationships;
- approved execution in a disposable test scene;
- post-execution verification and visual review in Blender.


## Readiness meaning

A successful cognitive-audit means only that the deterministic offline suite passed. It does not mean the complete agent is ready for UI. The report therefore emits offline_suite_passed separately from ready_for_ui and lists each of the seven development phases with evidence and remaining blockers. UI readiness remains false until local Qwen, live Blender MCP, expanded modeling operations, semantic retrieval quality, approved execution, and visual review are completed.
