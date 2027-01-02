from __future__ import annotations

from pathlib import Path

import os

import asyncio
import contextlib
import base64
import ipaddress
import secrets
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from .skills.blender import project as blender_project
from .skills.blender.studio import Studio
from . import websearch
from .config import Settings
from .core.agent import UniversalAgentCore
from .core.context import extra_context
from . import knowledge
from .recall import follow_up, recall
from . import guide
from .core.model import chosen
from .lang import is_english
from .skills import audit as audit_skill
from .skills import file as file_skill
from .skills import remove_bg


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    skill: Literal["auto", "chat", "code", "blender"] = "chat"
    history: list[dict[str, str]] | None = Field(default=None, max_length=50)

    images: list[dict[str, str]] = Field(default_factory=list, max_length=8)
    files: list[dict[str, str]] = Field(default_factory=list, max_length=8)
    memory: list[dict[str, Any]] = Field(default_factory=list, max_length=200)
    sources: list[dict[str, str]] = Field(default_factory=list, max_length=8)
    knowledge: str = Field(default="", max_length=500)
    model: str = Field(default="", max_length=200, pattern=r"^[\w.\-/:]*$")


class ResearchRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    skill: str = "chat"
    provider: str = ""


class ExportRequest(BaseModel):
    content: str = Field(min_length=1, max_length=500_000)
    format: str = Field(pattern=r"^[a-z0-9]{1,8}$")


class AuditRequest(BaseModel):
    action: Literal["plan", "file", "summary", "fix"]
    target: dict[str, str] = Field(default_factory=dict)
    path: str = Field(default="", max_length=500)
    overview: str = Field(default="", max_length=20_000)
    findings: str = Field(default="", max_length=40_000)
    goal: str = Field(default="", max_length=2000)
    model: str = Field(default="", max_length=200, pattern=r"^[\w.\-/:]*$")


class StudioRequest(BaseModel):
    action: Literal["prepare", "run", "open"]
    value: str = Field(max_length=4000)
    model: str = Field(default="", max_length=120)


class ReadOnlyRequest(BaseModel):
    enabled: bool


class ExecuteRequest(BaseModel):
    confirmed: bool


class ProjectMemoryResponse(BaseModel):
    context: str
    status: dict[str, Any]


def create_app(settings: Settings | None = None) -> FastAPI:
    active_settings = settings or Settings()
    host = active_settings.api_host.casefold()
    try:
        loopback = host == "localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        loopback = False
    if not loopback:
        raise ValueError("Nusantara AI Desktop API hanya boleh bind ke localhost/loopback.")

    token = active_settings.api_token or secrets.token_urlsafe(32)
    agent = UniversalAgentCore(active_settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.engine = agent
        app.state.token = token
        try:
            # Universal startup connects only to Ollama. Blender is lazy-loaded per request.
            with contextlib.suppress(Exception):
                await agent.connect()
            yield
        finally:
            await agent.close()

    app = FastAPI(title="Nusantara AI Universal Local Engine", version="1.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1",
            "http://localhost",
            "http://127.0.0.1:8765",
            "http://localhost:8765",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

    def require_token(authorization: str | None) -> None:
        expected = "Bearer " + token
        if not authorization or not secrets.compare_digest(authorization, expected):
            raise HTTPException(status_code=401, detail="Token lokal tidak valid.")

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {"ok": True, "service": "Nusantara AI Universal Local Engine"}

    @app.get("/api/status")
    async def status(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        return agent.status()

    @app.post("/api/chat")
    async def chat(request: ChatRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        with contextlib.suppress(Exception):
            await agent.connect()
        # pertanyaan lanjutan mengikuti chat ini; ingatan chat lain bisa membelokkan topik
        topic = follow_up(request.message, request.history)
        remembered, titles = ("", []) if topic else recall(request.message, request.memory)
        if topic:
            remembered = ("Pesan terakhir adalah pertanyaan lanjutan. Jawab tetap dalam topik pertanyaan "
                          f"sebelumnya: {topic}")
        # lampiran sudah membawa isinya sendiri
        found, documents, note = ("", [], "") if request.files or request.images else await asyncio.to_thread(
            knowledge.search, topic + " " + request.message, request.knowledge,
            Path(os.getenv("NUSA_RUNTIME_DIR", "").strip() or Path(__file__).parents[1] / "runtime") / "knowledge")
        english = is_english(request.message, request.history)
        shape = "" if request.files or request.images else guide.instruction(request.message, request.skill, english)
        if english:
            shape = f"The user writes in English. Write the whole answer in English, including headings. {shape}"
        context = "\n\n".join(filter(None, (websearch.today_note(), shape, remembered, found,
                                            websearch.as_context(request.sources))))
        token_ = extra_context.set(context)
        picked = chosen.set(request.model)
        try:
            result = await answer(request)
            if titles and result.get("skill") not in ("remove_bg", "blender"):
                result["memory_used"] = titles
            if documents or note:
                result["knowledge"] = {"titles": documents, "note": note}
            return result
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc
        finally:
            extra_context.reset(token_)
            chosen.reset(picked)

    async def answer(request: ChatRequest) -> dict[str, Any]:
        if request.images and not request.files and file_skill.is_background_request(request.message):
            return await asyncio.to_thread(remove_bg.run, request.message, request.images)
        if request.images or request.files:
            return await file_skill.run(agent.model, request.message, request.images + request.files,
                                        history=request.history)
        # pesan berisi lampiran kode tetap dikerjakan skill Code/Chat seperti semula
        if request.skill != "blender" and "\n--- File: " not in request.message \
                and not blender_project.matches(request.message):
            fmt = file_skill.detect_create(request.message)
            # di mode Code, permintaan file sumber tetap dikerjakan skill Code
            if fmt and (request.skill != "code" or fmt in ("docx", "pdf", "xlsx", "pptx", "svg", "zip")):
                return await file_skill.create(agent.model, request.message, fmt, history=request.history)
        return await agent.chat(request.message, requested_skill=request.skill, history=request.history)

    @app.post("/api/research/plan")
    async def research_plan(request: ResearchRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        return {"providers": [{"id": p, "label": websearch.LABELS[p]}
                              for p in websearch.plan(request.message, skill=request.skill)]}

    @app.post("/api/research")
    async def research(request: ResearchRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        english = ""
        if request.provider in ("global", "stackoverflow", "docs", "images"):
            with contextlib.suppress(Exception):
                await agent.connect()
                english = await websearch.to_english(agent.model, request.message)
        return {"sources": await websearch.search(request.provider, request.message, english=english)}

    @app.post("/api/export")
    async def export(request: ExportRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        try:
            data = await asyncio.to_thread(file_skill.export, request.content, request.format)
        except ImportError as exc:
            raise HTTPException(status_code=500, detail=f"Pustaka belum terpasang: {exc.name}") from exc
        return {"data": base64.b64encode(data).decode()}

    @app.post("/api/audit")
    async def audit(request: AuditRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        try:
            if request.action == "plan":
                return await asyncio.to_thread(audit_skill.plan, request.target)
            await agent.connect()
            chosen.set(request.model)  # berlaku untuk permintaan ini saja
            if request.action == "file":
                return await audit_skill.review_file(agent.model, request.target, request.path, request.goal)
            if request.action == "fix":
                return await audit_skill.fix_file(agent.model, request.target, request.path, request.findings,
                                                  request.goal)
            return {"answer": await audit_skill.summarize(agent.model, request.overview, request.findings, request.goal)}
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc

    studio = Studio()

    @app.post("/api/blender/studio")
    async def blender_studio(request: StudioRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        picked = chosen.set(request.model)
        try:
            await agent.connect()
            if request.action == "run":
                return await studio.run(request.value, agent.get_blender_engine)
            if request.action == "open":
                return await studio.open_blender(agent.get_blender_engine)
            return await studio.prepare(request.value, agent.model, agent.get_blender_engine)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc
        finally:
            chosen.reset(picked)

    @app.post("/api/read-only")
    async def set_read_only(
        request: ReadOnlyRequest,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_token(authorization)
        agent.set_read_only(request.enabled)
        return {"read_only": agent.read_only}

    @app.get("/api/memory")
    async def memory(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        try:
            blender = await agent.get_blender_engine()
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=f"Blender skill belum dapat dihubungkan: {type(exc).__name__}: {exc}",
            ) from exc
        project_id = active_settings.project_id
        return {
            "status": blender.memory.status(project_id),
            "context": blender.memory.build_context_packet(project_id, max_chars=9000),
            "task_graph": blender.memory_ext.get_task_graph(project_id),
            "plans": [
                blender.memory_ext.get_plan(project_id, row["plan_id"])
                for row in blender.memory_ext.list_plans(project_id)
            ],
            "checkpoints": blender.memory_ext.list_checkpoints_for_project(project_id),
            "execution_runs": blender.memory_ext.list_execution_runs(project_id),
        }

    @app.post("/api/plans/{plan_id}/execute")
    async def execute(
        plan_id: str,
        request: ExecuteRequest,
        authorization: str | None = Header(default=None),
    ) -> dict[str, Any]:
        require_token(authorization)
        try:
            blender = await agent.get_blender_engine()
            return await blender.approve_and_execute(plan_id, confirmed=request.confirmed)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"{type(exc).__name__}: {exc}") from exc

    app.state.token = token
    app.state.engine = agent
    return app


def main() -> int:
    settings = Settings()
    app = create_app(settings)
    print("NUSANTARA AI UNIVERSAL LOCAL API")
    print(f"URL       : http://{settings.api_host}:{settings.api_port}")
    print("Token     : " + app.state.token)
    print("Bind      : loopback only; do not expose this service to LAN/public network.")
    print("Desktop   : configure the URL and token in NusantaraAI/desktop_ui.")
    uvicorn.run(app, host=settings.api_host, port=settings.api_port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
