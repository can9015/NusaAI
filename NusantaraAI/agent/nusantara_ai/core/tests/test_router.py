import unittest

from nusantara_ai.core.router import CoreRouter


class CoreRouterTests(unittest.TestCase):
    def setUp(self):
        self.router = CoreRouter()

    def test_general_prompt_defaults_to_chat_without_loading_blender(self):
        route = self.router.route("Halo, mari diskusikan ide aplikasi.")
        self.assertEqual(route.skill_id, "chat")
        self.assertEqual(route.capability, "chat.respond")

    def test_conceptual_blender_discussion_does_not_load_blender(self):
        for prompt in (
            "Apa itu Blender?",
            "Jelaskan konsep mesh dan material di Blender.",
            "Bagaimana cara membuat jalan di Blender secara konseptual?",
        ):
            self.assertEqual(self.router.route(prompt).skill_id, "chat", prompt)

    def test_explicit_code_choice_routes_to_code(self):
        route = self.router.route("Jelaskan kode ini.", requested_skill="code")
        self.assertEqual(route.skill_id, "code")
        self.assertEqual(route.reason, "explicit_code_selection")

    def test_blender_live_scene_question_routes_to_blender(self):
        route = self.router.route(
            "Tampilkan daftar object pada scene Blender saat ini berdasarkan pembacaan live MCP."
        )
        self.assertEqual(route.skill_id, "blender")

    def test_explicit_blender_modeling_action_routes_to_blender(self):
        route = self.router.route("Buat sebuah Cube baru di Blender.")
        self.assertEqual(route.skill_id, "blender")

    def test_auto_detects_code_requests(self):
        route = self.router.route("Buat kode Python untuk membaca JSON.", requested_skill="auto")
        self.assertEqual(route.skill_id, "code")

    def test_invalid_skill_selection_is_rejected(self):
        with self.assertRaises(ValueError):
            self.router.route("Halo", requested_skill="remove_bg")


if __name__ == "__main__":
    unittest.main(verbosity=2)
