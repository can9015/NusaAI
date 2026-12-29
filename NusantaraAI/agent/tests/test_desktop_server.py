import tempfile
import unittest
from pathlib import Path

from pydantic import ValidationError

from nusantara_ai.config import Settings
from nusantara_ai.core.agent import UniversalAgentCore
from nusantara_ai.desktop_server import ChatRequest, create_app


class DesktopServerTests(unittest.TestCase):
    def _settings(self, temp: str) -> Settings:
        settings = Settings()
        settings.runtime_dir = Path(temp) / "runtime"
        settings.memory_db = settings.runtime_dir / "memory.sqlite3"
        settings.knowledge_db = settings.runtime_dir / "knowledge.sqlite3"
        settings.knowledge_manifest_db = settings.runtime_dir / "manifest.sqlite3"
        settings.knowledge_sources_dir = Path(temp) / "knowledge_sources"
        settings.api_token = "test-local-token"
        settings.api_host = "127.0.0.1"
        return settings

    def test_server_rejects_non_loopback_bind(self):
        with tempfile.TemporaryDirectory() as temp:
            settings = self._settings(temp)
            settings.api_host = "0.0.0.0"
            with self.assertRaises(ValueError):
                create_app(settings)

    def test_universal_server_starts_without_blender_memory_database(self):
        with tempfile.TemporaryDirectory() as temp:
            settings = self._settings(temp)
            app = create_app(settings)
            self.assertEqual(app.state.token, "test-local-token")
            self.assertIsInstance(app.state.engine, UniversalAgentCore)
            self.assertIsNone(app.state.engine.skills.blender._engine)
            self.assertFalse(settings.memory_db.exists())
            paths = {route.path for route in app.routes}
            self.assertTrue({"/health", "/api/status", "/api/chat", "/api/read-only", "/api/memory"}.issubset(paths))
            self.assertIn("/api/plans/{plan_id}/execute", paths)

    def test_chat_request_supports_skill_selection(self):
        for skill in ("auto", "chat", "code", "blender"):
            request = ChatRequest(message="Halo", skill=skill)
            self.assertEqual(request.skill, skill)
        with self.assertRaises(ValidationError):
            ChatRequest(message="Halo", skill="image_gen")


if __name__ == "__main__":
    unittest.main(verbosity=2)
