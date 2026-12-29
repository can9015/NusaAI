import unittest

from nusantara_ai.skills.code.skill import CodeSkill, validate_python_fences


class FakeModel:
    def __init__(self, result):
        self.result = result
        self.messages = None

    async def chat(self, messages):
        self.messages = messages
        return self.result


class CodeSkillTests(unittest.IsolatedAsyncioTestCase):
    async def test_skill_uses_its_own_instructions_and_never_executes(self):
        model = FakeModel("```python\nprint('hello')\n```")
        answer, validation = await CodeSkill().respond(model, "Buat kode", [])
        self.assertIn("print", answer)
        self.assertEqual(validation["checked_python_blocks"], 1)
        self.assertTrue(validation["syntax_valid"])
        self.assertIn("Never execute generated code", model.messages[0]["content"])

    def test_python_syntax_validation_is_not_security_validation(self):
        report = validate_python_fences("```python\nimport os\nos.system('echo hi')\n```")
        self.assertTrue(report["syntax_valid"])
        self.assertIn("not_security", report["scope"])

    def test_invalid_python_syntax_is_reported(self):
        report = validate_python_fences("```python\ndef broken(:\n    pass\n```")
        self.assertFalse(report["syntax_valid"])
        self.assertEqual(report["errors"][0]["line"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
