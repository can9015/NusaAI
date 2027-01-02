"""Urutan kerja: sambungkan, periksa scene, siapkan kode, jalankan, gambar hasil."""
from __future__ import annotations

import asyncio
import base64
import secrets
from pathlib import Path
from typing import Any

from .coder import generate
from .connection import launcher
from .connection.addon import direct
from .house.catalog import house_code, is_house
from .library import environment, materials, primitives, textures
from .scene import finish, inspect, screenshot

HEADER = primitives.CODE + materials.CODE


class Studio:
    def __init__(self) -> None:
        self.jobs: dict[str, dict[str, Any]] = {}  # hanya kode yang disiapkan server yang bisa dijalankan

    async def _send(self, engine_getter: Any, code: str) -> dict[str, Any]:
        engine = await engine_getter()
        reply = await engine.mcp.call("execute_blender_code", {"code": code})
        if reply.get("status") == "error":
            raise ValueError(str(reply.get("message") or reply)[-600:])
        return reply.get("result") or reply

    async def problem(self, engine_getter: Any) -> str:
        """Kosong bila tersambung, selain itu alasan gagalnya."""
        try:
            await self._send(engine_getter, "result = {'ok': True}")
            return ""
        except Exception as exc:
            return f"{type(exc).__name__}: {exc}"[:300]

    async def open_blender(self, engine_getter: Any) -> dict[str, Any]:
        problem = launcher.start_if_closed()
        if not problem:
            for _ in range(10):
                problem = await self.problem(engine_getter)
                if not problem:
                    break
                await asyncio.sleep(2)
        return {"connected": not problem, "problem": problem}

    async def _info(self, engine_getter: Any) -> dict[str, Any]:
        try:
            return await self._send(engine_getter, inspect.CODE)
        except Exception:
            return {}

    async def _shot(self, engine_getter: Any, keep: bool = True) -> str:
        try:
            path = Path((await self._send(engine_getter, screenshot.CODE))["path"])
            data = base64.b64encode(path.read_bytes()).decode()
            if not keep:
                path.unlink(missing_ok=True)
            return "data:image/jpeg;base64," + data
        except Exception:
            return ""  # model tetap jadi walau gambar gagal

    def _job(self, **job: Any) -> str:
        key = secrets.token_hex(8)
        self.jobs[key] = job
        return key

    async def prepare(self, request: str, model: Any, engine_getter: Any) -> dict[str, Any]:
        problem = await self.problem(engine_getter)
        extra = environment.plan(request)
        if textures.wants(request):
            photo = textures.code(await textures.fetch(request))
            if environment.wants_house(request):  # bangun dulu, tekstur terakhir
                extra = ((extra or ("", ""))[0] + photo, "tekstur Poly Haven")
            else:
                extra = (photo, "tekstur Poly Haven")
        template = is_house(request) and (not extra or environment.wants_house(request))
        if extra and not template:
            body, title = extra
        elif template:
            built = 0 if problem else (await self._info(engine_getter)).get("model", 0)
            body, title = house_code(request, built)
        else:
            scene = [] if problem else (await self._info(engine_getter)).get("rinci", [])
            body, title = await generate.write(model, request, scene), "model dari permintaan Anda"
        shift = not (extra and not template)
        code = finish.wrap(HEADER, body, shift)
        job = self._job(code=code, body=body, title=title, request=request, template=template, shift=shift,
                        extra=extra if template else None, repairs=0)
        return {"job": job, "title": title, "code": code, "template": template,
                "connected": not problem, "problem": problem}

    async def run(self, key: str, engine_getter: Any, model: Any = None) -> dict[str, Any]:
        job = self.jobs.get(key)
        if not job:
            raise ValueError("Kode sudah tidak ada (aplikasi dibuka ulang). Minta modelnya sekali lagi.")
        info = await self._info(engine_getter)
        # nomor desain dihitung ulang di sini: saat prepare, Blender mungkin masih tertutup
        if job["template"]:
            body, job["title"] = house_code(job["request"], info.get("model", 0))
            if job["extra"]:  # rumah sekaligus lingkungannya
                body += job["extra"][0]
                job["title"] += ", " + job["extra"][1]
            job["code"] = finish.wrap(HEADER, body)
        elif not info:
            raise ValueError("Blender tidak menjawab. Pastikan masih terbuka, lalu tekan Coba lagi.")
        before = await self._shot(engine_getter, keep=False)
        try:
            reply = await self._send(engine_getter, job["code"])
        except ValueError as exc:
            if job["template"] or job["repairs"] >= 2 or model is None:
                raise ValueError("Blender menolak kode: " + str(exc)) from exc
            body = await generate.write(model, job["request"], info.get("rinci", []), job["body"], str(exc))
            job.update(body=body, code=finish.wrap(HEADER, body, job["shift"]), repairs=job["repairs"] + 1)
            return {"repaired": True, "code": job["code"], "error": str(exc).strip().splitlines()[-1],
                    "traceback": str(exc), "scene": inspect.summary(info)}
        del self.jobs[key]  # jangan sampai dobel di scene
        return {"objects": reply.get("objek"), "title": job["title"], "code": job["code"],
                "scene": inspect.summary(info), "detail": "\n".join(info.get("rinci", [])), "before": before, "image": await self._shot(engine_getter)}
