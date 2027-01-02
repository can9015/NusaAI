# Nusantara AI Desktop UI

This desktop shell uses pywebview. The backend remains a separate local
Python service; opening `app_ui.py` does not start or replace that service.

## Backend

From `NusantaraAI/agent`, start the local API:

```powershell
uv sync
uv run nusantara-ai serve
```

The backend binds to loopback and prints its access token. Keep the token
private.

## Desktop window

Install the desktop UI dependency into the Python environment used to launch
the UI:

```powershell
python -m pip install -r requirements.txt
```

In a second PowerShell session, configure the same URL and token used by the
backend, then launch the UI:

```powershell
$env:NUSA_URL = 'http://127.0.0.1:8765'
$env:NUSA_TOKEN = 'PASTE_THE_LOCAL_BACKEND_TOKEN_HERE'
python .\app_ui.py
```

The UI adapter reads `NUSA_URL` and `NUSA_TOKEN` when `bridge.py` is
imported. Changing either value requires restarting the desktop process.
Never commit the real token or put it in `index.html`.

## Current integration boundary

- Chat requests use the authenticated `POST /api/chat` endpoint.
- The current adapter accepts text attachments with its explicit extension
  allow-list and adds their decoded contents to the user message.
- Image attachment processing, document extraction, actual token streaming,
  model selection, reasoning-level selection, and separate Code-skill routing
  are not backend capabilities yet.
- The Plugins panel reads the registered skill metadata from `GET /api/status`
  once the universal skill registry is available.
- Chat history is stored locally by the desktop shell under the current
  Windows user's application data directory.

The UI is a client, not a source of execution permissions. All tool access,
safety checks, and state-changing operations remain in the backend.

## Pengetahuan (dokumen sendiri)

Settings > Pengetahuan > Pilih folder. OnoAI menjawab dari PDF, Word, Excel, PowerPoint, teks, dan kode di folder itu dan menyebut nama berkasnya. Perlu model `bge-m3` (`ollama pull bge-m3`).

## Audit kode

Settings > Plugins: hubungkan GitHub (token, izin Contents: Read-only) atau tambahkan folder PC. Lalu ketik di chat, misalnya `audit https://github.com/pemilik/repo`. Sumber tidak diubah; perbaikan hanya usulan.

## Pilih model

Tombol di sebelah nomor versi menampilkan semua model Ollama yang terpasang. "Otomatis" memakai model bawaan.
