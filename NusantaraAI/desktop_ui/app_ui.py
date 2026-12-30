"""Launcher NusantaraAI Desktop: server otomatis + jendela."""
import sys
from pathlib import Path
from wsgiref.simple_server import WSGIServer

import webview

import window_icon

from core import updater
from core.api import Api
from core.server import Server

# Server file bawaan pywebview hanya menampung 5 koneksi antre. Di Windows, koneksi
# selebihnya bisa ditolak sehingga sebagian JS tidak termuat (dialog kosong).
WSGIServer.request_queue_size = 128

if __name__ == "__main__":
    if updater.start_if_needed():
        sys.exit()
    server = Server()
    server.start()
    api = Api(server)
    api._window = webview.create_window(
        "OnoAI", str(Path(__file__).parent / "web" / "index.html"),
        js_api=api, width=1200, height=800, min_size=(760, 560))
    window_icon.apply(api._window)
    try:
        webview.start()
    finally:
        server.stop()
