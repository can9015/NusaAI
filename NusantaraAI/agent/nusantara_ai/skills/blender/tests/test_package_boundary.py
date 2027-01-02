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



from nusantara_ai.api_registry import APISymbolRegistry as CompatibilityRegistry
from nusantara_ai.skills.blender.api_registry import APISymbolRegistry
from nusantara_ai.planner import PlannerEngine as CompatibilityPlanner
from nusantara_ai.skills.blender.planner import PlannerEngine
from nusantara_ai.execution import ExecutionEngine as CompatibilityExecution
from nusantara_ai.skills.blender.execution import ExecutionEngine
from nusantara_ai.verification import VerificationEngine as CompatibilityVerification
from nusantara_ai.skills.blender.verification import VerificationEngine
from nusantara_ai.evidence import validate_answer as compatibility_validate_answer
from nusantara_ai.skills.blender.evidence import validate_answer
from nusantara_ai.docs_sync import sync_official_docs as compatibility_sync
from nusantara_ai.skills.blender.docs_sync import sync_official_docs
from nusantara_ai.retrieval import HybridRetriever as CompatibilityRetriever
from nusantara_ai.skills.blender.retrieval import HybridRetriever
from nusantara_ai.cognitive_core import run_cognitive_evaluation as compatibility_evaluation
from nusantara_ai.skills.blender.cognitive import run_cognitive_evaluation



from api_reference_catalog import API_ENTRIES as compatibility_api_entries
from nusantara_ai.skills.blender.knowledge.api_reference_catalog import API_ENTRIES
from knowledge_brain import KnowledgeBase as CompatibilityKnowledgeBase
from nusantara_ai.skills.blender.knowledge.knowledge_brain import KnowledgeBase
from live_facts import extract_live_facts as compatibility_extract_live_facts
from nusantara_ai.skills.blender.live_facts import extract_live_facts
from scene_facts import fingerprint_scene_facts as compatibility_fingerprint_scene_facts
from nusantara_ai.skills.blender.scene_facts import fingerprint_scene_facts



from project_memory import ProjectMemory as CompatibilityProjectMemory
from nusantara_ai.skills.blender.memory.project import ProjectMemory
from nusantara_ai.memory_ext import MemoryExtensions as CompatibilityMemoryExtensions
from nusantara_ai.skills.blender.memory.extensions import MemoryExtensions
from nusantara_ai.memory_recovery import audit_memory_database as compatibility_audit_memory
from nusantara_ai.skills.blender.memory.recovery import audit_memory_database


class BlenderPackageBoundaryTests(unittest.TestCase):
    def test_legacy_engine_import_resolves_to_relocated_runtime(self):
        self.assertIs(CompatibilityAgentEngine, BlenderAgentEngine)

    def test_legacy_mcp_import_resolves_to_relocated_adapter(self):
        self.assertIs(CompatibilityBlenderMCP, BlenderMCP)

    def test_legacy_intent_router_import_resolves_to_skill_router(self):
        self.assertIs(compatibility_classify_intent, classify_intent)

    def test_legacy_response_guard_import_resolves_to_skill_guard(self):
        self.assertIs(compatibility_guard, strip_unverified_scene_state_claims)


    def test_legacy_api_registry_import_resolves_to_skill(self):
        self.assertIs(CompatibilityRegistry, APISymbolRegistry)

    def test_legacy_planner_import_resolves_to_skill(self):
        self.assertIs(CompatibilityPlanner, PlannerEngine)

    def test_legacy_execution_import_resolves_to_skill(self):
        self.assertIs(CompatibilityExecution, ExecutionEngine)

    def test_legacy_verification_import_resolves_to_skill(self):
        self.assertIs(CompatibilityVerification, VerificationEngine)

    def test_legacy_evidence_import_resolves_to_skill(self):
        self.assertIs(compatibility_validate_answer, validate_answer)

    def test_legacy_docs_sync_import_resolves_to_skill(self):
        self.assertIs(compatibility_sync, sync_official_docs)

    def test_legacy_retrieval_import_resolves_to_skill(self):
        self.assertIs(CompatibilityRetriever, HybridRetriever)

    def test_legacy_cognitive_core_import_resolves_to_skill(self):
        self.assertIs(compatibility_evaluation, run_cognitive_evaluation)


    def test_legacy_api_catalog_import_resolves_to_skill_knowledge(self):
        self.assertIs(compatibility_api_entries, API_ENTRIES)

    def test_legacy_knowledge_base_import_resolves_to_skill_knowledge(self):
        self.assertIs(CompatibilityKnowledgeBase, KnowledgeBase)

    def test_legacy_live_facts_import_resolves_to_blender_skill(self):
        self.assertIs(compatibility_extract_live_facts, extract_live_facts)

    def test_legacy_scene_facts_import_resolves_to_blender_skill(self):
        self.assertIs(compatibility_fingerprint_scene_facts, fingerprint_scene_facts)


    def test_legacy_project_memory_import_resolves_to_skill_store(self):
        self.assertIs(CompatibilityProjectMemory, ProjectMemory)

    def test_legacy_memory_extensions_import_resolves_to_skill_store(self):
        self.assertIs(CompatibilityMemoryExtensions, MemoryExtensions)

    def test_legacy_memory_recovery_import_resolves_to_skill_module(self):
        self.assertIs(compatibility_audit_memory, audit_memory_database)

    def test_legacy_conversation_import_resolves_to_core_store(self):
        self.assertIs(CompatibilityConversationStore, ConversationStateStore)


if __name__ == "__main__":
    unittest.main(verbosity=2)
