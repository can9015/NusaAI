"""Adapter ke nusantara_ai/desktop_server.py. NUSA_MOCK=1 = simulasi."""
import base64
import json
import os
import re
import urllib.error
import urllib.request

from core import store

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


# file kode tetap ditempel ke pesan (dikerjakan skill Code/Chat); lainnya dibaca skill `file`
CODE_EXT = (".py", ".js", ".json", ".html", ".css", ".toml")
DOC_REQUEST = re.compile(r"\b(word|docx|pdf|excel|exel|xlsx|dokumen|documen)\b", re.IGNORECASE)


def _is_image(f):
    return f.get("type", "").startswith("image/") and not f["name"].lower().endswith(".svg")


def _attachments(payload):
    """(pesan, images, files) untuk /api/chat."""
    attached = payload.get("files") or []
    images = [{"name": f["name"], "data": f["data"]} for f in attached if _is_image(f)]
    others = [f for f in attached if not _is_image(f)]
    text = str(payload.get("message", "")).strip()
    needs_skill = bool(images and others) or any(
        f.get("doc") or not f["name"].lower().endswith(CODE_EXT) for f in others
    ) or bool(others and DOC_REQUEST.search(text))
    if not needs_skill and not (images and not text):
        return _message(payload), images, []
    if len(text) > LIMIT:
        raise ValueError(f"Pesan {len(text)} karakter; batas backend {LIMIT}.")
    return (text or "Baca lampiran ini dan jelaskan isinya.",
            images, [{"name": f["name"], "data": f["data"], **({"doc": "1"} if f.get("doc") else {})}
                     for f in others])


def _message(payload):
    text = payload["message"]
    for f in payload.get("files") or []:
        if _is_image(f):
            continue
        content = base64.b64decode(f["data"].split(",", 1)[1]).decode("utf-8-sig", "replace")
        text += f"\n\n--- File: {f['name']} ---\n{content}"
    text = text.strip()
    if len(text) > LIMIT:
        raise ValueError(f"Pesan beserta file {len(text)} karakter; batas backend {LIMIT}.")
    return text


def _history(payload):
    """Riwayat terakhir, didahului instruksi tetap dari Settings > Your OnoAI."""
    history = payload.get("history", [])
    saved = store.load()
    notes = "\n".join(str(saved.get(k) or "").strip()[:1500] for k in ("instructions", "about")).strip()
    # agent hanya mengambil 6 pesan terakhir, jadi sisakan satu tempat untuk instruksi
    history = history[-5:] if notes else history[-6:]
    if notes:
        history = [{"role": "user", "content": "Instruksi tetap dan info tentang saya:\n" + notes[:2000]}, *history]
    return history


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
    message, images, files = _attachments(payload)
    sources, searched = [], False
    if payload.get("web") and not images and not files:
        sources, searched = yield from _research(_topic(message, payload.get("history", [])), selected_skill)
    yield {"type": "composing"}
    result = _call(
        "/api/chat",
        {"message": message, "skill": selected_skill, "history": _history(payload),
         "images": images, "files": files, "memory": payload.get("memory") or [],
         "sources": [s for s in sources if not s.get("thumb")],  # gambar hanya untuk ditampilkan
         "knowledge": store.load().get("knowledge_dir") or "", "model": str(payload.get("model") or "")},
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
    if searched:
        yield {"type": "sources", "items": sources}
    if result.get("memory_used"):
        yield {"type": "memory", "titles": result["memory_used"]}
    if result.get("knowledge"):
        yield {"type": "knowledge", **result["knowledge"]}
    for artifact in result.get("artifacts", []):
        yield {"type": "artifact", **artifact}
    yield {"type": "done"}


def _topic(message, history):
    """Pertanyaan lanjutan ("berapa harganya?") digabung dengan pertanyaan sebelumnya."""
    refer = r"\b(dia|itu|ini|tersebut|mereka)\b"
    if len(message.split()) > 7 or not re.search(refer + r"|\w{3,}nya\b", message.lower()):
        return message
    previous = [h["content"] for h in history if h.get("role") == "user" and h.get("content")]
    return f"{previous[-1][:200]} {re.sub(refer, ' ', message, flags=re.I)}" if previous else message


def _research(message, skill):
    """Memberi tahu tampilan sumber mana yang sedang ditelusuri. Gagal mencari tidak menggagalkan jawaban."""
    groups, searched = [], False
    body = {"message": message[:LIMIT], "skill": skill}
    try:
        for provider in _call("/api/research/plan", body)["providers"]:
            searched = True
            yield {"type": "searching", **provider}
            groups.append(_call("/api/research", {**body, "provider": provider["id"]})["sources"])
    except (RuntimeError, KeyError):
        pass
    return _merge(groups), searched


def _merge(groups):
    """Lima sumber teks bergiliran antar penyedia, ditambah paling banyak enam gambar."""
    text = [[s for s in g if not s.get("thumb")] for g in groups]
    picked, seen = [], set()
    for row in range(max(map(len, text), default=0)):
        for group in text:
            if row < len(group) and group[row]["url"] not in seen:
                seen.add(group[row]["url"])
                picked.append(group[row])
    return picked[:5] + [s for g in groups for s in g if s.get("thumb")][:6]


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
