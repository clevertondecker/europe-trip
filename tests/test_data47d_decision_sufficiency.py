import unittest
from copy import deepcopy

from data47d_decision_sufficiency_model import project_decision_sufficiency


def sample_report():
    def row(base, ready, disadvantage=False):
        return {
            "base_id": base, "name": base,
            "minimum_screening": {"ready_for_deeper_comparison": ready},
            "rec10_category": "insufficient_evidence",
            "editorial_signal": "indeterminate",
            "observed_logistics_signal": ("documented_logistics_disadvantage"
                                          if disadvantage else "indeterminate"),
            "sensitivity": {"could_change_recommended_proximity_or_coverage": not disadvantage},
            "must_pending_ids": [] if ready else ["paris"],
            "gaps": [] if ready else [
                {"destination_id": "paris", "must_visit": True, "outcome": "unknown"},
                {"destination_id": "bern", "must_visit": False, "outcome": "unknown"},
                {"destination_id": "wengen", "must_visit": True, "outcome": "unknown"}],
            "economics_and_stay": {
                "documented_ranges_brl": {"housing": [1000, 1500], "groceries": None},
                "complete_cost_range_brl": None,
                "work_ready_expense_range_brl": None,
                "missing_components": ["groceries"],
                "housing_price_reference_count": 1,
                "remote_work_context_available": ready,
                "two_person_remote_work_verified": False,
                "booking_confirmed": False,
            },
        }
    return {
        "scope": ["paris", "bern", "wengen"], "base_count": 2,
        "selective_deepening_allowed": False,
        "research_phase": "uniform_baseline_research",
        "minimum_screening": {"research_tasks": [
            {"base_id": "b", "kind": "core_route", "destination_id": "paris", "must_visit": True},
            {"base_id": "b", "kind": "remote_work_context"},
        ]},
        "economic_basket": {"nights": 59, "travelers": 2},
        "bases": [row("b", False, True), row("a", True)],
    }


class DecisionSufficiencyTests(unittest.TestCase):
    def test_preserves_baseline_and_does_not_exclude_disadvantaged_city(self):
        source = sample_report()
        original = deepcopy(source)
        result = project_decision_sufficiency(source)
        self.assertEqual(source, original)
        self.assertEqual([r["base_id"] for r in result["cities"]], ["a", "b"])
        self.assertEqual(result["cities"][1]["observed_logistics_signal"],
                         "documented_logistics_disadvantage")
        self.assertEqual([t["evidence"] for t in result["research_queue"]
                          if t["phase"] == "baseline"],
                         source["minimum_screening"]["research_tasks"])
        self.assertFalse(result["global_ranking"])
        self.assertFalse(result["finalists_selected"])
        self.assertFalse(result["official_plan_modified"])
        for task in result["research_queue"]:
            self.assertEqual(task["available_for_current_research"], task["phase"] == "baseline")
        routes = [t for t in result["research_queue"] if t["destination_id"]]
        self.assertEqual(len(routes), 3)
        self.assertEqual(next(t for t in routes if t["destination_id"] == "wengen")["reason"],
                         "mandatory_destination")

    def test_documentary_housing_is_not_operational_or_complete(self):
        result = project_decision_sufficiency(sample_report())
        city = result["cities"][0]
        self.assertEqual(city["documented_ranges_brl"]["housing"], [1000, 1500])
        self.assertIsNone(city["documented_ranges_brl"]["groceries"])
        self.assertIsNone(city["complete_cost_range_brl"])
        self.assertIsNone(city["work_ready_expense_range_brl"])
        self.assertTrue(city["remote_work_context_available"])
        self.assertFalse(city["two_person_remote_work_verified"])
        self.assertFalse(city["booking_confirmed"])
        self.assertTrue({"verify_booking", "verify_remote_work", "work_ready_housing_cost"}
                        <= {t["kind"] for t in result["research_queue"]})

    def test_gate_and_deterministic_queue(self):
        source = sample_report()
        initial = project_decision_sufficiency(source)
        source["bases"].reverse()
        source["scope"].reverse()
        source["minimum_screening"]["research_tasks"].reverse()
        self.assertEqual(initial, project_decision_sufficiency(source))
        source["selective_deepening_allowed"] = True
        with self.assertRaises(ValueError):
            project_decision_sufficiency(source)
        source["research_phase"] = "deeper_comparison"
        source["minimum_screening"]["research_tasks"] = []
        for city in source["bases"]:
            city["minimum_screening"]["ready_for_deeper_comparison"] = True
        result = project_decision_sufficiency(source)
        self.assertTrue(result["selective_deepening_allowed"])
        for task in result["research_queue"]:
            self.assertEqual(task["available_for_current_research"],
                             task["phase"] == "deeper_comparison")
        self.assertFalse(result["finalists_selected"])

    def test_rejects_duplicate_route_or_outside_scope(self):
        source = sample_report()
        source["bases"][0]["gaps"].append(source["bases"][0]["gaps"][0])
        with self.assertRaises(ValueError):
            project_decision_sufficiency(source)
        source = sample_report()
        source["minimum_screening"]["research_tasks"][0]["destination_id"] = "outside"
        with self.assertRaises(ValueError):
            project_decision_sufficiency(source)
