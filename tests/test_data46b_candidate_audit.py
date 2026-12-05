"""DATA46B: no exclusions from missing evidence; parity with live REC10/REC08."""
import json
import unittest
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from base_recommendation_model import evaluate_matrix
from rec06_base_research_model import load_rec06
from test_rec02_recommendation import fixture
from tools.audit_data40a_catalog import main, measure, priority_gap_inventory
from tools.candidate_coverage_audit import CORE_DESTINATIONS, candidate_report, stay_reference_context


def screen(*args, **kwargs):
    return candidate_report(*args, core_destinations=("0", "1", "2", "3", "4"),
                            must_visit_ids=("10",), **kwargs)


def sample():
    ids = [str(i) for i in range(11)]
    matrix = fixture({
        "fav": {d: 100 for d in ids},
        "sparse": {"0": 30, "1": 45, "2": 60},
        "unknown": {},
        "long": {d: 210 for d in ids[:6]},
        "mixed": {d: 150 for d in ids},
        "other": {d: 90 for d in ids if d not in ("8", "9")},
    }, {"10": "must_visit"})
    result = evaluate_matrix(matrix)
    candidates = {c["base_id"]: c for c in result["candidates"]}
    profiles = {b: {"name": b, "country": "Synthetic", "corridor": "Synthetic"} for b in candidates}
    economics = {b: {"missing_components": ["housing"], "two_person_remote_work_verified": False,
                     "complete_cost_range_brl": None,
                     "housing_price_reference_count": int(b in ("fav", "other")),
                     "dining_reference": {"source_url": "https://example.com"} if b in ("fav", "other") else None,
                     "remote_work_context_available": b in ("fav", "other")} for b in candidates}
    return candidates, ids, profiles, economics


class CandidateAuditTest(unittest.TestCase):
    def test_unknown_is_not_a_disadvantage_and_sparse_can_be_promising(self):
        args = sample()
        before = deepcopy(args)
        report = screen(*args, preferred_bases=("fav",))
        rows = {r["base_id"]: r for r in report["bases"]}
        self.assertEqual(set(rows), set(args[0]))
        self.assertEqual(report["base_count"], len(args[0]))
        self.assertFalse(any(r["excluded"] for r in rows.values()))
        self.assertEqual(rows["fav"]["editorial_signal"], "competitive_logistics")
        self.assertEqual(rows["sparse"]["editorial_signal"], "indeterminate")
        self.assertEqual(rows["sparse"]["rec10_category"], "insufficient")
        self.assertEqual(rows["sparse"]["sensitivity"]["near_count_bounds"], [3, 11])
        self.assertEqual(rows["sparse"]["sensitivity"]["additional_near_needed"], 3)
        self.assertEqual(rows["unknown"]["editorial_signal"], "indeterminate")
        self.assertEqual(rows["unknown"]["sensitivity"]["near_count_bounds"], [0, 11])
        self.assertEqual(rows["unknown"]["sensitivity"]["long_count_bounds"], [0, 11])
        self.assertIn("unknown", report["research_groups"]["route_gaps_could_change_qualification"])
        self.assertEqual(rows["long"]["editorial_signal"], "indeterminate")
        self.assertEqual(rows["long"]["observed_logistics_signal"], "documented_logistics_disadvantage")
        self.assertTrue(rows["long"]["sensitivity"]["known_long_majority_even_if_all_gaps_short"])
        self.assertFalse(rows["long"]["sensitivity"]["proximity_threshold_possible"])
        self.assertEqual(rows["mixed"]["editorial_signal"], "indeterminate")
        self.assertEqual(report["alternative_ids_with_positive_signal"], [])
        self.assertFalse(report["selective_deepening_allowed"])
        self.assertEqual(report["research_phase"], "uniform_baseline_research")
        self.assertNotIn("sparse", report["alternative_ids_with_positive_signal"])
        self.assertTrue(all(r["economics_and_stay"]["complete_cost_range_brl"] is None for r in rows.values()))
        self.assertEqual(args, before)

    def test_preferences_only_annotate_and_common_scopes_are_not_extrapolated(self):
        args = sample()
        a = screen(*args, preferred_bases=("fav",))
        b = screen(*args, preferred_bases=("sparse", "unknown"))
        self.assertEqual(a["signals"], b["signals"])
        self.assertEqual(a["research_groups"], b["research_groups"])
        self.assertEqual(a["minimum_screening"], b["minimum_screening"])
        for left, right in zip(a["bases"], b["bases"]):
            self.assertEqual({k:v for k,v in left.items() if k != "previously_preferred"},
                             {k:v for k,v in right.items() if k != "previously_preferred"})
        sparse = next(r for r in a["bases"] if r["base_id"] == "sparse")
        pair = next(p for p in sparse["comparisons"] if p["peer_id"] == "fav")
        self.assertEqual(pair["destination_ids"], ["0","1","2"])
        self.assertEqual(len(pair["omitted_destination_ids"]), 8)
        self.assertEqual(pair["must_visit_omitted"], ["10"])
        self.assertEqual(pair["outcome"], "win")
        self.assertFalse(pair["broad_scope"])
        self.assertIn("10", sparse["must_pending_ids"])
        self.assertFalse(a["global_ranking"])
        self.assertFalse(a["finalists_selected"])

    def test_common_baseline_requires_routes_and_each_reference_dimension(self):
        args = sample()
        report = screen(*args, preferred_bases=("fav",))
        rows = {r["base_id"]: r for r in report["bases"]}
        baseline = report["minimum_screening"]
        self.assertEqual(baseline["core_destination_ids"], ["0", "1", "10", "2", "3", "4"])
        self.assertEqual(set(baseline["baseline_complete_ids"]), {"fav", "other"})
        self.assertFalse(baseline["all_candidates_screened"])
        self.assertEqual(rows["unknown"]["minimum_screening"]["core_assessed"], 0)
        self.assertEqual(rows["unknown"]["minimum_screening"]["missing_core_destination_ids"],
                         baseline["core_destination_ids"])
        self.assertEqual(set(rows["mixed"]["minimum_screening"]["missing_reference_dimensions"]),
                         {"housing_price_reference", "city_specific_daily_cost_reference", "remote_work_context"})
        self.assertEqual(rows["mixed"]["minimum_screening"]["core_assessed"], 6)
        self.assertFalse(rows["fav"]["minimum_screening"]["operational_or_financial_decision_ready"])
        self.assertEqual(baseline["core_pairs_missing"], sum(
            len(r["minimum_screening"]["missing_core_destination_ids"]) for r in rows.values()))
        self.assertEqual(len(baseline["research_tasks"]), baseline["core_pairs_missing"] + sum(
            len(r["minimum_screening"]["missing_reference_dimensions"]) for r in rows.values()))
        # A complete logistics basket cannot substitute for missing housing.
        args[3]["fav"]["housing_price_reference_count"] = 0
        changed = screen(*args)
        favorite = next(r for r in changed["bases"] if r["base_id"] == "fav")
        self.assertEqual(favorite["observed_logistics_signal"], "competitive_logistics")
        self.assertEqual(favorite["editorial_signal"], "indeterminate")
        self.assertIn("housing_price_reference", favorite["minimum_screening"]["missing_reference_dimensions"])

    def test_global_gate_requires_every_candidate(self):
        candidates, ids, profiles, economics = sample()
        # All candidates, not just a preferred subset, meet the same minimum.
        subset = ("fav", "other")
        report = screen({b: candidates[b] | {"logistics": {
            **candidates[b]["logistics"], "pairs": [p for p in candidates[b]["logistics"]["pairs"]
                if p["peer_id"] in subset]}} for b in subset}, ids,
            {b: profiles[b] for b in subset}, {b: economics[b] for b in subset},
            preferred_bases=("fav",))
        self.assertTrue(report["selective_deepening_allowed"])
        self.assertEqual(report["research_phase"], "deeper_comparison")
        self.assertEqual(report["alternative_ids_with_positive_signal"], ["other"])

    def test_stay_reference_rejects_weak_or_negative_evidence(self):
        source = "https://example.com/listing"
        row = {"housing": {
            "rec06_listings": [{"source_url": source,
                "housing_monthly_terms": {"applicable": True},
                "advertised_internet": "excluded", "remote_work_note": "verify"}],
            "historical_offers": [{"listing_url": None, "catalogue_url": "https://example.com/catalogue",
                "two_adults_confirmed": None, "short_stay_56_to_60_nights_confirmed": False}],
            "same_window_observations": [],
        }}
        prices = [{"source_url": source, "monthly_eur": 900, "basis": "planning_estimate"},
                  {"source_url": "https://example.com/catalogue", "monthly_eur": 600, "basis": "planning_estimate"}]
        coworking = {"source_url": "https://example.com/coworking", "schedule": "08-19",
                     "late_work_compatible": False}
        with patch("tools.candidate_coverage_audit.planning_references", return_value=prices):
            result = stay_reference_context(row, {}, coworking)
            self.assertEqual(result["housing_price_reference_count"], 1)
            self.assertEqual(result["historical_price_context_count"], 2)
            self.assertFalse(result["remote_work_context_available"])
            self.assertEqual(len(result["remote_work_negative_or_unresolved"]), 1)
            row["housing"]["rec06_listings"][0]["advertised_internet"] = "included"
            result = stay_reference_context(row, {}, coworking)
            self.assertTrue(result["remote_work_context_available"])
            self.assertEqual(result["remote_work_context_sources"], [source])
            row["housing"]["rec06_listings"][0]["housing_monthly_terms"]["applicable"] = False
            result = stay_reference_context(row, {}, {**coworking, "schedule": None,
                                                     "late_work_compatible": None})
            self.assertEqual(result["housing_price_reference_count"], 0)
            self.assertFalse(result["remote_work_context_available"])

    def test_reject_invalid_scope(self):
        candidates, ids, profiles, economics = sample()
        with self.assertRaises(ValueError):
            screen(candidates, ids, profiles, economics, preferred_bases=("missing",))
        with self.assertRaises(ValueError):
            screen(candidates, ids, profiles, economics, preferred_bases=("fav","fav"))
        bad = deepcopy(candidates)
        del bad["sparse"]["evidence"]["0"]
        with self.assertRaises(ValueError):
            screen(bad, ids, profiles, economics)
        with self.assertRaises(ValueError):
            screen(candidates, ids[:-1], profiles, economics)

    def test_cli_rejects_mixing_uniform_and_selective_queues(self):
        with patch("tools.audit_data40a_catalog.measure") as mock, \
                patch("sys.stderr", new=StringIO()), self.assertRaises(SystemExit):
            main(["--candidate-audit", "--research-opportunities"])
        mock.assert_not_called()

    def test_cli_opt_in_preserves_default_file(self):
        measured = {"bases": [], "destinations": [], "pairs": []}
        audit = {"bases": [], "signals": {}}
        with TemporaryDirectory() as directory, patch("tools.audit_data40a_catalog.Path",
                side_effect=lambda filename: Path(directory) / filename), \
                patch("tools.audit_data40a_catalog.measure", return_value=deepcopy(measured)) as mock, \
                patch("tools.audit_data40a_catalog.priority_gap_inventory", return_value={}), \
                redirect_stdout(StringIO()):
            main([])
            mock.assert_called_once_with(include_diagnostics=True)
            coverage = Path(directory) / "data40a-catalog-coverage.json"
            original = coverage.read_text()
            result = Path(directory) / "data46b-candidate-audit.json"
            self.assertFalse(result.exists())
            mock.reset_mock()
            mock.return_value = {**measured, "candidate_audit": audit}
            main(["--candidate-audit", "--audit-must-visit", "paris", "--prefer-base", "fav"])
            mock.assert_called_once_with(include_diagnostics=True, include_candidate_audit=True,
                                        audit_must_visit=["paris"], audit_preferred_bases=["fav"])
            self.assertEqual(coverage.read_text(), original)
            self.assertEqual(json.loads(result.read_text()), audit)


class LiveCandidateAuditTest(unittest.TestCase):
    def test_all_candidates_and_gaps_preserved_with_paris_mandatory(self):
        before = deepcopy(load_rec06())
        preferred = ("mulhouse", "colmar", "freiburg", "belfort")
        measured = measure(include_diagnostics=True, include_candidate_audit=True,
                           audit_must_visit=("paris",), audit_preferred_bases=preferred)
        audit = measured["candidate_audit"]
        rows = {r["base_id"]: r for r in audit["bases"]}
        self.assertEqual(set(rows), {r["id"] for r in measured["bases"]})
        self.assertEqual(audit["base_count"], measured["base_count"])
        self.assertEqual(audit["scope"], sorted(d["id"] for d in measured["destinations"] if d["priority"]))
        self.assertEqual(audit["must_visit_ids"], ["paris"])
        minimum = audit["minimum_screening"]
        self.assertEqual(set(minimum["core_destination_ids"]), set(CORE_DESTINATIONS))
        self.assertEqual(minimum["core_pairs_total"], len(rows) * len(CORE_DESTINATIONS))
        gaps = priority_gap_inventory(measured)["gaps"]
        self.assertEqual({(b, g["destination_id"], g["outcome"]) for b,r in rows.items() for g in r["gaps"]},
                         {(g["base_id"], g["destination_id"], g["outcome"]) for g in gaps})
        self.assertEqual(audit["unresolved_pairs"], len(gaps))
        self.assertEqual({(t["base_id"], t["destination_id"]) for t in minimum["research_tasks"]
                          if t["kind"] == "core_route"},
                         {(g["base_id"], g["destination_id"]) for g in gaps
                          if g["destination_id"] in CORE_DESTINATIONS})
        self.assertEqual(set(minimum["baseline_complete_ids"]) | set(minimum["baseline_pending_ids"]), set(rows))
        self.assertEqual(audit["selective_deepening_allowed"], minimum["all_candidates_screened"])
        if not minimum["all_candidates_screened"]:
            self.assertEqual(audit["alternative_ids_with_positive_signal"], [])
        self.assertEqual({(t["base_id"], t["destination_id"], t["outcome"]) for t in minimum["research_tasks"]
                          if t["kind"] == "core_route"},
                         {(g["base_id"], g["destination_id"], g["outcome"]) for g in gaps
                          if g["destination_id"] in CORE_DESTINATIONS})
        for b, row in rows.items():
            self.assertEqual(row["previously_preferred"], b in preferred)
            self.assertFalse(row["excluded"])
            if not row["minimum_screening"]["ready_for_deeper_comparison"]:
                self.assertEqual(row["editorial_signal"], "indeterminate")
            self.assertFalse(row["operationally_confirmed"])
            self.assertFalse(row["economics_and_stay"]["two_person_remote_work_verified"])
            self.assertFalse(row["economics_and_stay"]["booking_confirmed"])
            self.assertEqual(row["assessed"]["numerator"] + len(row["gaps"]), len(audit["scope"]))
            self.assertEqual(row["must_pending_ids"], ["paris"] if any(
                g["destination_id"] == "paris" for g in row["gaps"]) else [])
        self.assertEqual(load_rec06(), before)
        self.assertFalse(audit["global_ranking"])
        self.assertFalse(audit["finalists_selected"])
        print("DATA46B_SUMMARY", json.dumps({k:v for k,v in audit.items() if k != "bases"}, ensure_ascii=False))
        for row in audit["bases"]:
            print("DATA46B_BASE", json.dumps({k:v for k,v in row.items() if k != "comparisons"}, ensure_ascii=False))
