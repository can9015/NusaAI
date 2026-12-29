import json
import unittest

import httpx

from nusantara_ai.core.model import OllamaChatModel


class OllamaChatModelTests(unittest.IsolatedAsyncioTestCase):
    async def test_chat_request_disables_thinking_and_hides_thinking_text(self):
        captured = {}
        model = OllamaChatModel(
            base_url="http://ollama.test",
            model="qwen-test",
            num_ctx=4096,
            num_predict=512,
        )

        async def handler(request):
            captured.update(json.loads(request.content.decode("utf-8")))
            if request.url.path == "/api/tags":
                return httpx.Response(200, json={"models": [{"name": "qwen-test"}]})
            return httpx.Response(
                200,
                json={
                    "message": {
                        "role": "assistant",
                        "content": "Jawaban universal.",
                        "thinking": "private reasoning",
                    },
                    "done": True,
                    "done_reason": "stop",
                    "eval_count": 12,
                },
            )

        # Replace only the transport client; production client configuration is unchanged.
        model._client = httpx.AsyncClient(
            base_url="http://ollama.test",
            transport=httpx.MockTransport(handler),
        )
        model.connected = True
        try:
            answer = await model.chat([{"role": "user", "content": "Halo"}])
        finally:
            await model.close()

        self.assertEqual(answer, "Jawaban universal.")
        self.assertIs(captured["think"], False)
        self.assertEqual(captured["options"]["num_ctx"], 4096)
        self.assertNotIn("private reasoning", json.dumps(model.last_metadata))
        self.assertEqual(model.last_metadata["thinking_length"], len("private reasoning"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
