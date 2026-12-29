# Nusantara AI project target and version contract

Checked on 2026-12-29. These are the current known target versions for the LastLand / Nusantara asset workflow.

## Project configuration

- Blender workstation: Blender 5.3.1. Use Blender 5.3 Manual and Blender 5.3 Python API as the primary Blender reference.
- Flutter SDK: 3.47.6 stable.
- Dart SDK: 3.13.5.
- Runtime package: flutter_scene 0.25.1.
- Primary delivery targets: Android and Windows.
- Asset interchange: glTF 2.0 binary (.glb) as the authoring handoff; Flutter Scene can preprocess bundled source assets into its .fsceneb build representation.

The pub.dev changelog for flutter_scene 0.25.1 states that 0.25.1 runs on Flutter 3.47.6 and newer. Version 0.25.0 required Flutter 3.50, so do not casually upgrade the current 0.25.1 project to 0.25.0 or a later version without reviewing the changelog and SDK requirement.

## Evidence policy

Separate three categories in every answer:
1. Verified software facts, tied to a versioned manual/API or the installed package version.
2. Project decisions explicitly stored by the user.
3. Recommendations or assumptions that still need approval/testing.

Do not claim a runtime API, export operator option, physics feature or import extension is supported merely because a similar feature exists in another package or engine.

## Safety and preservation

- READ-ONLY remains the default agent mode.
- Historical scene snapshots are not live Blender state.
- The stored task "Tambahkan jalur akses" is PLANNED and lacks technical specifications; do not execute it before a new reviewed plan.
- No numeric modular grid, universal wall dimension, cultural region or architectural period has been approved in this knowledge pack. Ask or state unknown rather than inventing values.

## Sources

- flutter_scene package: https://pub.dev/packages/flutter_scene
- flutter_scene changelog: https://pub.dev/packages/flutter_scene/changelog
- Blender 5.3 Manual: https://docs.blender.org/manual/en/5.3/
