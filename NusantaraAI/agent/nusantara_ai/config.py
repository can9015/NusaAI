from __future__ import annotations

import os
from pathlib import Path


def _load_env_file(path: Path) -> None:
    """Read a small .env file without adding a dotenv dependency."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


AGENT_ROOT = Path(__file__).resolve().parents[1]
_load_env_file(AGENT_ROOT / ".env")


class Settings:
    def __init__(self) -> None:
        self.agent_root = AGENT_ROOT
        self.runtime_dir = Path(os.getenv("NUSA_RUNTIME_DIR", str(AGENT_ROOT / "runtime"))).expanduser().resolve()
        self.knowledge_sources_dir = Path(os.getenv("NUSA_KNOWLEDGE_DIR", str(AGENT_ROOT / "knowledge_sources"))).expanduser().resolve()
        self.memory_db = Path(os.getenv("NUSA_MEMORY_DB", str(self.runtime_dir / "nusantara_memory.sqlite3"))).expanduser().resolve()
        self.knowledge_db = Path(os.getenv("NUSA_KNOWLEDGE_DB", str(self.runtime_dir / "blender_knowledge.sqlite3"))).expanduser().resolve()
        self.knowledge_manifest_db = Path(os.getenv("NUSA_KNOWLEDGE_MANIFEST_DB", str(self.runtime_dir / "knowledge_manifest.sqlite3"))).expanduser().resolve()
        self.model = os.getenv("NUSA_AI_MODEL", "qwen3.5:4b-q4_K_M")
        self.ollama_base_url = os.getenv("NUSA_AI_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
        self.ollama_chat_url = self.ollama_base_url + "/api/chat"
        self.ollama_tags_url = self.ollama_base_url + "/api/tags"
        self.ollama_embed_url = self.ollama_base_url + "/api/embed"
        self.embedding_model = os.getenv("NUSA_EMBED_MODEL", "").strip()
        self.blender_version = os.getenv("NUSA_BLENDER_VERSION", "5.3")
        self.project_id = os.getenv("NUSA_AI_PROJECT_ID", "nusantara-test")
        self.project_name = os.getenv("NUSA_AI_PROJECT_NAME", "Nusantara Test Scene")
        self.mcp_directory = Path(os.getenv("NUSA_MCP_DIRECTORY", str(AGENT_ROOT.parent / "blender_mcp" / "mcp"))).expanduser().resolve()
        self.mcp_host = os.getenv("NUSA_MCP_HOST", "127.0.0.1")
        self.mcp_port = int(os.getenv("NUSA_MCP_PORT", "9876"))
        self.api_host = os.getenv("NUSA_API_HOST", "127.0.0.1")
        self.api_port = int(os.getenv("NUSA_API_PORT", "8765"))
        self.api_token = os.getenv("NUSA_API_TOKEN", "").strip()
        self.num_ctx = int(os.getenv("NUSA_NUM_CTX", "8192"))
        self.num_predict = int(os.getenv("NUSA_NUM_PREDICT", "1600"))
        self.request_timeout_seconds = float(os.getenv("NUSA_REQUEST_TIMEOUT", "240"))
        self.read_only_default = os.getenv("NUSA_READ_ONLY", "true").strip().lower() not in {"0", "false", "no", "off"}
        self.max_tool_rounds = int(os.getenv("NUSA_MAX_TOOL_ROUNDS", "5"))
        self.max_context_chars = int(os.getenv("NUSA_MAX_CONTEXT_CHARS", "9000"))
        self.max_doc_download_bytes = int(os.getenv("NUSA_DOC_MAX_BYTES", str(750 * 1024 * 1024)))
        self.max_archive_files = int(os.getenv("NUSA_DOC_MAX_FILES", "30000"))
        self.max_archive_uncompressed_bytes = int(os.getenv("NUSA_DOC_MAX_UNCOMPRESSED", str(2 * 1024 * 1024 * 1024)))
        self.semantic_enabled = bool(self.embedding_model)

    def ensure_directories(self) -> None:
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        self.knowledge_sources_dir.mkdir(parents=True, exist_ok=True)
