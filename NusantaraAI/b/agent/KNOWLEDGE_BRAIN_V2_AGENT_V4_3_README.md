# Nusantara AI — Knowledge Brain v2 + Agent v4.3

## Why this patch is needed

The first local index completed, but its search results exposed three quality issues:

1. FTS5 used broad OR matching, so a large example page could outrank the canonical Blender RNA method page.
2. Multiple top results could come from adjacent chunks of the same HTML document.
3. The HTML parser discarded whitespace-only text nodes. Sphinx syntax-highlighted examples can therefore collapse `import bpy` into `importbpy`.

Knowledge Brain v2 fixes these and adds direct routing for frequently used exact API identifiers.

## Files to replace/add

Replace these existing files:

- `knowledge_brain.py`
- `knowledge_cli.py`
- `tests/test_knowledge_brain.py`

Add this new file:

- `nusantara_ai_main_v4_3.py`

Do not overwrite Agent v3, v4, v4.1, or v4.2. Keep them as fallbacks.

## What changed

- Preserves whitespace-only nodes in HTML `<pre>` blocks and inline syntax highlighting.
- Directly prioritizes official API reference pages for:
  - `bpy.data.meshes.new` -> `bpy.types.BlendDataMeshes`
  - `bpy.data.objects.new` -> `bpy.types.BlendDataObjects`
  - `collection.objects.link` -> `bpy.types.CollectionObjects`
  - `mesh.from_pydata` -> `bpy.types.Mesh`
- Natural-language mesh/object creation questions retrieve the relevant four API pages.
- Results are deduplicated by source page so one large HTML file cannot fill all top-k results.
- `knowledge_cli.py doctor` and `/knowledge doctor` report coverage of the four API pages.
- Agent v4.3 no longer publishes MCP documentation search tools to Qwen. It uses local KB references for docs to prevent tool loops. Scene inspection tools remain available.
- READ-ONLY remains enabled by default.

## Install

Copy to `D:\Webserver\AIProjects\NusantaraAI\agent`.

Replace:

```text
knowledge_brain.py
knowledge_cli.py
tests\test_knowledge_brain.py
```

Add:

```text
nusantara_ai_main_v4_3.py
```

## Backup the current local KB database before re-indexing

```powershell
Set-Location -LiteralPath 'D:\Webserver\AIProjects\NusantaraAI\agent'
Copy-Item .\runtime\blender_knowledge.sqlite3 .\runtime\blender_knowledge_before_v2.bak
```

## Test

```powershell
uv run python -m unittest discover -s tests -v
uv run python -m py_compile .\knowledge_brain.py .\knowledge_cli.py .\nusantara_ai_main_v4_3.py .\project_memory.py
```

Expected current offline test result: 24 tests, OK.

## Re-index documentation

Re-index the existing extracted Blender 5.3 API folder. The parser fix changes extracted HTML text, so this refreshes affected source checksums/chunks.

```powershell
uv run python .\knowledge_cli.py index --path .\knowledge_sources\blender_api_5_3 --version "Blender 5.3"
```

Then run:

```powershell
uv run python .\knowledge_cli.py stats
uv run python .\knowledge_cli.py doctor
uv run python .\knowledge_cli.py search "bpy.data.meshes.new"
uv run python .\knowledge_cli.py search "bpy.data.objects.new"
uv run python .\knowledge_cli.py search "collection.objects.link"
uv run python .\knowledge_cli.py search "Mesh.from_pydata"
uv run python .\knowledge_cli.py search "Jelaskan cara membuat object mesh baru menggunakan Blender Python API"
```

The first result for each explicit API symbol should be its official class page. `doctor` should report all four required pages as indexed. The natural-language query should return the four canonical API pages where the files are present in the documentation archive.

## Launch Agent v4.3

```powershell
uv run python .\nusantara_ai_main_v4_3.py
```

Inside the agent:

```text
/readonly on
/knowledge
/knowledge doctor
/knowledge search bpy.data.objects.new
```

Ask:

```text
Jelaskan cara membuat object mesh baru menggunakan Blender Python API.
Bedakan bpy.data.meshes.new, mesh.from_pydata, bpy.data.objects.new, dan collection.objects.link.
Sertakan ID KB dan path dokumentasi yang mendukung tiap fungsi. Jangan menjalankan script atau mengubah scene.
```

## Verified API workflow

The intended order for a new mesh object is:

```python
import bpy

# 1. Create an empty mesh datablock.
mesh_data = bpy.data.meshes.new("ExampleMesh")

# 2. Define geometry. All three arguments are required.
vertices = [(0, 0, 0), (2, 0, 0), (0, 2, 0)]
edges = []
faces = [(0, 1, 2)]
mesh_data.from_pydata(vertices, edges, faces)
mesh_data.update()

# 3. Create an object that references the mesh datablock.
mesh_obj = bpy.data.objects.new("ExampleObject", mesh_data)

# 4. Link the object into a collection so it appears in the scene.
target_collection = bpy.context.scene.collection
target_collection.objects.link(mesh_obj)
```

For projects that require a dedicated collection, create it using `bpy.data.collections.new(...)`, then link the collection to a parent collection with `parent_collection.children.link(new_collection)`, and link the object with `new_collection.objects.link(mesh_obj)`.

This code is documentation only; do not execute it during READ-ONLY testing.

## Notes

- A successful index count does not prove retrieval quality. Validate exact API queries and `doctor` before trusting RAG.
- A query match is evidence, not permission to execute code.
- Agent v4.3 keeps the default READ-ONLY mode. Do not switch it off during this knowledge-retrieval validation.
- Keep `runtime/`, `knowledge_sources/`, and `latest_scene_facts.json` out of Git.
