"""Audit kode. Folder hanya dibaca bila dipilih pengguna lewat dialog Windows; tidak ada yang diubah."""
import json
import secrets
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

import webview

import bridge
from core import store
from features.prefs.desktop import choose_path

from . import vault


def _file():
    return store.DIR / "audit.json"


MODES = ("ask", "read", "low", "all")
# izin "sekali": hanya di memori, jadi hilang saat aplikasi ditutup
_grants: dict[str, tuple[str, str]] = {}


def _github(path, token):
    """GET ke api.github.com; token tidak pernah dikirim ke alamat lain."""
    request = urllib.request.Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + token, "User-Agent": "OnoAI-audit"})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)


def _folders():
    # disimpan terpisah dari settings.json agar tampilan tidak bisa menambah folder tanpa dialog
    try:
        data = json.loads(_file().read_text("utf-8"))
        saved = data.get("permissions") or {}
        return {"folders": list(data.get("folders", [])), "login": str(data.get("login", "")),
                "since": str(data.get("since", "")),
                "permissions": {k: saved.get(k) if saved.get(k) in MODES else "ask" for k in ("github", "local")}}
    except (OSError, ValueError, AttributeError):
        return {"folders": [], "login": "", "since": "", "permissions": {"github": "ask", "local": "ask"}}


def _remember(data):
    store.DIR.mkdir(parents=True, exist_ok=True)
    _file().write_text(json.dumps(data), "utf-8")


def repo_path(root, diff):
    """Jalur di patch dibuat relatif terhadap akar repo Git, agar `git apply` tidak melewatinya diam-diam."""
    base = Path(root)
    top = next((p for p in (base, *base.parents) if (p / ".git").exists()), None)
    if not top or top == base:
        return diff
    prefix = base.relative_to(top).as_posix() + "/"
    return diff.replace("--- a/", "--- a/" + prefix, 1).replace("+++ b/", "+++ b/" + prefix, 1)


def _readable(message):
    """'HTTP 422: {"detail": "..."}' menjadi kalimatnya saja."""
    try:
        return str(json.loads(message[message.index("{"):])["detail"])
    except (ValueError, KeyError, TypeError):
        return message


class AuditApi:
    def audit_access(self):
        data = _folders()
        connected = bool(vault.load())
        return {**data, "github": connected, "login": data["login"] if connected else ""}

    def audit_set_permission(self, plugin, mode):
        data = _folders()
        if plugin in data["permissions"] and mode in MODES:
            data["permissions"][plugin] = mode
            _remember(data)

    def audit_grant(self, plugin, key):
        """Izin sekali untuk satu repo atau satu folder."""
        if plugin not in ("github", "local") or not str(key):
            return ""
        grant = secrets.token_urlsafe(16)
        _grants[grant] = (plugin, str(key))
        return grant

    def github_repos(self):
        token = vault.load()
        if not token:
            return {"ok": False, "error": "GitHub belum terhubung."}
        try:
            found = _github("/user/repos?per_page=30&sort=pushed", token)
            return {"ok": True, "items": [{"name": r["full_name"], "url": r["html_url"], "private": bool(r["private"]),
                                           "language": r.get("language") or ""} for r in found]}
        except urllib.error.HTTPError as exc:
            return {"ok": False, "error": f"Daftar repo ditolak GitHub (HTTP {exc.code})."}
        except (OSError, ValueError, KeyError, TypeError):
            return {"ok": False, "error": "GitHub tidak terjangkau."}

    def audit_add_folder(self):
        path = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        if not path:
            return ""
        folder = str(Path(path if isinstance(path, str) else path[0]).resolve())
        if Path(folder).parent == Path(folder):
            return ""  # seluruh drive tidak diizinkan
        data = _folders()
        data["folders"] = [folder, *[f for f in data["folders"] if f != folder]][:20]
        _remember(data)
        return folder

    def audit_remove_folder(self, folder):
        data = _folders()
        data["folders"] = [f for f in data["folders"] if f != folder]
        if not data["folders"]:
            data["permissions"]["local"] = "ask"
        _remember(data)
        for grant in [g for g, value in _grants.items() if value == ("local", folder)]:
            del _grants[grant]

    def github_connect(self, token):
        token = str(token or "").strip()
        if not token.isascii() or len(token) < 20 or any(c.isspace() for c in token):
            return {"ok": False, "error": "Token tidak terlihat benar."}
        try:
            login = _github("/user", token)["login"]
        except urllib.error.HTTPError as exc:
            return {"ok": False, "error": f"GitHub menolak token (HTTP {exc.code})."}
        except (OSError, ValueError, KeyError):
            return {"ok": False, "error": "GitHub tidak terjangkau."}
        try:
            vault.save(token)
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
        _remember({**_folders(), "login": login, "since": date.today().isoformat()})
        return {"ok": True, "login": login}

    def github_disconnect(self):
        vault.clear()
        data = _folders()
        data["permissions"]["github"] = "ask"
        _remember({**data, "login": ""})
        for grant in [g for g, value in _grants.items() if value[0] == "github"]:
            del _grants[grant]

    def audit_run(self, action, target, path="", overview="", findings="", goal=""):
        target = dict(target or {})
        if target.get("type") == "local":
            if target.get("root") not in _folders()["folders"]:
                return {"ok": False, "error": "Folder ini belum diberi izin."}
            clean = {"type": "local", "root": target["root"]}
        else:
            clean = {"type": "github", "url": str(target.get("url", "")), "token": vault.load()}
        key = clean["root"] if clean["type"] == "local" else clean["url"]
        if (_folders()["permissions"][clean["type"]] == "ask"
                and _grants.get(str(target.get("grant", ""))) != (clean["type"], key)):
            return {"ok": False, "error": "Izin akses belum diberikan atau sudah berakhir."}
        if bridge.MOCK:
            return {"ok": False, "error": "Mode simulasi: audit tidak tersedia."}
        if not self._server.ready.wait(60):
            return {"ok": False, "error": self._server.error or "Server belum siap."}
        try:
            data = bridge._call("/api/audit", {"model": store.load().get("model", ""), "action": action, "target": clean, "path": path,
                                               "overview": overview[:20_000], "findings": findings[:40_000],
                                               "goal": str(goal)[:2000]})
        except Exception as exc:
            return {"ok": False, "error": _readable(str(exc))}
        if action == "fix" and clean["type"] == "local":
            data["patch"] = repo_path(clean["root"], data["patch"])
        return {"ok": True, **data}

    def audit_save(self, name, content):
        target = choose_path(self._window, Path(str(name)).name)
        if not target:
            return False
        target.write_bytes(str(content).encode("utf-8"))  # akhiran baris LF dipertahankan
        return True
