import unittest

from nusantara_ai.engine import AgentEngine as CompatibilityAgentEngine
from nusantara_ai.skills.blender.runtime import AgentEngine as BlenderAgentEngine
from nusantara_ai.blender_mcp import BlenderMCP as CompatibilityBlenderMCP
from nusantara_ai.skills.blender.mcp import BlenderMCP
from nusantara_ai.intent_router import classify_intent as compatibility_classify_intent
from nusantara_ai.skills.blender.router import classify_intent
from nusantara_ai.response_guard import strip_unverified_scene_state_claims as compatibility_guard
from nusantara_ai.skills.blender.response_guard import strip_unverified_scene_state_claims
from nusantara_ai.conversation_state import ConversationStateStore as CompatibilityConversationStore
from nusantara_ai.core.conversation import ConversationStateStore


class BlenderPackageBoundaryTests(unittest.TestCase):
    def test_legacy_engine_import_resolves_to_relocated_runtime(self):
        self.assertIs(CompatibilityAgentEngine, BlenderAgentEngine)

    def test_legacy_mcp_import_resolves_to_relocated_adapter(self):
        self.assertIs(CompatibilityBlenderMCP, BlenderMCP)

    def test_legacy_intent_router_import_resolves_to_skill_router(self):
        self.assertIs(compatibility_classify_intent, classify_intent)

    def test_legacy_response_guard_import_resolves_to_skill_guard(self):
        self.assertIs(compatibility_guard, strip_unverified_scene_state_claims)

    def test_legacy_conversation_import_resolves_to_core_store(self):
        self.assertIs(CompatibilityConversationStore, ConversationStateStore)


if __name__ == "__main__":
    unittest.main(verbosity=2)
