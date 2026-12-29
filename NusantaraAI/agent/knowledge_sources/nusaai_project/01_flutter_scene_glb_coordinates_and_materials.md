# Flutter Scene 0.25.1 — GLB loading, coordinates and materials

Knowledge scope: Flutter Scene 0.25.1 and its published documentation, checked 2026-12-29.

## GLB loading

Two paths are documented:
- Node.fromGlbAsset loads a GLB from the Flutter asset bundle at runtime.
- Node.fromGlbBytes loads GLB bytes already held by the application.
- For assets shipped with the application, the recommended asset pipeline preprocesses source GLB files at build time using buildScenes. The output is .fsceneb and loadScene resolves it using the original source path.
- The imported model tree retains node hierarchy, meshes and materials. glTF-referenced textures are imported with the model.

Runtime parsing of GLB costs time on first load. A bundled static environment or character should be tested through the build-time pipeline; direct runtime loading is useful for downloaded or user-supplied models.

ResourceGroup and SceneView loadingBuilder support coordinated loading presentation. SceneView warmUp can compile pipelines before the scene is first revealed; populate the scene before warming it up.

## Coordinate system

The flutter_scene 0.25.0 changelog records a breaking change to a right-handed world:
- +X is right.
- +Y is up.
- +Z points toward the viewer.
- Cameras and Node.forward/lookAt aim along local -Z.
- Imported glTF models face +Z and retain authored transforms without an added coordinate conversion or mirrored root.

The model-facing +Z side and camera-forward -Z direction are not interchangeable. Blender authoring commonly uses Z-up, while glTF export has a Y-Up convention. Do not add manual axis flips or rotations without a labelled axis test in Flutter Scene 0.25.1. Record the export preset after the test.

## Materials

The Flutter Scene materials guide documents PhysicallyBasedMaterial, UnlitMaterial and custom .fmat materials. The standard PBR route exposes base color, metallic and roughness, with texture inputs for base color, metallic-roughness, normal, occlusion and emissive data. The metallic-roughness texture uses blue for metallic and green for roughness; normal data is tangent-space.

Do not imply every Blender shader node is exported to glTF. Confirm the exporter mapping and inspect the imported material under runtime lighting.

## Loading and performance

Use a repeatable test scene to record first-load time, preprocessed load time, texture upload, first-frame shader compilation, hierarchy, bounds and material appearance. Do not treat a successful GLB export as proof that runtime import is correct.

## Sources

- Assets and loading: https://fscene.dev/guides/assets-and-loading/
- Materials: https://fscene.dev/guides/materials/
- Package version: https://pub.dev/packages/flutter_scene
- Changelog: https://pub.dev/packages/flutter_scene/changelog
