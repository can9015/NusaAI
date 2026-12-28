# Nusantara AI Desktop (Flutter Windows)

The Flutter client connects only to the Python local API at `http://127.0.0.1:8765` by default.

## Requirements

- Flutter with Windows desktop enabled.
- Python agent engine installed in `NusantaraAI/agent`.
- Ollama and the configured Qwen model available locally.
- Blender open with Blender Lab MCP add-on active; the add-on's TCP service must be reachable by the external Blender MCP server.

## Run backend first

From `NusantaraAI/agent`:

```powershell
uv sync
uv run nusantara-ai serve
```

The terminal prints a local access token. Keep it private. In the Flutter app, open Settings and enter the local URL and token.

## Run Flutter desktop

From `NusantaraAI/desktop_app` (the generated Windows runner is intentionally not bundled):

```powershell
flutter config --enable-windows-desktop
flutter create --platforms=windows .
flutter pub get
flutter run -d windows
```

If Flutter says the Windows platform already exists, do not regenerate it; proceed with `flutter pub get`.

Build:

```powershell
flutter build windows --release
```

The UI is a thin client; agent logic, memory, retrieval, planning and Blender control remain in Python. The UI intentionally does not contain Blender credentials or execute Blender code itself.
