import tempfile
import unittest
from pathlib import Path

from nusantara_ai.config import Settings
from nusantara_ai.core.agent import UniversalAgentCore


class FakeModel:
    def __init__(self, answer="Jawaban test."):
        self.answer = answer
        self.connected = True
        self.messages = None

    async def chat(self, messages):
        self.messages = messages
        return self.answer

    async def close(self):
        self.connected = False

    def status(self):
        return {"provider": "fake", "connected": self.connected}


class UniversalAgentCoreTests(unittest.IsolatedAsyncioTestCase):
    def _settings(self, root):
        settings = Settings()
        settings.runtime_dir = Path(root) / "runtime"
        settings.knowledge_sources_dir = Path(root) / "knowledge_sources"
        settings.memory_db = settings.runtime_dir / "nusantara_memory.sqlite3"
        settings.knowledge_db = settings.runtime_dir / "blender_knowledge.sqlite3"
        return settings

    async def test_general_chat_does_not_create_or_connect_blender_memory(self):
        with tempfile.TemporaryDirectory() as temp:
            settings = self._settings(temp)
            agent = UniversalAgentCore(settings)
            agent.model = FakeModel()
            agent.connected = True
            try:
                result = await agent.chat("Halo Nusantara AI")
                self.assertEqual(result["skill"], "chat")
                self.assertEqual(result["answer"], "Jawaban test.")
                self.assertIsNone(agent.skills.blender._engine)
                self.assertFalse(settings.memory_db.exists())
                self.assertFalse(agent.status()["integrations"]["blender"]["connected"])
            finally:
                await agent.close()

    async def test_code_skill_is_selected_and_persists_turn(self):
        with tempfile.TemporaryDirectory() as temp:
            settings = self._settings(temp)
            agent = UniversalAgentCore(settings)
            model = FakeModel("```python\nprint('ok')\n```")
            agent.model = model
            agent.connected = True
            try:
                result = await agent.chat("Buat kode Python sederhana", requested_skill="code")
                self.assertEqual(result["skill"], "code")
                self.assertTrue(result["code_validation"]["syntax_valid"])
                self.assertIn("MODE CODE AKTIF", model.messages[1]["content"])
                stats = agent.conversation_store.stats()
                self.assertEqual(stats["exchanges"], 1)
            finally:
                await agent.close()

    async def test_blender_engine_is_lazy_until_requested(self):
        with tempfile.TemporaryDirectory() as temp:
            agent = UniversalAgentCore(self._settings(temp))
            try:
                self.assertIsNone(agent.skills.blender._engine)
                self.assertFalse(agent.status()["integrations"]["blender"]["loaded"])
                self.assertFalse(agent.settings.memory_db.exists())
            finally:
                await agent.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
