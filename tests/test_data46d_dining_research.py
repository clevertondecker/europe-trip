"""DATA46D: city-specific dining leads close only the matching research task."""
import json
import unittest
from collections import Counter
from copy import deepcopy
from unittest.mock import patch
from base_research_expanded_model import load_research
from base_recommendation_model import recommend_bases
from city_research_round2 import dining_references, dining_reference_usable
from rec08_economic_comparison_model import load_economic_sources, project_economics
from recommendation_scope_model import confirm_scope
from tools.audit_rec11_evidence import read
from tools.candidate_coverage_audit import audit_candidates
from trip01_supplemental_discovery import build_exploration_discovery
from ux502_destination_interests_model import empty_interests, set_interest


class Data46dDiningResearchTest(unittest.TestCase):
    def test_integrated_screening_and_economics_delta(self):
        research = load_research(include_candidates=True)
        live = load_economic_sources(research)
        snapshot = deepcopy(live)
        round2 = live["round2"]
        observed = {r["base_id"] for r in round2["dining_references"]}
        admitted = {r["base_id"] for r in round2["dining_references"] if dining_reference_usable(r)}
        pending = {r["base_id"] for r in round2["dining_research"]["pending"]}
        legacy = {r["id"] for r in round2["cities"]}
        expected = {r["base_id"] for r in round2["dining_references"]
                    if r["review_status"] == "supported" or sum(
                        m["evidence"]["dinner_confirmation"] in ("explicit", "general_menu")
                        and bool(m["evidence"]["location_locator"])
                        for m in r.get("direct_dinner_menus", [])) >= 3}
        self.assertEqual(admitted, expected)
        self.assertFalse(observed & pending)
        self.assertEqual(len(legacy), 4)
        self.assertEqual(observed | pending | legacy, set(round2["dining_research"]["scope_ids"]))
        self.assertTrue(observed | pending | legacy <= {c["id"] for c in research["cities"]})
        previous = {**live, "round2": {k:v for k,v in round2.items()
                                      if k not in ("dining_references", "dining_research")}}
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        discovery = build_exploration_discovery()
        wishes = empty_interests()
        for d in ids:
            wishes = set_interest(wishes, d, "must_visit" if d == "paris" else "interested", discovery)
        recommendation = recommend_bases(wishes, confirm_scope(wishes, ids, discovery),
            discovery=discovery, research=research, projection_options={"rec06_overlay": live["rec06"]})
        candidates = {c["base_id"]:c for c in recommendation["candidates"]}
        def audit(sources):
            with patch("tools.candidate_coverage_audit.load_economic_sources", return_value=sources):
                return audit_candidates(candidates, ids, research, must_visit_ids=("paris",))
        before, after = audit(previous), audit(live)
        def tasks(report):
            return {(t["base_id"], t["kind"], t.get("destination_id"))
                    for t in report["minimum_screening"]["research_tasks"]}
        self.assertEqual(tasks(before) - tasks(after),
                         {(b, "city_specific_daily_cost_reference", None) for b in admitted})
        self.assertFalse(tasks(after) - tasks(before))
        self.assertEqual(before["unresolved_pairs"], after["unresolved_pairs"])
        self.assertEqual(before["minimum_screening"]["core_pairs_missing"], after["minimum_screening"]["core_pairs_missing"])
        self.assertFalse(after["selective_deepening_allowed"])
        references = dining_references(round2)
        for a, b in zip(before["bases"], after["bases"]):
            base = a["base_id"]
            self.assertEqual(base, b["base_id"])
            if base not in observed:
                self.assertEqual(a, b)
                continue
            for key in ("rec10_category", "gaps", "comparisons", "observed_logistics_signal"):
                self.assertEqual(a[key], b[key])
            old_e, new_e = a["economics_and_stay"], b["economics_and_stay"]
            self.assertIsNone(old_e["dining_reference"])
            self.assertEqual(new_e["dining_reference"], references[base])
            if base not in admitted:
                self.assertIn((base, "city_specific_daily_cost_reference", None), tasks(after))
            self.assertEqual({k:v for k,v in old_e.items() if k != "dining_reference"},
                             {k:v for k,v in new_e.items() if k != "dining_reference"})
            self.assertIn("dining", new_e["missing_components"])
            self.assertIsNone(new_e["documented_ranges_brl"]["dining"])
            self.assertIsNone(new_e["complete_cost_range_brl"])
        self.assertEqual(live, snapshot)
        def counts(r):
            m = r["minimum_screening"]
            return {**dict(Counter(t["kind"] for t in m["research_tasks"])),
                    "total": len(m["research_tasks"]), "baseline_complete": len(m["baseline_complete_ids"])}
        a,b = counts(before), counts(after)
        self.assertEqual(b["total"], a["total"] - len(admitted))
        self.assertEqual(b.get("city_specific_daily_cost_reference", 0),
                         a.get("city_specific_daily_cost_reference", 0) - len(admitted))
        print("DATA46D_SCREENING_IMPACT", json.dumps({"before":a,"after":b,
              "complete_ids":after["minimum_screening"]["baseline_complete_ids"],
              "removed_tasks":sorted(tasks(before)-tasks(after))}, ensure_ascii=False, sort_keys=True))
