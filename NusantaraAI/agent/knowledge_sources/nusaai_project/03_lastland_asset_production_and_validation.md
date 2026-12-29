# LastLand — asset production workflow for Blender 5.3 and Flutter Scene 0.25.1

This document is a project-level workflow recommendation. It does not mean Blender or Flutter Scene automatically implements each step. Do not assign a specific regional or historical cultural identity until the user supplies the brief.

## 1. Functional zoning and technical zoning

Functional zoning describes gameplay and world design: housing, public spaces, roads, agriculture, water, vegetation and landmarks.

Technical zoning describes runtime management: camera distance, visibility/occlusion, streaming cells, asset groups, LOD tiers and loading boundaries. Near/far are technical classifications, not functional village zones.

## 2. Modular asset contract

No numeric grid size or universal module dimension has been approved. Do not invent one. Define and record:
- Blender unit scale and grid increment;
- wall, floor, roof and opening dimensions;
- origin and pivot policy per asset type;
- local front/up axes and snap points;
- object naming and version policy;
- UV density and texture budget;
- material naming and collision representation.

A wall module may use a corner or end pivot; a centered prop may use its base center. Select pivot behavior based on placement and animation needs rather than forcing every asset to share one pivot.

Keep editable source modules separate from assembled house variants and final scene placement.

## 3. Collections and scene assembly

A maintainable Blender organization may separate source modules, reusable finished assets, scene assembly and authoring-only cameras/lights. Collection organizes hierarchy and visibility; it does not itself combine meshes, create GPU instances, batch draws, generate colliders or switch LOD.

When Full Collection Hierarchy is used during glTF export, collection nodes preserve hierarchy. Objects present in multiple collections are exported once in the first collection the exporter finds. Verify the imported node tree.

## 4. Geometry, UV, materials and collision

Keep an editable source mesh. Check manifold geometry only when the intended asset requires a closed volume; thin planes and foliage cards are not inherently invalid.

UV validation includes coverage, orientation, texel density, tangent-space normal map alignment and export tangents. Test PBR base color, metallic-roughness, normal, occlusion, emissive and alpha materials in Flutter Scene. Not every Blender shader node is a glTF material.

Keep visual geometry and collision representation separate. A mesh in a GLB is not proof that a runtime collider or physics body exists; validate against the selected Flutter Scene physics API.

## 5. High-poly, low-poly, retopology and baking

Sculpting can change geometry or topology depending on tools and modes. Preserve the source mesh before sculpting or remeshing. When detail justifies it, create a separate high-poly version, retopologize a low-poly game mesh if needed, UV unwrap it, bake supported details (such as normal/AO maps) and inspect seams, skew and cage/ray distance in the runtime. Not every asset needs high-poly sculpting.

## 6. Polygon count versus draw calls

Vertices and triangles describe geometry. Mesh primitives/submeshes and material assignment can affect render submission boundaries. Draw calls are actual runtime renderer submissions and depend on batching, instancing, passes, material variants and visibility.

A low triangle count does not guarantee fewer draw calls. One Collection does not guarantee one draw call. Measure CPU/GPU frame time, render submissions and memory on a representative Android device and Windows build.

## 7. LOD and instancing

Prepare simplified mesh variants in Blender where useful. Do not assume that Collections named LOD0/LOD1 or a set of exported variants automatically activates runtime LOD selection. The package overview advertises instancing and LOD capabilities, but the precise 0.25.1 API and GLB import mapping must be checked in the installed API reference and a runnable test.

## 8. GLB acceptance checklist

A GLB is ready only after it passes a target-runtime import test. Record:
- file size and load path (direct GLB or preprocessed .fsceneb);
- node hierarchy, transforms, bounds, up/front axis and scale;
- missing meshes and material/texture appearance;
- transparency, normal maps and PBR response;
- animation clips, skeleton and playback, if relevant;
- collider/raycast tests using the selected physics API;
- first-load time, warm-up, frame time, render stats and memory on Android and Windows;
- exact Blender export preset and Flutter Scene package version.

## Sources

- Flutter Scene asset loading: https://fscene.dev/guides/assets-and-loading/
- Flutter Scene materials: https://fscene.dev/guides/materials/
- flutter_scene changelog: https://pub.dev/packages/flutter_scene/changelog
- Blender 5.3 glTF Manual: https://docs.blender.org/manual/en/5.3/addons/scene_gltf2.html
