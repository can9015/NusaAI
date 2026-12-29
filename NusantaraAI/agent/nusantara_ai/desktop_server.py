from __future__ import annotations

import ipaddress
import secrets
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from .config import Settings
from .engine import AgentEngine


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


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
    engine = AgentEngine(active_settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.engine = engine
        app.state.token = token
        await engine.connect()
        try:
            yield
        finally:
            await engine.close()

    app = FastAPI(title="Nusantara AI Local Engine", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1", "http://localhost", "http://127.0.0.1:8765", "http://localhost:8765"],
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
        return {"ok": True, "service": "Nusantara AI Local Engine"}

    @app.get("/api/status")
    async def status(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        return engine.status()

    @app.post("/api/chat")
    async def chat(request: ChatRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        try:
            return await engine.chat(request.message)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc

    @app.post("/api/read-only")
    async def set_read_only(request: ReadOnlyRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        engine.set_read_only(request.enabled)
        return {"read_only": engine.read_only}

    @app.get("/api/memory")
    async def memory(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        return {
            "status": engine.memory.status(active_settings.project_id),
            "context": engine.memory.build_context_packet(active_settings.project_id, max_chars=9000),
            "task_graph": engine.memory_ext.get_task_graph(active_settings.project_id),
            "plans": [engine.memory_ext.get_plan(active_settings.project_id, row["plan_id"]) for row in engine.memory_ext.list_plans(active_settings.project_id)],
            "checkpoints": engine.memory_ext.list_checkpoints_for_project(active_settings.project_id),
            "execution_runs": engine.memory_ext.list_execution_runs(active_settings.project_id),
        }

    @app.post("/api/plans/{plan_id}/execute")
    async def execute(plan_id: str, request: ExecuteRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_token(authorization)
        try:
            return await engine.approve_and_execute(plan_id, confirmed=request.confirmed)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"{type(exc).__name__}: {exc}") from exc

    app.state.token = token
    app.state.engine = engine
    return app


def main() -> int:
    settings = Settings()
    app = create_app(settings)
    token = app.state.token
    print("NUSANTARA AI LOCAL API")
    print(f"URL       : http://{settings.api_host}:{settings.api_port}")
    print("Token     : " + token)
    print("Bind      : loopback only; do not expose this service to LAN/public network.")
    print("Desktop   : configure the URL and token in NusantaraAI/desktop_ui.")
    uvicorn.run(app, host=settings.api_host, port=settings.api_port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
