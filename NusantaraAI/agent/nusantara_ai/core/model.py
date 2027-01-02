"""Shared asynchronous model access for universal Nusantara AI skills."""
from __future__ import annotations

from contextvars import ContextVar
from typing import Any

import httpx

from .context import fit, with_context


# model pilihan pengguna untuk permintaan yang sedang berjalan; kosong = bawaan
chosen: ContextVar[str] = ContextVar("chosen_model", default="")


class ModelConnectionError(RuntimeError):
    """Raised when the configured local model is unavailable."""


class OllamaChatModel:
    """Small shared Ollama chat client; thinking traces are never returned or stored."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout_seconds: float = 240.0,
        num_ctx: int = 8192,
        num_predict: int = 1600,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model
        self.timeout_seconds = float(timeout_seconds)
        self.num_ctx = int(num_ctx)
        self.num_predict = int(num_predict)
        self._client: httpx.AsyncClient | None = None
        self.connected = False
        self.last_metadata: dict[str, Any] = {}

    async def connect(self) -> dict[str, Any]:
        if self.connected:
            return self.status()
        timeout = httpx.Timeout(
            connect=10.0,
            read=self.timeout_seconds,
            write=30.0,
            pool=30.0,
        )
        self._client = httpx.AsyncClient(timeout=timeout)
        try:
            response = await self._client.get(self.base_url + "/api/tags")
            response.raise_for_status()
            models = response.json().get("models", [])
            names = {
                str(item.get("name"))
                for item in models
                if isinstance(item, dict) and item.get("name")
            }
            if self.model_name not in names:
                raise ModelConnectionError(
                    f"Model Ollama {self.model_name!r} tidak ditemukan. Jalankan ollama list."
                )
            self.connected = True
            return self.status()
        except Exception:
            await self.close()
            raise

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
        self.connected = False

    def status(self) -> dict[str, Any]:
        return {
            "provider": "ollama",
            "model": self.model_name,
            "connected": self.connected,
            "base_url": self.base_url,
        }

    async def capabilities(self, model: str | None = None) -> list[str]:
        """Kemampuan model menurut Ollama; daftar kosong bila tidak dilaporkan."""
        if self._client is None:
            return []
        try:
            response = await self._client.post(self.base_url + "/api/show", json={"model": model or chosen.get() or self.model_name})
            response.raise_for_status()
            return list(response.json().get("capabilities") or [])
        except (httpx.HTTPError, ValueError):
            return []

    async def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        num_predict: int | None = None,
        temperature: float = 0.2,
        use_context: bool = True,
    ) -> str:
        if not self.connected or self._client is None:
            raise RuntimeError("Model belum terhubung. Panggil connect() terlebih dahulu.")
        response = await self._client.post(
            self.base_url + "/api/chat",
            json={
                "model": model or chosen.get() or self.model_name,
                "messages": fit(with_context(messages) if use_context else messages,
                                self.num_ctx, num_predict or self.num_predict),
                "stream": False,
                "think": False,
                "options": {
                    "temperature": temperature,
                    "num_ctx": self.num_ctx,
                    "num_predict": num_predict or self.num_predict,
                },
                "keep_alive": "10m",
            },
        )
        response.raise_for_status()
        data = response.json()
        message = data.get("message", {})
        content = message.get("content", "") if isinstance(message, dict) else ""
        self.last_metadata = {
            "done": data.get("done"),
            "done_reason": data.get("done_reason"),
            "eval_count": data.get("eval_count"),
            "prompt_eval_count": data.get("prompt_eval_count"),
            "thinking_length": len(str(message.get("thinking") or "")) if isinstance(message, dict) else 0,
            "content_length": len(str(content or "")),
        }
        return str(content or "").strip()
