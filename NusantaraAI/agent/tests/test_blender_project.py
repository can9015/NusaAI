import asyncio

from nusantara_ai.skills.blender import project


class Model:
    async def chat(self, messages, **_):
        if "bpy" in messages[0]["content"]:
            return "```python\nimport bpy\nbpy.data.objects.new(name='Tiang', object_data=None)\n```"
        return "1. Pakai skala meter."


class Engine:
    def __init__(self):
        self.calls = []
        self.mcp = self

    async def _preflight(self):
        return {}, "kosong"

    async def call(self, name, args):
        self.calls.append(name)
        return {"status": "ok"}


def test_project_flow_is_remembered_and_needs_permission(tmp_path):
    engine = Engine()

    async def get():
        return engine

    def run(text, builder):
        return asyncio.run(builder.handle(text, Model(), get))

    first = project.ProjectBuilder(tmp_path)
    assert "lengkap" in run("proyek baru: rumah", first)
    run("proyek baru: rumah panggung, low poly, game", first)
    assert "```python" in run("proyek lanjut", first)
    assert "proyek izinkan" in run("proyek jalankan", first)
    assert not engine.calls
    again = project.ProjectBuilder(tmp_path)  # aplikasi dibuka ulang
    run("proyek izinkan", again)
    assert "sudah dijalankan" in run("proyek jalankan", again)
    assert again.load()["index"] == 1 and engine.calls == ["execute_blender_code"]


def test_unsafe_code_is_rejected():
    for code in ("import os", "import bpy\nbpy.ops.wm.quit_blender()", "x = ().__class__"):
        assert project.check_code(code)
    assert not project.matches("proyek saya error")
