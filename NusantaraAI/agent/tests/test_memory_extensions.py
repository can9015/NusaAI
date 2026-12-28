import tempfile
import unittest
from pathlib import Path

from project_memory import ProjectMemory
from nusantara_ai.memory_ext import MemoryExtensions


class MemoryExtensionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "memory.sqlite3"
        self.memory = ProjectMemory(self.db)
        self.memory.ensure_project("p1", "Project One")
        self.ext = MemoryExtensions(self.db)

    def tearDown(self):
        self.temp.cleanup()

    def test_dependencies_and_graph(self):
        a = self.memory.add_task("p1", title="A")
        b = self.memory.add_task("p1", title="B")
        c = self.memory.add_task("p1", title="C")
        self.ext.set_dependencies("p1", b, [a])
        self.ext.set_dependencies("p1", c, [b])
        graph = {row["task_id"]: row for row in self.ext.get_task_graph("p1")}
        self.assertEqual(graph[b]["depends_on"], [a])
        self.assertEqual(graph[c]["depends_on"], [b])
        with self.assertRaises(ValueError):
            self.ext.set_dependencies("p1", a, [c])

    def test_checkpoint_roundtrip(self):
        task = self.memory.add_task("p1", title="Build road")
        checkpoint = self.ext.add_checkpoint("p1", task, "before", {"objects": ["Cube"]}, "fingerprint")
        rows = self.ext.list_checkpoints("p1", task)
        self.assertEqual(rows[0]["checkpoint_id"], checkpoint)
        self.assertEqual(rows[0]["state"], {"objects": ["Cube"]})

    def test_plan_execution_lifecycle_and_failed_plan_lock(self):
        task = self.memory.add_task("p1", title="Build")
        plan = {"plan_id": "plan_test", "safety": {"requires_explicit_approval": True}}
        plan_id = self.ext.save_plan("p1", "Build", plan, task_id=task)
        with self.assertRaises(ValueError):
            self.ext.start_execution("p1", plan_id)
        self.ext.set_plan_status("p1", plan_id, "approved")
        run_id = self.ext.start_execution("p1", plan_id, "before")
        self.ext.finish_execution("p1", run_id, "needs_review", {"partial": True}, "after")
        record = self.ext.get_plan("p1", plan_id)
        self.assertEqual(record["status"], "failed")
        self.assertEqual(self.ext.list_execution_runs("p1")[0]["status"], "needs_review")

    def test_list_plans_and_checkpoints(self):
        task = self.memory.add_task("p1", title="Build")
        plan_id = self.ext.save_plan("p1", "Build", {"plan_id": "plan_list"}, task_id=task)
        self.assertEqual(self.ext.list_plans("p1")[0]["plan_id"], plan_id)
        self.ext.add_checkpoint("p1", task, "cp", {"x": 1})
        self.assertEqual(len(self.ext.list_checkpoints_for_project("p1")), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
