import json
import unittest
from types import SimpleNamespace

import httpx

from nusantara_ai.engine import AgentEngine


class OllamaChatRequestTests(unittest.IsolatedAsyncioTestCase):
    async def test_thinking_is_disabled_at_top_level_and_not_saved(self):
        captured = {}

        async def handler(request):
            captured.update(json.loads(request.content.decode("utf-8")))
            return httpx.Response(
                200,
                json={
                    "message": {
                        "role": "assistant",
                        "content": "Jawaban final.",
                        "thinking": "private reasoning trace",
                    },
                    "done": True,
                    "done_reason": "stop",
                    "eval_count": 8,
                    "prompt_eval_count": 40,
                },
            )

        engine = AgentEngine.__new__(AgentEngine)
        engine.settings = SimpleNamespace(
            model="qwen3.5:4b-q4_K_M",
            num_ctx=8192,
            num_predict=1600,
            ollama_chat_url="http://ollama.test/api/chat",
        )
        engine.http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        try:
            answer = await engine._ollama_chat([{"role": "user", "content": "Halo"}])
        finally:
            await engine.http.aclose()

        self.assertEqual(answer, "Jawaban final.")
        self.assertIs(captured.get("think"), False)
        self.assertNotIn("think", captured.get("options", {}))
        self.assertEqual(engine._last_chat_metadata.get("thinking_length"), len("private reasoning trace"))
        self.assertEqual(engine._last_chat_metadata.get("content_length"), len("Jawaban final."))
        self.assertNotIn("private reasoning trace", json.dumps(engine._last_chat_metadata))


if __name__ == "__main__":
    unittest.main(verbosity=2)
