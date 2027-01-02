"""Model wajib tiap versi (MODELS.json): cek yang sudah terpasang, lalu unduh lewat Ollama."""
import json
import os
import re
import threading
import urllib.request

from . import updater

NAME = re.compile(r"[\w.\-/]+(:[\w.\-]+)?")
_progress = {"running": False, "model": "", "percent": 0, "error": ""}


def _base():
    return os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")


def _full(model):
    return model if ":" in model else model + ":latest"


def required(sha=""):
    """Daftar milik versi `sha` di GitHub, atau yang terpasang bila sha kosong."""
    text = updater._remote(sha, "MODELS.json") if sha else updater._read("desktop_ui/MODELS.json")
    try:
        return [m for m in json.loads(text) if NAME.fullmatch(str(m.get("model", "")))]
    except (ValueError, TypeError, AttributeError):
        return []


def installed():
    """Nama model terpasang, atau None bila Ollama tidak berjalan."""
    try:
        with urllib.request.urlopen(_base() + "/api/tags", timeout=4) as response:
            return {_full(m["name"]) for m in json.load(response)["models"]}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _capabilities(model):
    request = urllib.request.Request(_base() + "/api/show", data=json.dumps({"model": model}).encode(),
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=4) as response:
            return list(json.load(response).get("capabilities") or [])
    except (OSError, ValueError, AttributeError, TypeError):
        return []


def catalog():
    """Semua model terpasang. Model tanpa kemampuan menjawab (mis. embedding) ditandai tidak bisa dipilih."""
    have = installed()
    labels = {_full(m["model"]): str(m.get("name", "")) for m in required()}
    items = []
    for name in sorted(have or ()):
        abilities = _capabilities(name)
        items.append({"model": name, "label": labels.get(name, ""),
                      "chat": not abilities or "completion" in abilities, "vision": "vision" in abilities})
    return {"ollama": have is not None, "items": items}


def status(sha=""):
    have = installed()
    models = [{**m, "installed": _full(m["model"]) in (have or ())} for m in required(sha)]
    return {"ollama": have is not None, "models": models,
            "missing": sum(not m["installed"] for m in models), **_progress}


def _pull(models):
    try:
        for model in models:
            _progress.update(model=model, percent=0)
            request = urllib.request.Request(_base() + "/api/pull", data=json.dumps({"model": model}).encode(),
                                             headers={"Content-Type": "application/json"})
            done = False
            with urllib.request.urlopen(request, timeout=600) as response:
                for line in response:
                    event = json.loads(line)
                    if event.get("error"):
                        raise ValueError(event["error"])
                    if event.get("total"):
                        _progress["percent"] = int(event.get("completed", 0) * 100 / event["total"])
                    done = done or event.get("status") == "success"
            if not done:
                raise ValueError("unduhan terputus")
    except (OSError, ValueError) as exc:
        _progress["error"] = f"Gagal memasang {_progress['model']}: {exc}"
    finally:
        _progress["running"] = False


def install(sha=""):
    state = status(sha)
    if not state["ollama"]:
        return {"ok": False, "error": "Ollama belum berjalan. Pasang atau buka Ollama dulu."}
    if not _progress["running"]:
        _progress.update(running=True, error="")
        threading.Thread(target=_pull, args=([m["model"] for m in state["models"] if not m["installed"]],),
                         daemon=True).start()
    return {"ok": True}
