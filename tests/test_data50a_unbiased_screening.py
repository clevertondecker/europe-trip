"""DATA50A: same scope and gates before/after an actual research admission."""
import json
import unittest
from collections import Counter
from copy import deepcopy
from unittest.mock import patch

from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from city_research_round2 import validate_round2
from data26a_housing_evidence_model import load_housing_observations, project_housing_evidence
from rec08_economic_comparison_model import load_economic_sources
from tools.audit_rec12_recommendations import MUST, example_scope
from tools.candidate_coverage_audit import CORE_DESTINATIONS, audit_candidates
from trip01_supplemental_discovery import build_exploration_discovery


def task_keys(report):
    return {(t["base_id"], t["kind"], t.get("destination_id"))
            for t in report["minimum_screening"]["research_tasks"]}


def summarize(report):
    m = report["minimum_screening"]
    return {"base_count": report["base_count"], "scope": report["scope"],
            "core": m["core_destination_ids"], "core_pairs": m["core_pairs_total"],
            "core_pairs_missing": m["core_pairs_missing"],
            "complete_ids": m["baseline_complete_ids"],
            "pending_ids": m["baseline_pending_ids"],
            "tasks": dict(Counter(t["kind"] for t in m["research_tasks"])),
            "task_count": len(m["research_tasks"]),
            "categories": dict(Counter(r["rec10_category"] for r in report["bases"])),
            "rows": [{"base_id": r["base_id"],
                      "category": r["rec10_category"],
                      "core_missing": r["minimum_screening"]["missing_core_destination_ids"],
                      "missing_dimensions": r["minimum_screening"]["missing_reference_dimensions"],
                      "mandatory_missing": r["must_pending_ids"],
                      "proximity_bounds": r["sensitivity"]["proximity_scope_bounds"],
                      "documented_long_majority": r["sensitivity"]["known_long_majority_even_if_all_gaps_short"]}
                     for r in report["bases"]]}


class Data50aScreeningTest(unittest.TestCase):
    def test_same_public_scope_and_real_research_impact(self):
        discovery = build_exploration_discovery()
        interests, scope = example_scope(discovery)
        research = load_research(include_candidates=True)
        sources = load_economic_sources(research)
        original = deepcopy(sources)
        before_round2 = deepcopy(sources["round2"])
        before_round2["coworking_references"] = [
            x for x in before_round2["coworking_references"]
            if x["base_id"] not in {"rennes", "annecy", "baden_baden"}]
        validate_round2(before_round2)
        validate_round2(sources["round2"])
        live = recommend_bases(interests, scope, discovery=discovery, research=research,
                               projection_options={"rec06_overlay": sources["rec06"]})
        candidates = {r["base_id"]: r for r in live["candidates"]}
        ids = [d["id"] for d in live["destinations"]]
        def run(snapshot):
            with patch("tools.candidate_coverage_audit.load_economic_sources", return_value=snapshot):
                return audit_candidates(candidates, ids, research, must_visit_ids=MUST)
        housing = load_housing_observations(research=research)
        before_housing = deepcopy(housing)
        before_housing["monthly_offers"] = [
            x for x in before_housing["monthly_offers"]
            if (x["platform"], x["listing_id"]) != ("morningcroissant", "44130")]
        previous_monthly = project_housing_evidence(before_housing, research=research)["monthly_offers"]
        current_monthly = sources["monthly_housing"]
        self.assertEqual(current_monthly["qualified"] - previous_monthly["qualified"], 1)
        self.assertEqual(current_monthly["qualified_covered"] - previous_monthly["qualified_covered"], 1)
        self.assertEqual(current_monthly["complete_quotes_from_monthly_offers"], 0)
        before = run({**sources, "round2": before_round2, "monthly_housing": previous_monthly})
        after = run(sources)
        self.assertEqual(len(candidates), 34)
        self.assertEqual(len(ids), 13)
        self.assertEqual(set(after["minimum_screening"]["core_destination_ids"]),
                         set(CORE_DESTINATIONS) | set(MUST))
        self.assertEqual(set(r["base_id"] for r in after["bases"]), set(candidates))
        self.assertEqual(after["unresolved_pairs"], before["unresolved_pairs"])
        self.assertEqual(after["economic_basket"], before["economic_basket"])
        self.assertEqual(task_keys(before) - task_keys(after),
                         {("rennes", "remote_work_context", None),
                          ("annecy", "remote_work_context", None),
                          ("baden_baden", "remote_work_context", None),
                          ("le_mans", "housing_price_reference", None)})
        self.assertFalse(task_keys(after) - task_keys(before))
        for report in (before, after):
            m = report["minimum_screening"]
            self.assertEqual(set(m["baseline_complete_ids"]) | set(m["baseline_pending_ids"]),
                             set(candidates))
            self.assertFalse(set(m["baseline_complete_ids"]) & set(m["baseline_pending_ids"]))
            self.assertFalse(report["global_ranking"])
            self.assertFalse(report["finalists_selected"])
            self.assertFalse(report["official_plan_modified"])
            self.assertFalse(any(r["excluded"] for r in report["bases"]))
            self.assertEqual(sum(len(r["minimum_screening"]["missing_core_destination_ids"])
                                 for r in report["bases"]), m["core_pairs_missing"])
            for r in report["bases"]:
                self.assertTrue(set(r["must_pending_ids"]) <=
                                set(r["minimum_screening"]["missing_core_destination_ids"]))
                self.assertFalse(r["economics_and_stay"]["two_person_remote_work_verified"])
                self.assertFalse(r["economics_and_stay"]["booking_confirmed"])
        for old, new in zip(before["bases"], after["bases"]):
            self.assertEqual(old["base_id"], new["base_id"])
            for key in ("rec10_category", "assessed", "gaps", "sensitivity"):
                self.assertEqual(old[key], new[key])
            for key in ("documented_ranges_brl", "complete_cost_range_brl",
                        "work_ready_expense_range_brl"):
                self.assertEqual(old["economics_and_stay"][key], new["economics_and_stay"][key])
        self.assertEqual(sources, original)
        print("DATA50A_SCREENING", json.dumps({"before": summarize(before),
            "after": summarize(after), "removed": sorted(task_keys(before)-task_keys(after))},
            ensure_ascii=False, sort_keys=True))
