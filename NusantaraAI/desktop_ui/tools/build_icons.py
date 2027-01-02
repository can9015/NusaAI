"""Membuat web/assets/icons/*.svg lalu web/features/icons/icons.js.
Tambah ikon: taruh SVG di assets/icons/<grup>/ lalu jalankan `python tools/build_icons.py`.
Ikon buatan sendiri, bukan logo resmi. `--reset` menimpa SVG bawaan."""
import json, sys
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
OUT = WEB / "assets" / "icons"
C = lambda x, y, r: f'<circle cx="{x}" cy="{y}" r="{r}"/>'
P = lambda d: f'<path d="{d}"/>'
DOC = P("M6 2h8l5 5v15H6zM14 2v5h5")
CUBE = P("M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10")
GLOBE = C(12, 12, 10) + P("M2 12h20M12 2c3 3 4 6 4 10s-1 7-4 10c-3-3-4-6-4-10s1-7 4-10z")
SEARCH = C(10.5, 10.5, 6.5) + P("M15.5 15.5L21 21")
FOLDER = P("M3 6h6l2 2h10v11H3z")
CHAT = P("M4 4h16v12H9l-5 4z")
CODE = P("M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16")

UI = {
 "menu": P("M4 6h16M4 12h16M4 18h16"), "back": P("M15 5l-7 7 7 7"), "forward": P("M9 5l7 7-7 7"),
 "plus": P("M12 5v14M5 12h14"),
 "book": P("M12 6c-2-2-5-2-9-1v14c4-1 7-1 9 1 2-2 5-2 9-1V5c-4-1-7-1-9 1zM12 6v14"), "down": P("M5 9l7 7 7-7"), "search": SEARCH, "folder": FOLDER,
 "library": P("M4 4v16M9 4v16M14 5l5 15"), "explore": C(12, 12, 9) + P("M15.5 8.5l-2 5-5 2 2-5z"),
 "plugin": P("M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0zM12 18v4"),
 "send": P("M12 20V4M5 11l7-7 7 7"), "stop": '<rect x="6" y="6" width="12" height="12" rx="2"/>',
 "mic": '<rect x="9" y="3" width="6" height="11" rx="3"/>' + P("M5 11a7 7 0 0 0 14 0M12 18v3"),
 "copy": '<rect x="8" y="8" width="12" height="12" rx="2"/>' + P("M16 8V4H4v12h4"),
 "check": P("M4 12l5 5L20 6"), "speak": P("M4 9h4l5-4v14l-5-4H4zM17 9a5 5 0 0 1 0 6"),
 "retry": P("M20 12a8 8 0 1 1-2.3-5.6M20 3v5h-5"), "download": P("M12 3v12M7 10l5 5 5-5M4 20h16"),
 "close": P("M6 6l12 12M18 6L6 18"), "edit": P("M4 20l1-4L16 5l3 3L8 19zM14 7l3 3"),
 "eye": P("M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z") + C(12, 12, 3),
 "share": C(18, 5, 2.5) + C(6, 12, 2.5) + C(18, 19, 2.5) + P("M8.2 10.8l7.6-4.6M8.2 13.2l7.6 4.6"),
 "outline": P("M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01"),
 "more": P("M5 12h.01M12 12h.01M19 12h.01"), "trash": P("M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"),
 "bell": P("M6 16v-5a6 6 0 0 1 12 0v5l2 2H4zM10 21h4"), "user": C(12, 8, 4) + P("M4 21c1-5 15-5 16 0"),
 "shield": P("M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z"),
 "card": '<rect x="3" y="5" width="18" height="14" rx="2"/>' + P("M3 10h18M7 15h3"),
 "heart": P("M12 20s-8-5-8-11a4.5 4.5 0 0 1 8-3 4.5 4.5 0 0 1 8 3c0 6-8 11-8 11z"),
}
APP = {"blender": CUBE, "code": CODE, "chat": CHAT, "files": FOLDER, "web": GLOBE,
       "remove_bg": P("M4 4h4M11 4h4M4 4v4M4 11v4M20 9v11H9z"),
       "memory": P("M7 4h10v16l-5-4-5 4z"),
       "github": C(6, 5, 2.5) + C(6, 19, 2.5) + C(18, 7, 2.5) + P("M6 7.500v9M18 9.5c0 5-7 4-11 7"),
       "folder": FOLDER + P("M8 14l3 3 5-6"),
       "clipboard": P("M8 5H6v16h12V5h-2M9 3h6v4H9z")}
SOURCE = {"images": '<rect x="3" y="5" width="18" height="14" rx="2"/>' + C(9, 10, 1.6) + P("M4 18l5-5 4 4 3-3 4 4"),
          "diskusi": P("M3 4h13v9H9l-4 3v-3H3zM16 9h5v8h-2v3l-4-3h-5v-2"), "docs": DOC + P("M9 12h7M9 16h7"),
          "web": GLOBE, "searxng": SEARCH, "wikipedia": CHAT, "wikipedia_en": CHAT, "stackoverflow": CODE}
# nama: (label, warna, ekstensi)
FILE = {
 "doc": ("DOC", "#2457c5", "doc docx rtf odt"), "pdf": ("PDF", "#c62828", "pdf"),
 "xls": ("XLS", "#1b7f3b", "xls xlsx xlsm"), "csv": ("CSV", "#2e7d32", "csv tsv"),
 "ppt": ("PPT", "#c4540f", "ppt pptx"), "zip": ("ZIP", "#7a5f14", "zip rar 7z gz tar"),
 "img": ("IMG", "#7b3fbf", "png jpg jpeg webp bmp gif tif tiff"), "svg": ("SVG", "#b0307a", "svg"),
 "audio": ("AUD", "#0b7285", "mp3 wav ogg m4a flac"), "video": ("VID", "#5f3dc4", "mp4 mov mkv avi webm"),
 "python": ("PY", "#2b5b84", "py pyw ipynb"), "javascript": ("JS", "#7a6500", "js mjs cjs jsx"),
 "typescript": ("TS", "#235a97", "ts tsx"), "html": ("HTML", "#b8431f", "html htm"),
 "css": ("CSS", "#1f5fa8", "css scss"), "json": ("JSON", "#555555", "json"),
 "sql": ("SQL", "#8a4b08", "sql db sqlite sqlite3"), "shell": ("SH", "#2f3b45", "sh bat ps1 cmd"),
 "config": ("CFG", "#6b5b73", "yml yaml toml ini env xml"), "text": ("TXT", "#5f6368", "txt log"),
 "markdown": ("MD", "#37474f", "md"), "blend": ("3D", "#b35400", "blend fbx obj glb gltf stl"),
 "exe": ("APP", "#444c56", "exe msi apk"), "generic": ("FILE", "#5f6368", ""),
}

def line(body):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')

def badge(label, color):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 28">'
            f'<path d="M4 1h11l7 7v17a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V3a2 2 0 0 1 2-2z" fill="#fff" stroke="{color}" stroke-width="1.6"/>'
            f'<path d="M15 1v7h7" fill="none" stroke="{color}" stroke-width="1.6"/><path d="M2 15h20v9H2z" fill="{color}"/>'
            f'<text x="12" y="22" text-anchor="middle" font-size="{7 if len(label) < 4 else 5.6}" font-weight="700" '
            f'font-family="Segoe UI,sans-serif" fill="#fff">{label}</text></svg>')

defaults = {"ui": {k: line(v) for k, v in UI.items()}, "app": {k: line(v) for k, v in APP.items()},
            "source": {k: line(v) for k, v in SOURCE.items()},
            "file": {k: badge(v[0], v[1]) for k, v in FILE.items()}}
data = {}
for group, items in defaults.items():
    folder = OUT / group
    folder.mkdir(parents=True, exist_ok=True)
    for name, svg in items.items():
        path = folder / f"{name}.svg"
        if "--reset" in sys.argv or not path.exists():
            path.write_text(svg + "\n", "utf-8")
    data[group] = {p.stem: p.read_text("utf-8").strip() for p in sorted(folder.glob("*.svg"))}

ext = {e: name for name, v in FILE.items() for e in v[2].split()}
js = """// DIBUAT OTOMATIS oleh tools/build_icons.py. Ubah SVG di assets/icons/, jangan file ini.
const icons=(()=>{
 const SET=%s;
 const EXT=%s;
 const pick=(group,id,fallback,cls)=>(SET[group][id]||SET[group][fallback]).replace('<svg ',`<svg class="${cls}" aria-hidden="true" `);
 const file=name=>{const e=String(name||'').toLowerCase().split('.').pop();return pick('file',EXT[e],'generic','ficon')};
 const ui=id=>pick('ui',id,'more','uicon');
 const app=id=>pick('app',id,'chat','uicon');
 const site=id=>pick('source',id,'web','sicon');
 // mengisi elemen statis ber-atribut data-icon="grup:nama"
 const apply=(root=document)=>root.querySelectorAll('[data-icon]').forEach(el=>{
  const [g,n]=el.dataset.icon.split(':');el.insertAdjacentHTML('afterbegin',pick(g,n,null,'uicon'));el.removeAttribute('data-icon')});
 apply();
 return {file,ui,app,site,apply,globe:site('web')};
})();
""" % (json.dumps(data, separators=(",", ":")), json.dumps(ext, separators=(",", ":")))
(WEB / "features" / "icons" / "icons.js").write_text(js, "utf-8")

# lembar contoh semua ikon
cells, i = [], 0
for group, items in data.items():
    for name, svg in items.items():
        x, y = (i % 8) * 90, (i // 8) * 70
        inner = svg.replace("<svg ", f'<svg x="{x+29}" y="{y+8}" width="32" height="34" color="#222" ', 1)
        cells.append(f'{inner}<text x="{x+45}" y="{y+58}" text-anchor="middle">{name}</text>')
        i += 1
(OUT / "preview.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="{(i+7)//8*70}" font-family="sans-serif" font-size="10">'
    f'<rect width="100%" height="100%" fill="#fff"/>{"".join(cells)}</svg>', "utf-8")
print(i, "ikon")
