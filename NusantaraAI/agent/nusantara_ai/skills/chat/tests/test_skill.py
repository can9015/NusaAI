import unittest

from nusantara_ai.skills.chat.skill import ChatSkill


class FakeModel:
    def __init__(self):
        self.messages = None

    async def chat(self, messages):
        self.messages = messages
        return "Halo dari chat."


class ChatSkillTests(unittest.IsolatedAsyncioTestCase):
    async def test_uses_its_own_instructions_and_context(self):
        model = FakeModel()
        skill = ChatSkill()
        result = await skill.respond(
            model,
            "Halo",
            [{"role": "user", "content": "Nama proyek Nusantara"}],
        )
        self.assertEqual(result, "Halo dari chat.")
        self.assertEqual(model.messages[-2]["content"], "Nama proyek Nusantara")
        self.assertIn("helpful universal assistant", model.messages[0]["content"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
