import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import models_gate  # noqa: E402


class ModelsGateTest(unittest.TestCase):
    def test_reports_missing_models(self):
        with mock.patch.object(models_gate, "installed", return_value={"bge-m3:latest"}):
            state = models_gate.status()
        self.assertEqual(state["missing"], 1)
        self.assertEqual([m["installed"] for m in state["models"]], [False, True])


if __name__ == "__main__":
    unittest.main()
