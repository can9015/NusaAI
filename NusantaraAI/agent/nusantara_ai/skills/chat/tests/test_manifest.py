import unittest

from nusantara_ai.skills.chat.manifest import SKILL_MANIFEST as CHAT
from nusantara_ai.skills.code.manifest import SKILL_MANIFEST as CODE
from nusantara_ai.core.skills import SkillRegistry


class GeneralSkillManifestTests(unittest.TestCase):
    def test_chat_and_code_are_registered_as_separate_skills(self):
        registry = SkillRegistry([CHAT, CODE])
        chat = registry.get("chat")
        code = registry.get("code")
        self.assertEqual(chat.skill_id, "chat")
        self.assertEqual(code.skill_id, "code")
        self.assertIn("chat.respond", chat.capabilities)
        self.assertIn("code.generate", code.capabilities)
        self.assertTrue(set(chat.capabilities).isdisjoint(code.capabilities))
        # Same relative filename is intentional: each instruction lives inside its own skill package.
        self.assertEqual(chat.instruction_file, "instructions/SKILL.md")
        self.assertEqual(code.instruction_file, "instructions/SKILL.md")


if __name__ == "__main__":
    unittest.main(verbosity=2)
