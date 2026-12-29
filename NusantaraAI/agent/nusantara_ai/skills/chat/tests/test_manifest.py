import unittest

from nusantara_ai.skills.chat.manifest import SKILL_MANIFEST as CHAT
from nusantara_ai.skills.code.manifest import SKILL_MANIFEST as CODE
from nusantara_ai.core.skills import SkillRegistry


class GeneralSkillManifestTests(unittest.TestCase):
    def test_chat_and_code_are_registered_as_separate_skills(self):
        registry = SkillRegistry([CHAT, CODE])
        self.assertEqual(registry.get("chat").skill_id, "chat")
        self.assertEqual(registry.get("code").skill_id, "code")
        self.assertIn("chat.respond", registry.get("chat").capabilities)
        self.assertIn("code.generate", registry.get("code").capabilities)
        self.assertNotEqual(registry.get("chat").instruction_file, registry.get("code").instruction_file)


if __name__ == "__main__":
    unittest.main(verbosity=2)
