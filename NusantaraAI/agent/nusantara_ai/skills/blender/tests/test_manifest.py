import unittest

from nusantara_ai.core.skills import (
    DuplicateSkillError,
    SkillManifest,
    SkillRegistry,
    SkillRegistryError,
)
from nusantara_ai.skills.blender.manifest import SKILL_MANIFEST


class BlenderSkillManifestTests(unittest.TestCase):
    def test_blender_skill_declares_only_current_controlled_scope(self):
        self.assertEqual(SKILL_MANIFEST.skill_id, "blender")
        self.assertIn("blender.scene.inspect", SKILL_MANIFEST.capabilities)
        self.assertIn("blender.model.execute.create_box", SKILL_MANIFEST.capabilities)
        self.assertIn("blender.model.execute.create_road_strip", SKILL_MANIFEST.capabilities)
        self.assertIn("blender.model.verify", SKILL_MANIFEST.capabilities)
        self.assertEqual(SKILL_MANIFEST.instruction_file, "instructions/SKILL.md")

    def test_manifest_is_serializable_for_desktop_status(self):
        value = SKILL_MANIFEST.to_dict()
        self.assertEqual(value["id"], "blender")
        self.assertEqual(value["state"], "registered")
        self.assertTrue(value["enabled"])
        self.assertIn("blender.scene.inspect", value["capabilities"])

    def test_registry_finds_capability_without_executing_a_skill(self):
        registry = SkillRegistry([SKILL_MANIFEST])
        matches = registry.find_capability("blender.object.detail")
        self.assertEqual([item.skill_id for item in matches], ["blender"])

    def test_registry_rejects_duplicate_skill_ids_by_default(self):
        registry = SkillRegistry([SKILL_MANIFEST])
        with self.assertRaises(DuplicateSkillError):
            registry.register(SKILL_MANIFEST)

    def test_manifest_rejects_path_traversal_and_invalid_capabilities(self):
        with self.assertRaises(SkillRegistryError):
            SkillManifest(
                skill_id="unsafe",
                name="Unsafe",
                description="Invalid path",
                version="1.0.0",
                capabilities=("safe.read",),
                instruction_file="../../outside.md",
            )
        with self.assertRaises(SkillRegistryError):
            SkillManifest(
                skill_id="invalid",
                name="Invalid",
                description="Invalid capability",
                version="1.0.0",
                capabilities=("Run.Python",),
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
