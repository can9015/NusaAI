import unittest

from nusantara_ai.cognitive_core import audit_plan, modeling_capabilities_report, run_cognitive_evaluation


def valid_plan():
    return {
        "safety": {
            "requires_explicit_approval": True,
            "existing_objects_mutable": False,
            "delete_allowed": False,
        },
        "operations": [{
            "step_id": "box",
            "op": "create_box",
            "name": "AI_Box",
            "args": {
                "dimensions": [1, 2, 3],
                "location": [0, 0, 0],
                "collection": "NUSANTARA_AI_GENERATED",
            },
        }],
        "assumptions": [],
        "verification": ["Check dimensions"],
    }


class CognitiveCoreTests(unittest.TestCase):
    def test_valid_create_only_plan_passes_critic(self):
        self.assertTrue(audit_plan(valid_plan())["passed"])

    def test_critic_rejects_missing_verification(self):
        plan = valid_plan()
        plan["verification"] = []
        self.assertFalse(audit_plan(plan)["passed"])

    def test_critic_rejects_mutating_existing_objects(self):
        plan = valid_plan()
        plan["safety"]["existing_objects_mutable"] = True
        self.assertFalse(audit_plan(plan)["passed"])

    def test_critic_rejects_unknown_operation(self):
        plan = valid_plan()
        plan["operations"][0]["op"] = "delete_object"
        self.assertFalse(audit_plan(plan)["passed"])

    def test_capabilities_do_not_claim_unsupported_modeling(self):
        report = modeling_capabilities_report()
        supported = {item["operation"] for item in report["supported_operations"]}
        self.assertEqual(supported, {"create_box", "create_road_strip"})
        self.assertIn("complete houses and architectural buildings", report["not_yet_executable"])

    def test_offline_evaluation_passes_and_reports_runtime_gaps(self):
        report = run_cognitive_evaluation()
        self.assertTrue(report["offline_suite_passed"], report["checks"])
        self.assertFalse(report["ready_for_ui"])
        self.assertEqual(len(report["readiness_by_phase"]), 7)
        self.assertTrue(report["readiness_blockers"])
        self.assertEqual(report["failed"], 0)
        self.assertGreaterEqual(report["total"], 15)
        self.assertTrue(report["not_run"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
