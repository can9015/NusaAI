import json
import unittest

import httpx

from nusantara_ai.planner import PLAN_JSON_SCHEMA, PlannerEngine


class PlannerCompatibilityTests(unittest.IsolatedAsyncioTestCase):
    async def test_falls_back_to_json_mode_when_schema_format_is_rejected(self):
        calls = []
        request_bodies = []
        plan = {
            "title": "Create box",
            "summary": "A small box blockout.",
            "assumptions": [],
            "operations": [{
                "step_id": "box", "op": "create_box", "name": "AI_Box",
                "depends_on": [], "args": {"dimensions": [1, 1, 1]}
            }],
            "verification": ["Object exists"],
        }

        async def handler(request):
            body = json.loads(request.content.decode("utf-8"))
            calls.append(body.get("format"))
            request_bodies.append(body)
            if len(calls) == 1:
                return httpx.Response(400, json={"error": "unsupported schema format"})
            return httpx.Response(200, json={"message": {"content": json.dumps(plan)}})

        planner = PlannerEngine("http://ollama.test/api/chat", "qwen-test", transport=httpx.MockTransport(handler))
        validated = await planner.create_plan(
            "Buat box", live_context="scene", memory_context="memory",
            knowledge_context="docs", existing_object_names=set()
        )
        self.assertEqual(calls[0], PLAN_JSON_SCHEMA)
        self.assertEqual(calls[1], "json")
        self.assertTrue(all(body.get("think") is False for body in request_bodies))
        self.assertTrue(all("think" not in body.get("options", {}) for body in request_bodies))
        self.assertEqual(validated["operations"][0]["op"], "create_box")


if __name__ == "__main__":
    unittest.main(verbosity=2)
