"""Adapter ke nusantara_ai/desktop_server.py. NUSA_MOCK=1 = simulasi."""
import base64
import json
import os
import urllib.error
import urllib.request

URL = os.getenv("NUSA_URL", "http://127.0.0.1:8765").rstrip("/")
TOKEN = os.getenv("NUSA_TOKEN", "").strip()
MOCK = os.getenv("NUSA_MOCK") == "1"
LIMIT = 8000  # batas ChatRequest.message
TEXT_EXT = (".txt", ".md", ".py", ".js", ".json", ".csv", ".html", ".css", ".toml", ".log")
# request lokal tidak boleh lewat proxy sistem
HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _call(path, body=None):
    req = urllib.request.Request(
        URL + path,
        None if body is None else json.dumps(body).encode(),
        {"Content-Type": "application/json", "Authorization": "Bearer " + TOKEN},
    )
    try:
        with HTTP.open(req, timeout=900) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Server tidak terjangkau di {URL}: {e.reason}") from e


def _message(payload):
    text = payload["message"]
    for f in payload.get("files") or []:
        if f.get("type", "").startswith("image/"):
            continue
        if not f["name"].lower().endswith(TEXT_EXT):
            raise ValueError(f"{f['name']}: backend belum menerima jenis file ini. Pesan tidak dikirim.")
        content = base64.b64decode(f["data"].split(",", 1)[1]).decode("utf-8-sig", "replace")
        text += f"\n\n--- File: {f['name']} ---\n{content}"
    text = text.strip()
    if len(text) > LIMIT:
        raise ValueError(f"Pesan beserta file {len(text)} karakter; batas backend {LIMIT}.")
    return text


def stream(payload):
    if MOCK:
        yield {"type": "token", "text": "**Mode simulasi.** Backend tidak dipanggil."}
        yield {"type": "done"}
        return
    selected_skill = str(payload.get("kind") or "chat").strip().casefold()
    if selected_skill == "chat":
        selected_skill = "auto"  # backend memilih chat, code, atau blender
    if selected_skill not in {"chat", "code", "auto", "blender"}:
        selected_skill = "chat"
    result = _call(
        "/api/chat",
        {"message": _message(payload), "skill": selected_skill, "history": payload.get("history", [])[-6:],
         "images": [{"name": f["name"], "data": f["data"]} for f in payload.get("files") or []
                    if f.get("type", "").startswith("image/")]},
    )
    answer = next(
        (result[k] for k in ("answer", "response", "content", "text", "message")
         if isinstance(result.get(k), str)),
        None,
    )
    if answer is None:
        answer = "```json\n" + json.dumps(result, indent=2, ensure_ascii=False) + "\n```"
    if result.get("skill"):
        yield {"type": "tool_end", "id": "skill", "name": "skill " + str(result["skill"])}
    yield {"type": "token", "text": answer}
    for artifact in result.get("artifacts", []):
        yield {"type": "artifact", **artifact}
    yield {"type": "done"}


def plugins():
    if MOCK:
        return [{"name": "Simulasi", "enabled": True}]
    status = _call("/api/status")  # memvalidasi server, token, dan daftar skill
    skills = status.get("skills")
    if not isinstance(skills, list):
        raise RuntimeError("Backend belum menyediakan daftar skill yang tervalidasi.")
    return [
        {
            "name": item.get("name") or item.get("id") or "Skill tanpa nama",
            "enabled": item.get("enabled") is True,
        }
        for item in skills
        if isinstance(item, dict)
    ]
