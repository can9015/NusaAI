# Nusantara AI Agent v4.1 — deterministic fact router

Agent v4.1 is a separate entrypoint. It does not overwrite v3 or v4.

## New files

- `nusantara_ai_main_v4_1.py`: Agent entrypoint.
- `live_facts.py`: parses the MCP preflight and extracts factual fields.
- `tests/test_live_facts.py`: tests the parser, object list, datablock counts,
  file status, selection handling, memory routing, and fallback to Qwen.

## Install

Copy `nusantara_ai_main_v4_1.py` and `live_facts.py` to:

`D:\Webserver\AIProjects\NusantaraAI\agent\`

Copy `test_live_facts.py` to:

`D:\Webserver\AIProjects\NusantaraAI\agent\tests\`

Keep the existing `scene_facts.py`, `project_memory.py`, `memory_cli.py`,
`latest_scene_facts.json`, and runtime database.

## Test

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects\NusantaraAI\agent'
uv run python -m unittest discover -s tests -v
uv run python -m py_compile .\live_facts.py .\nusantara_ai_main_v4_1.py
```

Expected unit test result: 12 tests, all `OK`.

## Run

Make sure Blender is open and the Blender MCP add-on is active.

```powershell
uv run python .\nusantara_ai_main_v4_1.py
```

## Read-only safety mode

Agent starts in READ-ONLY mode. It can inspect the scene and answer factual
questions, but blocks `execute_blender_code` and other non-read-only MCP calls.

Commands:

- `/readonly` — show current mode.
- `/readonly on` — lock scene mutation.
- `/readonly off` — allow mutation tools to be requested; every Blender code
  execution still requires explicit `YA` approval and the initial AST check.

Do not turn READ-ONLY off during validation tests.

## Deterministic answer router

These factual questions are answered from structured results without asking
Qwen to calculate or reconstruct data:

- object names and types;
- datablock counts;
- Blender file path/save/dirty status;
- approved design decisions;
- active project tasks;
- distinction between live MCP facts, historical snapshots, and project memory;
- concise full-scene audit.

For other creative or technical questions, the request continues to Qwen with
live context, historical snapshot context, and project memory. Qwen must still
use suitable MCP read tools for details not present in the preflight payload.

## Important distinction

- `objects` is the number of object entries in the live scene summary.
- `meshes` is a mesh datablock count. It is not the number of objects of type
  `MESH`.
- `collections` is the datablock count from the Blender MCP summary. A root
  `Scene Collection` node in the hierarchy is not automatically an additional
  collection datablock.
- Selection count is reported only when a boolean `selected` field is present
  for every object. Otherwise the answer says it is not verifiable.
- Material/datablock names are never inferred from counts.

The unit tests use fixtures. They do not replace the live Windows + Blender MCP
integration test.
