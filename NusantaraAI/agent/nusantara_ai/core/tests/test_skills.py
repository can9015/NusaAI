import unittest

from nusantara_ai.core.skills import (
    DuplicateSkillError,
    SkillManifest,
    SkillNotFoundError,
    SkillRegistry,
)


def manifest(skill_id="chat", capabilities=("chat.respond",), enabled=True):
    return SkillManifest(
        skill_id=skill_id,
        name=skill_id.title(),
        description="Test skill",
        version="1.0.0",
        capabilities=capabilities,
        enabled=enabled,
    )


class SkillRegistryTests(unittest.TestCase):
    def test_register_and_list_preserve_deterministic_order(self):
        registry = SkillRegistry()
        registry.register(manifest("chat"))
        registry.register(manifest("blender", ("blender.scene.inspect",)))
        self.assertEqual([item["id"] for item in registry.to_list()], ["chat", "blender"])

    def test_register_rejects_non_manifest_values(self):
        registry = SkillRegistry()
        with self.assertRaises(TypeError):
            registry.register({"id": "chat"})

    def test_duplicate_requires_explicit_replacement(self):
        registry = SkillRegistry([manifest()])
        with self.assertRaises(DuplicateSkillError):
            registry.register(manifest(capabilities=("chat.respond", "chat.history")))
        registry.register(manifest(capabilities=("chat.respond", "chat.history")), replace=True)
        self.assertEqual(len(registry.get("chat").capabilities), 2)

    def test_disabled_skill_is_not_returned_for_capability_resolution(self):
        registry = SkillRegistry([manifest(enabled=False)])
        self.assertEqual(registry.find_capability("chat.respond"), ())

    def test_unknown_skill_raises_typed_error(self):
        with self.assertRaises(SkillNotFoundError):
            SkillRegistry().get("missing")


if __name__ == "__main__":
    unittest.main(verbosity=2)
