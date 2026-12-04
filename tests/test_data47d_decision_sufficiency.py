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

    def test_priority_does_not_override_baseline_gate(self):
        source = sample_report()
        b = source["bases"][0]
        b["sensitivity"]["could_change_recommended_proximity_or_coverage"] = True
        source["minimum_screening"]["research_tasks"].append({
            "base_id": "b", "kind": "core_route", "destination_id": "bern", "must_visit": False})
        result = project_decision_sufficiency(source)
        tasks = result["research_queue"]
        bern = next(t for t in tasks if t["destination_id"] == "bern")
        self.assertEqual(bern["priority"], "P1")
        self.assertEqual(bern["priority_reason"], "collective_qualification_bound")
        self.assertTrue(bern["required_for_uniform_baseline"])
        wengen = next(t for t in tasks if t["destination_id"] == "wengen")
        self.assertEqual(wengen["priority"], "P1")
        self.assertFalse(wengen["available_for_current_research"])
        self.assertTrue(all(t["priority"] == "P4" and not t["available_for_current_research"]
                            for t in tasks if t["phase"] == "operational_confirmation"))
        self.assertTrue(all(t["purpose"] == "operational_confirmation"
                            for t in tasks if t["priority"] == "P4"))
        self.assertEqual(sum(result["task_counts_by_priority"].values()), len(tasks))
        self.assertEqual(sum(result["task_counts_by_purpose"].values()), len(tasks))

    def test_grouping_is_lossless_and_reuses_only_explicit_sources(self):
        source = sample_report()
        url = "https://example.org/listing/1"
        for city in source["bases"]:
            economic = city["economics_and_stay"]
            economic["housing_price_reference_examples"] = [{"source_url": url}]
            economic["missing_components"].append("housing")
            economic["documented_ranges_brl"]["housing"] = None
        # Add a second unresolved pair for the same destination in a different city.
        a = source["bases"][1]
        a["gaps"] = [{"destination_id": "paris", "must_visit": True, "outcome": "unknown"}]
        a["minimum_screening"]["ready_for_deeper_comparison"] = False
        source["minimum_screening"]["research_tasks"].append({
            "base_id": "a", "kind": "core_route", "destination_id": "paris", "must_visit": True})
        result = project_decision_sufficiency(source)
        def key(t):
            return tuple(t[k] for k in ("base_id", "kind", "destination_id", "component"))
        queue = result["research_queue"]
        members = [key(t) for group in result["research_groups"] for t in group["tasks"]]
        self.assertCountEqual(members, [key(t) for t in queue])
        paris = next(g for g in result["research_groups"] if g["topic_id"] == "paris")
        self.assertEqual(paris["base_ids"], ["a", "b"])
        self.assertEqual(paris["task_count"], 2)
        sources = result["shared_source_groups"]
        self.assertTrue(sources)
        self.assertTrue(all(g["source_url"] == url for g in sources))
        for g in sources:
            self.assertTrue(all(t["phase"] == g["phase"] and t["priority"] == g["priority"]
                                for t in queue if key(t) in {key(x) for x in g["tasks"]}))
        self.assertTrue(all(not g["available_for_current_research"] for g in sources))

    def test_cost_priorities_are_not_financial_estimates(self):
        source = sample_report()
        e = source["bases"][0]["economics_and_stay"]
        e["missing_components"] = ["housing", "intercity", "groceries", "dining",
                                   "urban_transport", "last_mile", "extra_hotel", "attractions"]
        e["documented_ranges_brl"] = {k: None for k in e["missing_components"]}
        result = project_decision_sufficiency(source)
        costs = {t["component"]: t for t in result["research_queue"]
                 if t["base_id"] == "b" and t["kind"] == "cost_component"}
        self.assertEqual({k for k, t in costs.items() if t["priority"] == "P1"},
                         {"housing", "intercity"})
        self.assertEqual({k for k, t in costs.items() if t["priority"] == "P2"},
                         {"groceries", "dining"})
        self.assertEqual({k for k, t in costs.items() if t["priority"] == "P3"},
                         {"urban_transport", "last_mile", "extra_hotel", "attractions"})
        self.assertTrue(all(not t["available_for_current_research"] for t in costs.values()))
        self.assertIsNone(result["cities"][1]["complete_cost_range_brl"])
