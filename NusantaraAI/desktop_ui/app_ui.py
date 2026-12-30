"""Launcher NusantaraAI Desktop: server otomatis + jendela."""
from pathlib import Path

import webview

from core.api import Api
from core.server import Server

if __name__ == "__main__":
    server = Server()
    server.start()
    api = Api(server)
    api._window = webview.create_window(
        "NusantaraAI", str(Path(__file__).parent / "web" / "index.html"),
        js_api=api, width=1200, height=800, min_size=(760, 560))
    try:
        webview.start()
    finally:
        server.stop()
