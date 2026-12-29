# Blender 5.3 — glTF export, import and Collection semantics

Knowledge scope: Blender 5.3 Manual and Blender 5.3 Python API. Verify exact operator parameters against the indexed 5.3 API page before providing code.

## Import and export are different

- Export operator: bpy.ops.export_scene.gltf.
- Import operator: bpy.ops.import_scene.gltf.
- import_pack_images and merge_vertices are documented glTF import options; do not place them under bpy.ops.export_scene.gltf.
- If an answer includes a concrete operator call, cite the exact Blender 5.3 API page and verify every parameter. If the local Knowledge Brain has no exact matching page/signature, say it is not verified rather than guessing.

## Collection export behavior

The Blender 5.3 glTF Manual documents Full Collection Hierarchy export: collections become empty nodes to preserve hierarchy. If an object is in multiple collections, it is exported only once, in the first collection found by the exporter.

Collection is a source-organization and hierarchy concept. It is not itself runtime instancing, batching, LOD selection or a draw-call reduction.

## Instances

The Blender glTF manual documents GPU Instances through the EXT_mesh_gpu_instancing extension. Geometry Nodes Instances export is documented as experimental. These options are distinct from ordinary Collection membership.

An extension is useful only when the target runtime supports it and the tested importer preserves expected transforms and appearance. Do not assume Flutter Scene 0.25.1 supports a specific Blender GPU-instance export mode without a versioned importer test.

## Export review

Blender's glTF export controls cover scene graph, mesh attributes, materials, textures, animation, cameras and punctual lights. Export only the parts the game needs. Do not export authoring cameras or lights unless the runtime scene requires them.

## Sources

- Blender 5.3 glTF Manual: https://docs.blender.org/manual/en/5.3/addons/scene_gltf2.html
- Blender 5.3 Export Scene API: https://docs.blender.org/api/5.3/bpy.ops.export_scene.html
- Blender 5.3 Import Scene API: https://docs.blender.org/api/5.3/bpy.ops.import_scene.html
