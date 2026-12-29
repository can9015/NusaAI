import unittest

from nusantara_ai.asset_pipeline_reference import (
    build_asset_pipeline_reference,
    is_asset_pipeline_question,
)


class AssetPipelineReferenceTests(unittest.TestCase):
    def test_flutter_scene_glb_pipeline_gets_project_specific_evidence(self):
        prompt = (
            "Jelaskan pipeline aset desa untuk Flutter Scene dengan GLB, material, "
            "collision, instancing, LOD, dan export."
        )
        self.assertTrue(is_asset_pipeline_question(prompt))
        evidence = build_asset_pipeline_reference(prompt)
        self.assertIn("Blender 5.3", evidence)
        self.assertIn("EXT_mesh_gpu_instancing", evidence)
        self.assertIn("buildScenes", evidence)
        self.assertIn(".fsceneb", evidence)
        self.assertIn("Collider atau RigidBody", evidence)
        self.assertIn("import_pack_images", evidence)

    def test_general_zoning_discussion_does_not_get_unrelated_export_context(self):
        prompt = "Jelaskan pembagian area desa dan fungsi ruang secara konseptual."
        self.assertFalse(is_asset_pipeline_question(prompt))
        self.assertEqual(build_asset_pipeline_reference(prompt), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
