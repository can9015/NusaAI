"""Pengaturan lokal. Token tidak disimpan."""
import json
import os
import uuid
from pathlib import Path

# Versi ter-install memakai folder data sendiri agar tidak tercampur dengan versi pengembangan
INSTALLED = (Path(__file__).resolve().parents[2] / "installed.flag").is_file()
DIR = Path(os.getenv("APPDATA", str(Path.home()))) / ("OnoAI" if INSTALLED else "NusantaraAI")
FILE = DIR / "settings.json"
DEFAULT = {"name": "", "photo": "", "theme": "light", "font": 15, "wrap": False, "sound": False,
           "history": True, "web": True, "memory": True, "break_minutes": 0, "update_auto": False, "plugins": {"blender": False, "code": True},
           # tampilan
           "font_ui": "default", "font_reply": "sans", "width": "narrow", "motion": "system", "contrast": "system",
           "auto_dismiss": True, "virtualize": False, "scroll_on_send": True, "single_keys": True,
           # kemampuan dan suara
           "charts": True, "code_files": True, "auto_preview": True, "voice": "", "rate": "1", "dictation": "",
           # notifikasi dan aplikasi desktop
           "notify_done": True, "notify_attention": True, "notify_update": True,
           "keep_awake": False, "ask_download": True, "download_dir": "", "broadcast": False}


def load():
    try:
        data = {**DEFAULT, **json.loads(FILE.read_text("utf-8"))}
    except (OSError, ValueError):
        data = dict(DEFAULT)
    if "org_id" not in data:
        data["org_id"] = str(uuid.uuid4())
        save(data)
    return data


def save(data):
    DIR.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(data), "utf-8")
