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
from tools.candidate_coverage_audit import audit_candidates, stay_reference_context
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
    # DATA47D consumes the same canonical catalogue audit, not another projection.
    diagnostic = after["decision_sufficiency"]
    self.assertEqual(diagnostic["base_count"], after["base_count"])
    self.assertEqual(diagnostic["scope"], after["scope"])
    self.assertEqual(diagnostic["economic_basket"], after["economic_basket"])
    self.assertEqual(diagnostic["selective_deepening_allowed"],
                     after["selective_deepening_allowed"])
    queue = diagnostic["research_queue"]
    def task_key(t):
        return (t["base_id"], t["kind"], t.get("destination_id"))
    self.assertEqual({task_key(t) for t in queue if t["phase"] == "baseline"},
                     {task_key(t) for t in after["minimum_screening"]["research_tasks"]})
    expected_routes = {(r["base_id"], g["destination_id"])
                       for r in after["bases"] for g in r["gaps"]}
    actual_routes = [(t["base_id"], t["destination_id"]) for t in queue
                     if t["kind"] in ("route", "core_route")]
    self.assertEqual(set(actual_routes), expected_routes)
    self.assertEqual(len(actual_routes), len(expected_routes))
    for canonical, projected in zip(after["bases"], diagnostic["cities"]):
        self.assertEqual(canonical["base_id"], projected["base_id"])
        self.assertEqual(canonical["economics_and_stay"]["documented_ranges_brl"],
                         projected["documented_ranges_brl"])
        self.assertEqual(canonical["economics_and_stay"]["complete_cost_range_brl"],
                         projected["complete_cost_range_brl"])
    self.assertFalse(diagnostic["finalists_selected"])
    self.assertFalse(diagnostic["official_plan_modified"])
    # Every task remains represented exactly once in the primary batches.
    def full_task_key(t):
        return (t["base_id"], t["kind"], t["destination_id"], t["component"])
    self.assertCountEqual(
        [full_task_key(t) for group in diagnostic["research_groups"] for t in group["tasks"]],
        [full_task_key(t) for t in queue])
    self.assertEqual(sum(diagnostic["task_counts_by_priority"].values()), len(queue))
    self.assertEqual(sum(diagnostic["task_counts_by_purpose"].values()), len(queue))
    for task in queue:
        self.assertEqual(task["required_for_uniform_baseline"], task["phase"] == "baseline")
        self.assertEqual(task["available_for_current_research"],
                         (task["phase"] == "baseline" or (
                             task["phase"] == "deeper_comparison"
                             and after["selective_deepening_allowed"]))
                         and not task["prerequisite_blockers"])
        if task["phase"] == "operational_confirmation":
            self.assertEqual(task["priority"], "P4")
            self.assertEqual(task["purpose"], "operational_confirmation")
    for task in queue:
        if task["prerequisite_blockers"]:
            self.assertFalse(task["available_for_current_research"])
            self.assertEqual(task["research_action"], "resolve_prerequisites")
        if task["destination_id"]:
            self.assertIn(task["research_action"], ("discover_evidence", "complete_documentation",
                                                    "resolve_conflict", "review_evidence"))
    self.assertTrue(any(t["prerequisite_blockers"] for t in queue))
    self.assertTrue(any(t["source_hints"] for t in queue if t["phase"] == "baseline"))
    print("DATA47D_RESEARCH_PRIORITIES", json.dumps({
        "by_priority": diagnostic["task_counts_by_priority"],
        "by_purpose": diagnostic["task_counts_by_purpose"],
        "by_action": diagnostic["task_counts_by_action"],
        "by_blocker": diagnostic["task_counts_by_blocker"],
        "stay_link_count": len(diagnostic["stay_investigation_links"]),
        "available_by_priority": dict(Counter(t["priority"] for t in queue
                                             if t["available_for_current_research"])),
        "groups": [{k: g[k] for k in ("phase", "priority", "topic_type", "topic_id", "task_count", "research_action", "available_for_current_research")}
                   for g in diagnostic["research_groups"]],
        "shared_source_group_count": len(diagnostic["shared_source_groups"]),
    }, sort_keys=True))
    print("DATA47D_DECISION_SUFFICIENCY", json.dumps({
        "base_count": diagnostic["base_count"],
        "baseline_complete": len(after["minimum_screening"]["baseline_complete_ids"]),
        "task_counts_by_phase": diagnostic["task_counts_by_phase"],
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
