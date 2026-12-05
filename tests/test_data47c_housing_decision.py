"""DATA47C: integrate monthly evidence without inventing full stay prices."""
import json
import unittest
from collections import Counter
from copy import deepcopy
from unittest.mock import patch

from base_research_expanded_model import load_research
from base_recommendation_model import recommend_bases
from city_research_round2 import load_round2, validate_round2, coworking_references
from data26a_housing_evidence_model import project_housing_evidence
from housing_finance_model import monthly_reference_terms, monthly_group_applicable_count
from ux132c2_living_coverage_model import build_living_view
from ux133a_coverage_model import base_rows
from rec08_economic_comparison_model import housing_window, load_economic_sources, project_economics
from recommendation_scope_model import confirm_scope
from tools.audit_rec11_evidence import read
from tools.candidate_coverage_audit import (audit_candidates, candidate_report,
                                             decision_research_context, stay_reference_context)
from data47d_decision_sufficiency_model import project_decision_sufficiency
from trip01_supplemental_discovery import build_exploration_discovery
from ux502_destination_interests_model import empty_interests, set_interest


def record(ident="991001", maximum=2, state="qualified"):
    return {"source_url": f"https://www.morningcroissant.fr/appartement/test-{ident}",
            "listing_id": ident, "advertised_monthly": 900, "checked_at": "2026-12-03",
            "min_stay_months": 1, "max_stay_months": maximum, "evidence_state": state,
            "utilities": {"internet": True}, "available_on_dates": None,
            "internet_verified": None, "workspace_verified": None}


def context(*records, rec06=()):
    window = housing_window()
    return {"housing": {"rec06_listings": list(rec06), "historical_offers": [],
                        "same_window_observations": [],
                        "monthly_references": [{**r, "stay_terms": monthly_reference_terms(r, window)}
                                               for r in records]}}


def assert_data47d_catalogue(self, after):
    """Validate the new summary against the existing full catalogue audit."""
    diagnostic = after["decision_sufficiency"]
    rows = after["bases"]
    baseline = after["minimum_screening"]["research_tasks"]
    batches = diagnostic["research_batches"]
    items = [item for batch in batches for item in batch["items"]]
    expected = [(t["base_id"], t["kind"], t.get("destination_id")) for t in baseline]
    actual = [(i["base_id"], "core_route" if "destination_id" in i else i["kind"],
               i.get("destination_id")) for i in items if i["baseline"]]
    self.assertCountEqual(actual, expected)
    counts = diagnostic["gap_counts"]
    total = sum(len(r["gaps"]) for r in rows)
    total += sum(t["kind"] != "core_route" for t in baseline)
    total += sum(len(r["economics_and_stay"]["missing_components"]) +
                 int(r["economics_and_stay"]["work_ready_expense_range_brl"] is None) +
                 int(not r["economics_and_stay"]["two_person_remote_work_verified"]) +
                 int(not r["economics_and_stay"]["booking_confirmed"]) for r in rows)
    self.assertEqual(sum(counts.values()), total)
    self.assertEqual(counts["research_now"], len(items))
    # Check the exploration contract against canonical rows, not a second
    # artificial catalogue. Baseline remains conserved even when gate is false.
    core = set(after["minimum_screening"]["core_destination_ids"])
    expected_exploration = []
    for row in rows:
        base = row["base_id"]
        ready = row["minimum_screening"]["ready_for_deeper_comparison"]
        preferred = row["previously_preferred"]
        sensitive = row["sensitivity"]["could_change_recommended_proximity_or_coverage"]
        positive = row["observed_logistics_signal"] in (
            "competitive_logistics", "potentially_competitive")
        economic = row["economics_and_stay"]
        for gap in row["gaps"]:
            if gap["destination_id"] not in core and (ready or preferred or sensitive or gap["must_visit"]):
                expected_exploration.append((base, "route", gap["destination_id"]))
        if ready or preferred or positive:
            if "housing" in economic["missing_components"]:
                expected_exploration.append((base, "cost_component", "housing"))
            if ("intercity" in economic["missing_components"]
                    and not economic["decision_research_context"]["unresolved_nonlocal_visit_ids"]):
                expected_exploration.append((base, "cost_component", "intercity"))
            if economic["work_ready_expense_range_brl"] is None:
                expected_exploration.append((base, "work_ready_housing_cost", None))
    exploratory = [i for i in items if not i["baseline"]]
    actual_exploration = [(i["base_id"], "route" if "destination_id" in i else i["kind"],
                           i.get("destination_id", i.get("component"))) for i in exploratory]
    self.assertCountEqual(actual_exploration, expected_exploration)
    self.assertTrue(all(not r["excluded"] for r in rows))
    if not after["selective_deepening_allowed"]:
        self.assertFalse(after["minimum_screening"]["all_candidates_screened"])
    blocked = {(base, component) for group in diagnostic["shared_blockers"]
               for base, components in group["affected_components_by_base"].items()
               for component in components}
    scenario = {(base, component)
                for base, components in diagnostic["visit_scenario_affected_components"].items()
                for component in components}
    self.assertEqual(counts["data_input_blocked"], len(blocked))
    self.assertEqual(counts["scenario_only_blocked"], len(scenario - blocked))
    self.assertTrue(blocked <= {(r["base_id"], k) for r in rows
                                for k in r["economics_and_stay"]["missing_components"]})
    self.assertTrue(scenario <= {(r["base_id"], k) for r in rows
                                  for k in r["economics_and_stay"]["missing_components"]})
    self.assertFalse(after["finalists_selected"])
    self.assertFalse(after["official_plan_modified"])
    print("DATA47D_DECISION_SUFFICIENCY", json.dumps({
        "base_count": len(rows),
        "baseline_complete": len(after["minimum_screening"]["baseline_complete_ids"]),
        "baseline_complete_ids": after["minimum_screening"]["baseline_complete_ids"],
        "scenario_affected": len(scenario),
        "scenario_overlap": len(scenario & blocked),
        "baseline_research_gaps": len(baseline),
        "exploratory_research_gaps": len(exploratory),
        "exploratory_base_ids": sorted({i["base_id"] for i in exploratory}),
        # Measure alternatives without changing any canonical selection gates.
        "exploratory_nonbaseline_route_gaps_by_ready_city": {
            r["base_id"]: sum((r["base_id"], "core_route", g["destination_id"]) not in expected
                              for g in r["gaps"])
            for r in rows if r["minimum_screening"]["ready_for_deeper_comparison"]},
        "exploratory_nonbaseline_route_gaps_by_sensitive_city": {
            r["base_id"]: sum((r["base_id"], "core_route", g["destination_id"]) not in expected
                              for g in r["gaps"])
            for r in rows if r["sensitivity"]["could_change_recommended_proximity_or_coverage"]},
        "gap_counts": counts,
        "research_batches": len(batches),
        "batches_by_kind": dict(Counter(b["kind"] for b in batches)),
        "research_now_by_priority": dict(Counter(b["priority"] for b in batches for _ in b["items"])),
        "shared_blockers": {g["reason"]: sum(len(v) for v in g["affected_components_by_base"].values())
                            for g in diagnostic["shared_blockers"]},
    }, sort_keys=True))


class Data47cHousingDecisionTests(unittest.TestCase):
    def test_monthly_bounds_and_no_total(self):
        r = record()
        self.assertTrue(monthly_reference_terms(r, housing_window())["applicable"])
        for checkout in ("2027-10-28", "2027-11-30"):
            terms = monthly_reference_terms(r, {"checkin": "2027-09-29", "checkout": checkout})
            self.assertFalse(terms["applicable"])
        terms = monthly_reference_terms(r, {"checkin": "2027-09-29", "checkout": "2027-11-29"})
        self.assertTrue(terms["applicable"])
        self.assertFalse(terms["complete_expense"])
        self.assertNotIn("amount", terms)
        self.assertFalse(monthly_reference_terms(record(maximum="extension_by_arrangement"), housing_window())["applicable"])
        self.assertFalse(monthly_reference_terms(record(state="preliminary"), housing_window())["applicable"])

    def test_research_leads_distinguish_evidence_quality_and_stay_bounds(self):
        window = housing_window()
        cases = [
            (record("991011"), "qualified"),
            (record("991012", state="preliminary"), "preliminary"),
            (record("991013", maximum=1), "terms_incompatible"),
            (record("991014", maximum="extension_by_arrangement", state="preliminary"),
             "terms_unknown"),
            ({**record("991015", state="preliminary"), "min_stay_months": None},
             "terms_unknown"),
        ]
        monthly = [{**r, "stay_terms": monthly_reference_terms(r, window)} for r, _ in cases]
        row = {"base_id": "a", "missing_components": [],
               "housing": {"monthly_references": monthly, "documentary_candidates": [],
                           "historical_offers": [], "rec06_listings": []},
               "intercity": {"visits": []}}
        diagnostic = decision_research_context(row, {"evidence": {}}, {}, window)
        self.assertEqual({r["source_url"]: r["status"] for r in diagnostic["housing_leads"]},
                         {r["source_url"]: status for r, status in cases})

    def test_group_count_distinguishes_stay_bounds(self):
        a = {**record(), "platform": "morningcroissant"}
        b = {**record("991002", maximum=12), "platform": "morningcroissant"}
        group = {"records": [a, b]}
        window = {"checkin": "2027-09-29", "checkout": "2027-11-30"}
        refs = [{**r, "stay_terms": monthly_reference_terms(r, window)} for r in (a, b)]
        self.assertEqual(monthly_group_applicable_count(group, refs), 1)
        short = {"checkin": "2027-09-29", "checkout": "2027-10-28"}
        self.assertEqual(monthly_group_applicable_count(group, [
            {**r, "stay_terms": monthly_reference_terms(r, short)} for r in (a, b)]), 0)

    def test_current_coworking_and_negative_signal(self):
        view = build_living_view()
        rows = {r["id"]: r for r in base_rows(view)}
        self.assertEqual(rows["freiburg"]["coworking"], "Referência documental")
        self.assertFalse(rows["freiburg"]["audited"])
        self.assertNotEqual(rows["belfort"]["coworking"], "Referência documental")
        signal = {"download_mbps": 1, "upload_mbps": None, "workspace_advertised": False}
        row = {**record(), "remote_work_signal": signal}
        with patch("tools.candidate_coverage_audit.planning_references", return_value=[]):
            result = stay_reference_context(context(row), housing_window(), None)
        self.assertFalse(result["remote_work_context_available"])
        self.assertEqual(result["remote_work_negative_or_unresolved"][0]["remote_work_signal"], signal)

    def test_audit_gate_and_dedup(self):
        r = record()
        preliminary = record("991002", state="preliminary")
        row = context(r, r, preliminary)
        with patch("tools.candidate_coverage_audit.planning_references", return_value=[]):
            result = stay_reference_context(row, housing_window(), None)
            self.assertEqual(result["housing_price_reference_count"], 1)
            self.assertEqual(result["housing_price_reference_examples"][0]["basis"], "monthly_documentary_reference")
            self.assertFalse(result["remote_work_context_available"])
            blocked = {"source_url": r["source_url"], "housing_monthly_terms": {"applicable": False},
                       "advertised_internet": "excluded", "remote_work_note": "unknown"}
            self.assertEqual(stay_reference_context(context(r, rec06=[blocked]), housing_window(), None)
                             ["housing_price_reference_count"], 0)
        existing = {**blocked, "housing_monthly_terms": {"applicable": True}}
        with patch("tools.candidate_coverage_audit.planning_references", return_value=[
                {"source_url": r["source_url"], "monthly_eur": 900, "basis": "planning_estimate"}]):
            self.assertEqual(stay_reference_context(context(r, rec06=[existing]), housing_window(), None)
                             ["housing_price_reference_count"], 1)

    def test_provider_leads_are_not_confirmed_workspaces(self):
        data = load_round2()
        leads = data["coworking_references"]
        self.assertGreaterEqual(len(leads), 3)
        for lead in leads:
            base = lead["base_id"]
            projection = coworking_references(data)[base]
            self.assertFalse(projection["verified_2027"])
            self.assertFalse(projection["two_person_remote_work_verified"])
            for key, value in (("schedule", "9-17"), ("minimum_months", 12),
                               ("verified_2027", True), ("two_person_remote_work_verified", True),
                               ("source_url", "http://invalid"), ("price_eur", True)):
                broken = deepcopy(data)
                broken["coworking_references"][leads.index(lead)][key] = value
                with self.assertRaises(ValueError):
                    validate_round2(broken)

    def test_full_projection_and_screening_impact(self):
        research = load_research(include_candidates=True)
        sources = load_economic_sources(research)
        snapshot = deepcopy(sources)
        previous = {**sources, "monthly_housing": {},
                    "round2": {k: v for k, v in sources["round2"].items()
                               if k != "coworking_references"}}
        new_work_bases = {r["base_id"] for r in sources["round2"]["coworking_references"]}
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        discovery = build_exploration_discovery()
        wishes = empty_interests()
        for d in ids:
            wishes = set_interest(wishes, d, "must_visit" if d == "paris" else "interested", discovery)
        recommendation = recommend_bases(wishes, confirm_scope(wishes, ids, discovery),
            discovery=discovery, research=research, projection_options={"rec06_overlay": sources["rec06"]})
        candidates = {c["base_id"]: c for c in recommendation["candidates"]}

        def run(s):
            with patch("tools.candidate_coverage_audit.load_economic_sources", return_value=s):
                return audit_candidates(candidates, ids, research, must_visit_ids=("paris",))

        before, after = run(previous), run(sources)
        assert_data47d_catalogue(self, after)
        # Expand the mandatory set through the real recommendation and DATA46B
        # producers, keeping the same economic basket and evidence.
        core = set(after["minimum_screening"]["core_destination_ids"])
        new_required = next(g["destination_id"] for row in after["bases"]
                            for g in row["gaps"] if g["destination_id"] not in core)
        mandatory_wishes = set_interest(deepcopy(wishes), new_required, "must_visit", discovery)
        mandatory_rec = recommend_bases(
            mandatory_wishes, confirm_scope(mandatory_wishes, ids, discovery),
            discovery=discovery, research=research,
            projection_options={"rec06_overlay": sources["rec06"]})
        mandatory_candidates = {c["base_id"]: c for c in mandatory_rec["candidates"]}
        mandatory_report = candidate_report(
            mandatory_candidates, ids,
            {c["id"]: c for c in research["cities"] if c["id"] in mandatory_candidates},
            {r["base_id"]: r["economics_and_stay"] for r in after["bases"]},
            must_visit_ids=("paris", new_required))
        self.assertIn(new_required, mandatory_report["minimum_screening"]["core_destination_ids"])
        mandatory_pairs = {r["base_id"] for r in mandatory_report["bases"]
                           if any(g["destination_id"] == new_required for g in r["gaps"])}
        self.assertTrue(mandatory_pairs)
        mandatory_summary = project_decision_sufficiency(mandatory_report)
        required_items = [(b, item) for b in mandatory_summary["research_batches"]
                          for item in b["items"] if item.get("destination_id") == new_required]
        self.assertCountEqual([item["base_id"] for _, item in required_items], mandatory_pairs)
        self.assertTrue(all(item["baseline"] and item["must_visit"] and b["priority"] == "P1"
                            for b, item in required_items))
        self.assertFalse(mandatory_report["finalists_selected"])
        self.assertFalse(mandatory_report["selective_deepening_allowed"])

        # Real loader -> REC08 -> DATA46B producer -> DATA47D consumer.
        absent = next(g["affected_components_by_base"]
                      for g in after["decision_sufficiency"]["shared_blockers"]
                      if g["reason"] == "full_window_producer_not_configured")
        self.assertNotIn("full_window_components", sources)
        for row in after["bases"]:
            expected_components = sorted(set(row["economics_and_stay"]["missing_components"])
                                         - {"housing", "intercity"})
            self.assertEqual(absent.get(row["base_id"], []), expected_components)

        # A supplied but mismatched record must not become financial evidence.
        # An applicable valid record must disappear from the missing-input report.
        base, other = sorted(candidates)[:2]
        basket = after["economic_basket"]
        valid = {"base_id": base, "component": "groceries", "basket": basket,
                 "basis": "documented_full_component", "unit": "couple_full_basket",
                 "all_mandatory_costs_included": True, "nonoverlapping_scope": True,
                 "source_url": "https://example.org/test-groceries",
                 "checked_at": "2026-12-03", "currency": "EUR", "amount": 400}
        mismatched = {**valid, "base_id": other,
                      "basket": {**basket, "nights": basket["nights"] - 1}}
        supplied = run({**sources, "full_window_components": [valid, mismatched]})
        by_base = {r["base_id"]: r["economics_and_stay"] for r in supplied["bases"]}
        self.assertNotIn("groceries", by_base[base]["missing_components"])
        self.assertIsNotNone(by_base[base]["documented_ranges_brl"]["groceries"])
        self.assertIsNone(by_base[other]["documented_ranges_brl"]["groceries"])
        groups = {g["reason"]: g["affected_components_by_base"]
                  for g in supplied["decision_sufficiency"]["shared_blockers"]}
        self.assertNotIn("full_window_producer_not_configured", groups)
        self.assertIn("groceries", groups["full_window_basket_incompatible"][other])
        third = sorted(candidates)[2]
        self.assertIn("groceries", groups["full_window_city_without_records"][third])
        self.assertIn("dining", groups["full_window_component_without_records"][base])
        self.assertTrue(all("groceries" not in g.get(base, []) for g in groups.values()))
        with self.assertRaises(ValueError):
            project_economics([base], ids, research=research,
                              sources={**sources, "full_window_components": [{**valid, "amount": None}]})

        def tasks(r):
            return {(t["base_id"], t["kind"], t.get("destination_id"))
                    for t in r["minimum_screening"]["research_tasks"]}
        removed = tasks(before) - tasks(after)
        self.assertFalse(tasks(after) - tasks(before))
        self.assertTrue(all(kind == "housing_price_reference" or
                            (kind == "remote_work_context" and base in new_work_bases)
                            for base, kind, _ in removed))
        self.assertEqual({base for base, kind, _ in removed if kind == "remote_work_context"},
                         {base for base, kind, _ in tasks(before)
                          if kind == "remote_work_context" and base in new_work_bases})
        self.assertEqual(before["unresolved_pairs"], after["unresolved_pairs"])
        self.assertEqual(before["economic_basket"], after["economic_basket"])
        self.assertFalse(after["selective_deepening_allowed"])
        for a, b in zip(before["bases"], after["bases"]):
            self.assertEqual(a["base_id"], b["base_id"])
            old, new = a["economics_and_stay"], b["economics_and_stay"]
            if a["base_id"] in new_work_bases:
                self.assertTrue(new["remote_work_context_available"])
            else:
                self.assertEqual(old["remote_work_context_available"], new["remote_work_context_available"])
            for k in ("documented_ranges_brl", "complete_cost_range_brl",
                      "work_ready_expense_range_brl", "booking_confirmed"):
                self.assertEqual(old[k], new[k])
        monthly = project_housing_evidence(research=research)["monthly_offers"]
        for base in monthly["records_by_base"]:
            result = project_economics([base], ids, research=research, sources=sources)
            h = result["cities"][base]["housing"]
            self.assertEqual(h["monthly_reference_groups"], monthly["by_base"].get(base, []))
            self.assertEqual(len(h["monthly_references"]), len(monthly["records_by_base"][base]))
            self.assertFalse(h["booking_confirmed"])
            self.assertFalse(result["official_plan_modified"])
        self.assertEqual(sources, snapshot)
        def counts(r):
            m = r["minimum_screening"]
            return {**dict(Counter(t["kind"] for t in m["research_tasks"])),
                    "total": len(m["research_tasks"]), "complete": len(m["baseline_complete_ids"])}
        print("DATA47C_SCREENING_IMPACT", json.dumps({"before": counts(before),
            "after": counts(after), "removed_tasks": sorted(removed)}, sort_keys=True))
