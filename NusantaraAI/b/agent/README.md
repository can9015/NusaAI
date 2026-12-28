# Nusantara AI — Foundation v1 (Scene Facts + Project Memory)

This package adds two independent, testable layers without replacing the current Agent v3:

1. `scene_facts.py`: validates and formats `latest_scene_facts.json` produced by the deterministic Blender MCP reader.
2. `project_memory.py`: stores scene snapshots, approved design decisions, tasks, and project events in SQLite.
3. `memory_cli.py`: initializes projects, imports snapshots, stores decisions/tasks, and prints the context packet intended for Qwen.
4. `tests/test_foundation.py`: offline unit tests using a small fixture. The tests do not need Blender or Ollama.

## Install location

Copy these files into:

`D:\Webserver\AIProjects\NusantaraAI\agent\`

Copy `tests\test_foundation.py` into the existing/new `tests` subfolder.

## First run

From PowerShell in the agent folder:

```powershell
uv run python -m unittest discover -s tests -v
uv run python .\memory_cli.py --project-id nusantara-test --project-name "Nusantara Test Scene" init
uv run python .\memory_cli.py --project-id nusantara-test snapshot --file .\latest_scene_facts.json
uv run python .\memory_cli.py --project-id nusantara-test status
uv run python .\memory_cli.py --project-id nusantara-test context
```

## Add an approved design rule

```powershell
uv run python .\memory_cli.py --project-id nusantara-test decision --category preservation --title "Pertahankan fondasi" --content "Jangan menghapus, memindahkan, atau mengubah AI_Test_Foundation kecuali diminta secara eksplisit." --status approved
```

## Add a project task

```powershell
uv run python .\memory_cli.py --project-id nusantara-test task --title "Tambahkan jalur akses" --description "Buat jalur baru tanpa menimpa fondasi yang sudah ada."
```

Run `context` again to see the memory packet.

## Important rules

- `scene_facts.py` facts are captured state, not design intent.
- Only `approved` decisions enter the default model context. Proposed decisions stay out unless explicitly requested.
- Active tasks are not proof that Blender objects already exist.
- Repeated identical scene snapshots are deduplicated by content fingerprint.
- Conversation transcripts are deliberately not stored as project memory.
- SQLite data is local runtime data and must not be committed to Git.
- This is not yet connected to Qwen; that is the next integration step after this layer passes local tests.
