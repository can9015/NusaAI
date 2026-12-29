# Nusantara AI — Local Blender Engine v1.0

Nusantara AI is a local-first Blender assistant. The Python engine connects Qwen through Ollama to Blender through the Blender Lab MCP server. Project Memory and Knowledge are stored locally in SQLite. Flutter Windows is a thin desktop client over a loopback-only local API.

## Architecture

1. **Reasoning Brain** — local Qwen model through Ollama.
2. **Knowledge Brain** — official Blender documentation synchronizer, local SQLite FTS5, exact API Symbol Registry, and optional Ollama embeddings.
3. **Memory Brain** — existing `project_memory.py` SQLite database plus additive tables for task dependencies, plans, checkpoints and execution audit.
4. **Planner Engine** — Ollama JSON-schema planner. It emits a validated create-only action plan; it does not execute Python.
5. **Evidence Validator** — rejects known-invalid Blender API patterns and unsafe Python constructs in displayed examples. This is a static check, not a security sandbox.
6. **Execution Engine** — uses fixed Python templates for a deliberately small initial operation set. It never executes raw Qwen-generated Python.
7. **Verification Engine** — checks that requested objects appear, old object details remain unchanged, and dimensions/topology evidence are available.
8. **Flutter Windows Desktop** — UI only; all modeling logic remains in Python.

## Current supported execution scope

The first controlled execution release supports only:

- `create_box`: create a closed box/blockout mesh.
- `create_road_strip`: create a simple thick road/path strip from a centerline.

It does **not** yet execute detailed houses, trees/vegetation, terrain systems, materials/shaders, UV workflows, rigging, animation, or Geometry Nodes. Those capabilities need their own API references, action templates, and verification rules before being added to the allow-list. Requests outside the supported set are not converted into fake box/road results.

## Requirements

- Windows 10/11.
- Python 3.10 or newer (the known workstation has Python 3.10.9).
- `uv` installed and available in a new PowerShell session.
- Ollama local service running at `http://127.0.0.1:11434`.
- Model installed: `qwen3.5:4b-q4_K_M`.
- Blender 5.3.1 with Blender Lab MCP Add-on installed and active.
- External MCP source folder at `NusantaraAI\blender_mcp\mcp` (it is not vendored into this repository).
- SQLite build with FTS5 enabled.

## Important preservation rule

The defaults intentionally reuse these existing local data files:

- `runtime/nusantara_memory.sqlite3`
- `runtime/blender_knowledge.sqlite3`
- `knowledge_sources/`
- `latest_scene_facts.json`

Do not delete these during the upgrade. Schema changes are additive. The `nusantara-test` project ID remains the default to preserve the identity of the prior project. The currently audited SQLite file is valid but contains no saved snapshots, decisions, or tasks; restore available history through the explicit recovery workflow below. Change the project ID only when starting a genuinely separate Blender project.

Memory startup now performs a read-only integrity/schema/project check before opening SQLite. If the configured database is missing or points to a different project, the Agent stops instead of silently creating an empty database. Creating a genuinely new database requires the explicit `memory-init --confirm-new` command, and it refuses to overwrite an existing file.

## Memory audit and recovery

Run a read-only audit first:

```powershell
uv run nusantara-ai memory-audit
```

The historic snapshot from the previous Git foundation can be extracted without changing its original bytes. Run this from the Agent folder:

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects\NusantaraAI\agent'

@'
import subprocess
from pathlib import Path

repo = Path(r"D:\Webserver\AIProjects")
commit = "f47e7386bb1da14588bcc27d63751b83dc2590bf"
git_path = "NusantaraAI/agent/latest_scene_facts.json"
result = subprocess.run(
    ["git", "show", f"{commit}:{git_path}"],
    cwd=repo,
    capture_output=True,
    check=True,
)
destination = Path("recovery") / "latest_scene_facts.json"
destination.parent.mkdir(parents=True, exist_ok=True)
destination.write_bytes(result.stdout)
print(f"Recovered {len(result.stdout):,} bytes to {destination.resolve()}")
'@ | uv run python -
```

Both recovery commands are dry-run by default. Inspect the project ID, source ref, hash, timestamps, decision status and task descriptions before committing an import:

```powershell
uv run nusantara-ai memory-import-snapshot --path .\recovery\latest_scene_facts.json --source-ref "git:can9015/NusaAI@f47e7386bb1da14588bcc27d63751b83dc2590bf:NusantaraAI/agent/latest_scene_facts.json"
uv run nusantara-ai memory-import-manifest --path .\recovery\legacy_memory_manifest.json
```

After reviewing the dry-run output, add `--confirm` to each command to perform the import. Each confirmed import first creates a consistent SQLite backup under `runtime\backups\`. Imports are idempotent for the same source reference and file hash. A recovered snapshot retains its original capture timestamp and is explicitly labeled historical; it never overrides current Blender MCP live facts. Recovered decisions/tasks retain import provenance. The access-route task is restored with its known title only; its missing technical details must be planned again before execution.

Only use `memory-init --confirm-new` when intentionally starting a genuinely new project and the configured database file does not exist. Never use it to repair, replace, or bypass an existing memory database.

## Install / update

Open a PowerShell terminal in this folder (`NusantaraAI\agent`):

```powershell
uv sync
```

Create a local environment file by copying `.env.example` to `.env` if you need custom settings. The defaults work with the described workstation paths; `NUSA_MCP_DIRECTORY` can override the path if the external MCP folder is elsewhere.

Check local SQLite support and unit tests:

```powershell
uv run python -c "import sqlite3; c=sqlite3.connect(':memory:'); c.execute('CREATE VIRTUAL TABLE x USING fts5(v)'); print('FTS5 OK')"
uv run python -m unittest discover -s tests -v
uv run python -m compileall -q .
```

## Synchronize official Blender docs

The documentation version is explicit. For the current Blender 5.3.1 workstation, keep `--version 5.3`; do not silently substitute a later version.

```powershell
uv run nusantara-ai sync-docs --version 5.3 --kind both
uv run nusantara-ai doctor
```

The synchronizer discovers the downloadable ZIP from the official versioned docs page instead of guessing an archive URL. It permits HTTPS links only from `docs.blender.org`, enforces download/archive limits, extracts to a staging folder, checks ZIP traversal/symlink paths, and retains the previous extracted documentation folder as a backup if a new sync succeeds. It records source URL, archive URL, SHA-256, license note and attribution in `_nusaai_sync_manifest.json` and the local knowledge database. The archive and extracted docs are ignored by Git.

License metadata is source-specific. The Blender Manual and Developer Documentation state CC BY-SA 4.0 with explicit exceptions and attribution requirements. The Blender executable being GPL does not mean every web page or code sample inherits GPL. Preserve the upstream notices and review code samples separately before redistribution.

## Knowledge commands

    uv run nusantara-ai sync-docs --version 5.3 --kind both
    uv run nusantara-ai index --path .\knowledge_sources\nusaai_project --version "Blender 5.3 + Flutter Scene 0.25.1"
    uv run nusantara-ai search "bpy.data.objects.new"
    uv run nusantara-ai search "Flutter Scene GLB fsceneb buildScenes"
    uv run nusantara-ai doctor

The repository includes a reviewed project knowledge pack under knowledge_sources\nusaai_project. These curated Markdown notes are tracked by Git; downloaded official Blender documentation and the local database remain ignored local data. The combined source version begins with Blender 5.3 so the existing retriever keeps the Blender API version gate while also including the matching Flutter Scene 0.25.1 project references. Do not index the entire mixed-version knowledge_sources root under one version label.

Semantic embeddings are optional and off by default. Only after selecting and pulling an embedding model in Ollama should you set NUSA_EMBED_MODEL, then run:

    uv run nusantara-ai embeddings --limit 2000 --batch-size 24

Start with a limited sample. A full embedding index over 143k+ documentation chunks can consume substantial disk, RAM and time; do not enable it just because the feature exists.

## Intent routing and terminal input

The terminal Agent routes prompts into five conservative modes:

- `discussion`: conceptual questions and ordinary dialogue. Ambiguous prompts default here.
- `research`: uses matching local Knowledge Brain references. Direct web search is not connected yet; the Agent must not claim it browsed the internet.
- `analysis`: findings, evidence, assumptions, alternatives and risks; no scene mutation.
- `planning`: conceptual plans or a reviewable structured plan for an explicitly requested supported modeling operation.
- `execution`: never starts from ordinary chat. Use the explicit `/execute PLAN_ID` control after inspecting the stored plan.

Word matching uses complete tokens/phrases instead of arbitrary substrings. For example, `pembangunan` and `membangun` are not treated as the imperative token `bangun`. Explanatory wording such as `jelaskan cara membuat jalan` stays in discussion mode. The router is a deterministic safety boundary, not a semantic replacement for Qwen reasoning; ambiguous requests are not promoted to scene operations.

## Start terminal agent

Make sure Blender is open, the Blender Lab MCP add-on is active, and its TCP service is reachable. Then:

```powershell
uv run nusantara-ai run
```

READ-ONLY is ON by default. `/readonly off` only unlocks the controlled plan execution route; each plan still requires `/execute PLAN_ID` and typing `YA` after reviewing the full plan. `/readonly on` locks it again.

Single-line input works as before. For a multiline prompt, enter three double quotes on their own line, write the whole prompt, then enter three double quotes again:

```text
Kamu> """
Saya ingin merancang lingkungan desa 3D.
Jelaskan pembagian collection, modular assets, dan urutan modeling.
"""
```

A trailing backslash can also continue a line. Slash commands such as `/status` and `/execute PLAN_ID` remain single-line controls.

## Start the Flutter local API

```powershell
uv run nusantara-ai serve
```

The server binds to `127.0.0.1:8765` only. The terminal prints a bearer token; enter the URL and token in the Flutter desktop app settings. Do not expose this API to a LAN or public network.

## Flutter Windows desktop

From `NusantaraAI\desktop_app` (generate the Windows runner once because it is not shipped in this source package):

```powershell
flutter config --enable-windows-desktop
flutter create --platforms=windows .
flutter pub get
flutter run -d windows
```

If `windows\` already exists and is configured, do not regenerate it.

Release build:

```powershell
flutter build windows --release
```

## Safety model

- The planner outputs JSON only; it cannot submit arbitrary code.
- The executor maps the allow-listed operations to fixed Blender Python templates.
- Existing object names and live detail baselines (transform, dimensions, data name, material slots and collection links) are checked before plan creation and again immediately before execution. A stale/incomplete baseline locks the plan and requires a fresh plan.
- Persisted plan JSON is revalidated against the current operation whitelist immediately before execution.
- Execution does not delete, move, or intentionally modify existing objects or collections. An existing generated collection is only reused if already linked under the active scene; otherwise the action is rejected instead of relinking it.
- Existing object transforms, dimensions, materials, collection links and data names are compared before/after.
- Partial failure is recorded as `needs_review`, checkpoints are stored, and the plan is locked as failed to prevent blind replay.
- Static AST validation is not a sandbox. The safer boundary is that only fixed templates are executable; raw Qwen code is never passed to Blender.

## Known limitations — do not treat as complete production modeling yet

- Planner operations currently cover box/blockout and simple road strips only. Mixed requests that also ask for unsupported assets (e.g. houses, trees, terrain, materials) are refused as a whole rather than silently downgraded to boxes/roads.
- Verification is limited by the fields exposed by the installed Blender MCP add-on; unsupported topology/material details are reported as not available, not guessed.
- No automatic rollback is attempted after partial Blender execution because deleting objects is intentionally disallowed. Partial runs require manual inspection.
- Knowledge API Symbol Registry initially curates the core mesh/object creation API. Other APIs should be added with versioned source evidence and tests.
- Semantic search is optional and uses a bounded scan. FTS5/exact API lookup works without a second model.
- Blender/Blender MCP and Flutter Windows must be smoke-tested on the workstation; automated tests do not claim a live Blender execution occurred.

## Entry points

- `uv run nusantara-ai --help`
- `uv run python -m nusantara_ai --help`
- Compatibility shim: `uv run python .\nusantara_ai_main_v5.py`

The old Agent v3/v4 files remain in the repository temporarily as fallback until the v1 engine is accepted on the workstation.
