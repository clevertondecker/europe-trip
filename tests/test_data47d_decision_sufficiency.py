import unittest
from copy import deepcopy

from data47d_decision_sufficiency_model import project_decision_sufficiency
from tools.candidate_coverage_audit import full_window_record_status


def sample_report(*, ready=False):
    def row(base):
        return {
            "base_id": base,
            "previously_preferred": False,
            "minimum_screening": {"ready_for_deeper_comparison": ready or base == "a"},
            "observed_logistics_signal": "documented_logistics_disadvantage" if base == "b" else "indeterminate",
            "sensitivity": {"could_change_recommended_proximity_or_coverage": base == "a"},
            "gaps": [] if base == "a" else [
                {"destination_id": "paris", "must_visit": True, "outcome": "disputed"},
                {"destination_id": "bern", "must_visit": False, "outcome": "unknown"},
            ],
            "economics_and_stay": {
                "missing_components": ["housing", "intercity", "groceries", "extra_hotel"],
                "documented_ranges_brl": {"housing": None, "groceries": None},
                "complete_cost_range_brl": None,
                "work_ready_expense_range_brl": None,
                "two_person_remote_work_verified": False,
                "booking_confirmed": False,
                "decision_research_context": {
                    "unresolved_nonlocal_visit_ids": ["bern"],
                    "full_window_record_status": {"groceries": "input_not_configured",
                                                  "extra_hotel": "input_not_configured"},
                },
            },
        }
    baseline = [] if ready else [
        {"base_id": "b", "kind": "core_route", "destination_id": "paris"},
        {"base_id": "b", "kind": "housing_price_reference"},
        {"base_id": "b", "kind": "remote_work_context"},
    ]
    rows = [row("b"), row("a")]
    if ready:
        rows[0]["gaps"] = [{"destination_id": "bern", "must_visit": False, "outcome": "unknown"}]
    return {"bases": rows, "selective_deepening_allowed": ready,
            "minimum_screening": {"research_tasks": baseline}}


class DecisionSufficiencyTests(unittest.TestCase):
    def test_incomplete_baseline_and_grouped_stay(self):
        report = sample_report()
        before = deepcopy(report)
        result = project_decision_sufficiency(report)
        self.assertEqual(report, before)
        self.assertEqual(result["gap_counts"], {
            "research_now": 5, "deferred_research": 3,
            "data_input_blocked": 4, "scenario_only_blocked": 2, "future_confirmation": 4,
        })
        batches = result["research_batches"]
        self.assertEqual(len(batches), 3)
        stay = next(b for b in batches if b["kind"] == "stay" and b["topic_id"] == "b")
        self.assertEqual(stay["topic_id"], "b")
        self.assertEqual({i["kind"] for i in stay["items"]},
                         {"housing_price_reference", "remote_work_context"})
        route = next(b for b in batches if b["kind"] == "route")
        self.assertEqual(route["topic_id"], "paris")
        self.assertEqual(route["priority"], "P1")
        self.assertEqual(route["action"], "resolve_conflict")
        exploratory = [i for b in batches for i in b["items"] if not i["baseline"]]
        self.assertEqual({i["base_id"] for i in exploratory}, {"a"})
        self.assertEqual({i["kind"] for i in exploratory},
                         {"cost_component", "work_ready_housing_cost"})
        self.assertTrue(all(any(i["baseline"] for i in b["items"]) for b in batches[:2]))
        self.assertFalse(any(i["baseline"] for i in batches[-1]["items"]))
        # A disadvantaged city is not excluded; the other city is not promoted.
        self.assertEqual(report["bases"][0]["observed_logistics_signal"],
                         "documented_logistics_disadvantage")
        self.assertIsNone(report["bases"][0]["economics_and_stay"]["complete_cost_range_brl"])

    def test_shared_blockers_overlap_but_count_each_gap_once(self):
        result = project_decision_sufficiency(sample_report(ready=True))
        self.assertEqual(result["gap_counts"], {
            "research_now": 5, "deferred_research": 0,
            "data_input_blocked": 4, "scenario_only_blocked": 2, "future_confirmation": 4,
        })
        blockers = {b["reason"]: b["affected_components_by_base"] for b in result["shared_blockers"]}
        self.assertEqual(blockers["full_window_producer_not_configured"],
                         {"a": ["extra_hotel", "groceries"], "b": ["extra_hotel", "groceries"]})
        self.assertEqual(result["visit_scenario_affected_components"],
                         {"a": ["extra_hotel", "intercity"], "b": ["extra_hotel", "intercity"]})
        for batch in result["research_batches"]:
            if batch["kind"] == "stay":
                self.assertEqual({i["kind"] for i in batch["items"]},
                                 {"cost_component", "work_ready_housing_cost"})
            self.assertFalse(any(i.get("component") in ("groceries", "intercity", "extra_hotel")
                                 for i in batch["items"]))

    def test_traceable_leads_and_pair_specific_actions(self):
        report = sample_report()
        e = report["bases"][0]["economics_and_stay"]
        e["decision_research_context"].update({
            "housing_leads": [{"source_url": "https://example.org/housing",
                               "origin": "historical_offer", "status": "historical"}],
            "route_leads": {"paris": [{"source_url": "https://example.org/paris",
                                     "origin": "historical_source_url", "status": "disputed"}]},
        })
        e["remote_work_negative_or_unresolved"] = [{"source_url": "https://example.org/negative"}]
        result = project_decision_sufficiency(report)
        stay = next(b for b in result["research_batches"]
                    if b["kind"] == "stay" and b["topic_id"] == "b")
        self.assertEqual({x["status"] for x in stay["sources_by_base"]["b"]},
                         {"historical", "negative_or_unresolved"})
        route = next(b for b in result["research_batches"] if b["kind"] == "route")
        self.assertEqual([x["source_url"] for x in route["sources_by_base"]["b"]],
                         ["https://example.org/paris"])

    def test_deterministic_and_gate_unchanged(self):
        report = sample_report()
        first = project_decision_sufficiency(report)
        report["bases"].reverse()
        report["minimum_screening"]["research_tasks"].reverse()
        self.assertEqual(first, project_decision_sufficiency(report))
        report["selective_deepening_allowed"] = True
        with self.assertRaises(ValueError):
            project_decision_sufficiency(report)

    def test_supplied_record_scope_does_not_imply_producer(self):
        basket = {"nights": 59, "travelers": 2}
        matching = {"base_id": "a", "component": "groceries", "basket": basket}
        cases = [
            ({}, "input_not_configured"),
            ({"full_window_components": []}, "no_records"),
            ({"full_window_components": [{**matching, "component": "dining"}]}, "component_without_records"),
            ({"full_window_components": [{**matching, "base_id": "b"}]}, "city_without_records"),
            ({"full_window_components": [{**matching, "basket": {"nights": 30, "travelers": 2}}]},
             "basket_incompatible"),
            ({"full_window_components": [matching]}, "matching_record"),
        ]
        for sources, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(full_window_record_status(sources, "a", "groceries", basket), expected)

    def test_record_status_is_not_an_executable_research_job(self):
        report = sample_report(ready=True)
        statuses = {"a": "city_without_records", "b": "basket_incompatible"}
        for row in report["bases"]:
            row["economics_and_stay"]["decision_research_context"]["full_window_record_status"]["groceries"] = statuses[row["base_id"]]
        result = project_decision_sufficiency(report)
        blockers = {b["reason"]: b["affected_components_by_base"] for b in result["shared_blockers"]}
        self.assertEqual(blockers["full_window_city_without_records"], {"a": ["groceries"]})
        self.assertEqual(blockers["full_window_basket_incompatible"], {"b": ["groceries"]})
        self.assertEqual(result["gap_counts"]["data_input_blocked"], 4)
        self.assertEqual(result["gap_counts"]["scenario_only_blocked"], 2)

    def test_missing_producer_contract_is_not_silently_classified(self):
        report = sample_report()
        del report["bases"][0]["economics_and_stay"]["decision_research_context"]["full_window_record_status"]
        with self.assertRaises(KeyError):
            project_decision_sufficiency(report)

    def test_collective_route_sensitivity_is_not_individual_priority(self):
        report = sample_report()
        report["bases"][0]["sensitivity"]["could_change_recommended_proximity_or_coverage"] = True
        result = project_decision_sufficiency(report)
        route = next(b for b in result["research_batches"] if b["topic_id"] == "bern")
        self.assertEqual(route["priority"], "P3")
        self.assertFalse(route["items"][0]["baseline"])
        self.assertEqual(result["gap_counts"]["research_now"], 6)
        self.assertFalse(report["selective_deepening_allowed"])

    def test_positive_logistics_allows_stay_exploration_not_finalist_selection(self):
        report = sample_report()
        report["bases"][0]["observed_logistics_signal"] = "potentially_competitive"
        before = deepcopy(report)
        result = project_decision_sufficiency(report)
        stay = next(b for b in result["research_batches"] if b["topic_id"] == "b")
        self.assertEqual(len(stay["items"]), 4)
        self.assertEqual(sum(i["baseline"] for i in stay["items"]), 2)
        self.assertEqual(result["gap_counts"]["research_now"], 7)
        self.assertFalse(any(b["topic_id"] == "bern" for b in result["research_batches"]))
        self.assertEqual(report, before)

    def test_explicit_preference_allows_exploration_but_not_blocked_costs(self):
        report = sample_report()
        report["bases"][0]["previously_preferred"] = True
        result = project_decision_sufficiency(report)
        self.assertEqual(result["gap_counts"], {
            "research_now": 8, "deferred_research": 0,
            "data_input_blocked": 4, "scenario_only_blocked": 2, "future_confirmation": 4,
        })
        self.assertFalse(report["selective_deepening_allowed"])
        self.assertTrue(any(b["topic_id"] == "bern" for b in result["research_batches"]))

    def test_required_route_exploration_does_not_depend_on_city_signal(self):
        report = sample_report()
        report["bases"][0]["gaps"][1]["must_visit"] = True
        result = project_decision_sufficiency(report)
        route = next(b for b in result["research_batches"] if b["topic_id"] == "bern")
        self.assertEqual(route["priority"], "P1")
        self.assertEqual(result["gap_counts"]["research_now"], 6)
