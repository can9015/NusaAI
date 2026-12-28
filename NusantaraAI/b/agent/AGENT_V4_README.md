# Nusantara AI Agent v4 — Live Context + Project Memory

This is a separate candidate entrypoint. It does not replace `nusantara_ai_main.py` (Agent v3).

## What changes in v4

- Uses a repository-relative Blender MCP path: `../blender_mcp/mcp`.
- Reads `get_objects_summary`, `get_blendfile_summary_datablocks`, and `get_blendfile_summary_path_info` before each user request.
- Adds the validated, timestamped `latest_scene_facts.json` as a clearly marked historical snapshot, never as guaranteed live state.
- Injects the SQLite project-memory packet into each Qwen request.
- Keeps approved design decisions separate from current Blender facts and active tasks.
- Preserves explicit approval for `execute_blender_code` and other non-read-only tools.
- Adds `/status` and `/memory`; `/reset` clears only chat history, not persistent project memory.

## Install

Copy `nusantara_ai_main_v4.py` beside `nusantara_ai_main.py`, `scene_facts.py`, and `project_memory.py` in:

`D:\Webserver\AIProjects\NusantaraAI\agent\`

Do not overwrite the Agent v3 file.

## Start

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects\NusantaraAI\agent'
uv run python .\nusantara_ai_main_v4.py
```

Defaults are `NUSA_AI_PROJECT_ID=nusantara-test`, `NUSA_AI_PROJECT_NAME=Nusantara Test Scene`, model `qwen3.5:4b-q4_K_M`. This intentionally matches the test project whose memory was initialized in the prior step. Change these environment variables for a different Blender project; never reuse the same project ID for unrelated projects.

## First validation prompt

Ask: `Audit scene Blender yang aktif. Sebutkan nama object, jenis, jumlah datablock, dan file yang sedang aktif. Bedakan fakta live dari snapshot lama. Jangan mengubah apa pun.`

Expected behavior: live preflight results first; detail not present in those tool results must be marked unverified or retrieved with an approved read-only inspection tool. No Blender code should execute for this read-only audit.

## Notes

- Preflight tools are read-only MCP calls and run automatically at each user turn.
- The JSON snapshot can be old. The agent prints its capture age and explicitly labels it non-live.
- The Agent is not a security sandbox. Human approval remains required for Blender code execution.
