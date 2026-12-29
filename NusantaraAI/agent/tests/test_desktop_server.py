import tempfile
import unittest
from pathlib import Path

from nusantara_ai.config import Settings
from nusantara_ai.desktop_server import create_app
from nusantara_ai.memory_recovery import initialize_memory_database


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

    def test_server_is_loopback_and_exposes_expected_routes(self):
        with tempfile.TemporaryDirectory() as temp:
            settings = self._settings(temp)
            # AgentEngine intentionally rejects a missing memory database.
            # Initialize an isolated test database explicitly instead of
            # weakening the production startup guard.
            initialize_memory_database(
                settings.memory_db,
                settings.project_id,
                settings.project_name,
                confirmed=True,
            )
            app = create_app(settings)
            self.assertEqual(app.state.token, "test-local-token")
            paths = {route.path for route in app.routes}
            self.assertTrue({"/health", "/api/status", "/api/chat", "/api/read-only", "/api/memory"}.issubset(paths))
            self.assertIn("/api/plans/{plan_id}/execute", paths)


if __name__ == "__main__":
    unittest.main(verbosity=2)
