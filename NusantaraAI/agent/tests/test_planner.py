import unittest

from nusantara_ai.planner import PlanValidationError, validate_plan


def base_plan():
    return {
        "title": "Road plan",
        "summary": "Create a short access road strip.",
        "assumptions": ["Coordinates are in meters."],
        "operations": [
            {"step_id": "road", "op": "create_road_strip", "name": "AI_Road", "depends_on": [],
             "args": {"points": [[0, 0, 0], [10, 0, 0]], "width": 3.5, "thickness": 0.15}},
        ],
        "verification": ["Object exists", "Dimensions are positive"],
    }


class PlannerTests(unittest.TestCase):
    def test_valid_road_plan_is_normalized_and_create_only(self):
        plan = validate_plan(base_plan(), existing_object_names={"Camera"})
        self.assertEqual(plan["operations"][0]["op"], "create_road_strip")
        self.assertFalse(plan["safety"]["delete_allowed"])
        self.assertTrue(plan["safety"]["requires_explicit_approval"])

    def test_reject_existing_object_name(self):
        raw = base_plan()
        raw["operations"][0]["name"] = "Camera"
        with self.assertRaises(PlanValidationError):
            validate_plan(raw, existing_object_names={"Camera"})

    def test_reject_unknown_operation(self):
        raw = base_plan()
        raw["operations"][0]["op"] = "delete_object"
        with self.assertRaises(PlanValidationError):
            validate_plan(raw)

    def test_reject_unknown_operation_argument(self):
        raw = base_plan()
        raw["operations"][0]["args"]["bevel"] = 2
        with self.assertRaises(PlanValidationError):
            validate_plan(raw)

    def test_reject_invalid_dimension_and_nan(self):
        raw = base_plan()
        raw["operations"][0]["args"]["width"] = float("nan")
        with self.assertRaises(PlanValidationError):
            validate_plan(raw)

    def test_reject_dependency_that_occurs_after_dependent_step(self):
        raw = base_plan()
        raw["operations"] = [
            {"step_id": "second", "op": "create_box", "name": "Second", "depends_on": ["first"],
             "args": {"dimensions": [1, 1, 1]}},
            {"step_id": "first", "op": "create_box", "name": "First", "depends_on": [],
             "args": {"dimensions": [1, 1, 1]}},
        ]
        with self.assertRaises(PlanValidationError):
            validate_plan(raw)

    def test_reject_repeated_consecutive_road_points(self):
        raw = base_plan()
        raw["operations"][0]["args"]["points"] = [[0, 0, 0], [0, 0, 1]]
        with self.assertRaises(PlanValidationError):
            validate_plan(raw)

    def test_reject_dependency_cycle(self):
        raw = base_plan()
        raw["operations"] = [
            {"step_id": "a", "op": "create_box", "name": "A", "depends_on": ["b"], "args": {"dimensions": [1, 1, 1]}},
            {"step_id": "b", "op": "create_box", "name": "B", "depends_on": ["a"], "args": {"dimensions": [1, 1, 1]}},
        ]
        with self.assertRaises(PlanValidationError):
            validate_plan(raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
