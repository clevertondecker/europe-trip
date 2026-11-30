"""REC11A audit: live REC10 qualification and a restricted counterfactual.

No production contract is changed. Never promote these samples from this test.
"""
import json
import unittest
from collections import Counter
from copy import deepcopy
from datetime import date
from pathlib import Path
from unittest.mock import patch

from base_recommendation_model import recommend_bases
from rec06_base_research_model import load_rec06, validate_research
from rec10_recommendation_policy import qualify, _integral_option
from recommendation_metrics import DEFAULT_WEIGHTS
from recommendation_scope_model import confirm_scope
from ux502_destination_interests_model import empty_interests, set_interest
from test_data37_reconciliation import projection_context, totals
from test_data39_documentary_recovery import pair_sets

AUDITS = Path(__file__).resolve().parents[1] / "docs/audits"


def read(name):
    return json.loads((AUDITS / name).read_text(encoding="utf-8"))


def frozen_overlay():
    """Reconstruct the DATA39A baseline, preserving its historical snapshot."""
    raw = read("data37_rec06_snapshot_2026_11.json")
    audit = read("data39a_documentary_recovery_2026_11.json")
    rows = {(r["base_id"], r["destination_id"]): r for r in raw["routes"]}
    for item in audit["promotions"]:
        key = item["base_id"], item["destination_id"]
        if rows.get(key) != item["original_record"]:
            raise ValueError("DATA39A baseline mismatch")
        rows[key] = item["record"]
    raw["routes"] = list(rows.values())
    return validate_research(raw)


def audit_pairs(cities, destination_ids):
    """One exclusive outcome per pair, plus independent diagnostic flags."""
    result = []
    actual = pair_sets(cities, destination_ids)
    for b, candidate in sorted(cities.items()):
        q = candidate["qualification"]
        bands = q["practical_bands"]
        if Counter(d for ids in bands.values() for d in ids) != Counter(destination_ids):
            raise ValueError("REC10 partition mismatch")
        for d in sorted(destination_ids):
            cell = candidate["evidence"][d]
            extra = cell.get("rec06_reference") or {}
            review = cell.get("data26c_quality_review") or {}
            village = cell.get("village_connection") or {}
            selected_nonrail = _integral_option(cell)
            outcome = next(k for k, ids in bands.items() if d in ids)
            reasons = []
            if cell.get("status") == "crosscheck_pending":
                reasons.append("selected_crosscheck_pending")
            if cell.get("status") == "unreproduced_snapshot":
                reasons.append("unreproduced_snapshot")
            if cell.get("status") == "modality_inconclusive" or review.get("modality_status") == "inconclusive":
                reasons.append("modality_inconclusive")
            if cell.get("legacy_divergent_sources") and cell.get("legacy_variation_reconciled") is not True:
                reasons.append("unreconciled_legacy_variation")
            if cell.get("conflict_with_legacy"):
                reasons.append("conflict_with_legacy")
            if review.get("selected_summary_reproduced") is False:
                reasons.append("summary_not_reproduced")
            if extra.get("mode") == "noncomparable":
                reasons.append("noncomparable_rec06_attached")
            if extra.get("source_crosscheck", {}).get("status") == "pending":
                reasons.append("rec06_attached_crosscheck_pending")
            if village.get("segments") and selected_nonrail is None:
                reasons.append("village_segments_without_usable_integral_option")
            if cell.get("category") != "no_time" and extra.get("mode") == "multimodal":
                reasons.append("multimodal_attached_to_timed_or_local_cell")
            result.append({"base_id": b, "destination_id": d, "outcome": outcome,
                           "documented": (b,d) in actual["documented"],
                           "assessed": (b,d) in actual["assessed"],
                           "category": cell.get("category"), "status": cell.get("status"),
                           "display_basis": cell.get("display_basis"),
                           "display_min": cell.get("display_min"),
                           "source_url": cell.get("source_url"),
                           "rec06_kind": extra.get("kind"),
                           "rec06_crosscheck": (extra.get("source_crosscheck") or {}).get("status", "absent") if extra else None,
                           "rec06_is_displayed_rail": cell.get("display_basis") == "rec06_rail_reference",
                           "selected_nonrail_minutes": selected_nonrail,
                           "diagnostic_flags": reasons})
    return result


def counterfactual(cities, destination_ids, mandatory, samples):
    """Reuse REC10 thresholds and qualify(), injecting three hypothetical
    complete durations ONLY within the audit call. No record is labeled as
    a supported REC06 kind or inserted in live overlay.
    """
    destinations = {d: {"id": d, "priority": "must_visit" if mandatory and d == "paris" else "interested"}
                    for d in destination_ids}
    by_pair = {(r["base_id"], r["destination_id"]): r["duration_min"] for r in samples}
    def hypothetical(cell):
        key = cell["base_id"], cell["destination_id"]
        if key in by_pair and cell["category"] == "no_time":
            return by_pair[key]
        return _integral_option(cell)
    result = deepcopy(cities)
    for b, candidate in result.items():
        if qualify(candidate, destinations, DEFAULT_WEIGHTS) != cities[b]["qualification"]:
            raise ValueError("REC10 baseline does not match real projection")
        if not any(k[0] == b for k in by_pair):
            continue
        with patch("rec10_recommendation_policy._integral_option", side_effect=hypothetical):
            candidate["qualification"] = qualify(candidate, destinations, DEFAULT_WEIGHTS)
    return result


class Rec11aAuditTest(unittest.TestCase):
    def test_baseline_inventory_and_indicative_counterfactual(self):
        fixture = read("rec11a_castle_counterfactual_2026_11.json")
        audit = read("data39a_documentary_recovery_2026_11.json")
        ids = audit["scope"]
        overlay = frozen_overlay()
        calculate, wishes, scope, discovery, research = projection_context(ids)
        self.assertEqual(len(fixture["samples"]), 3)
        self.assertEqual(fixture["purpose"], "audit_only_counterfactual_not_live_evidence")
        self.assertTrue(fixture["calendar"]["date_covered"])
        self.assertGreater(fixture["calendar"]["active_services"], 0)
        expected_keys = {("offenburg","haut_koenigsbourg"), ("saint_louis","haut_koenigsbourg"),
                         ("saverne","haut_koenigsbourg")}
        self.assertEqual({(r["base_id"],r["destination_id"]) for r in fixture["samples"]}, expected_keys)
        for row in fixture["samples"]:
            self.assertIs(row["promoted"], False)
            self.assertIs(row["valid_for_2027"], False)
            self.assertIs(row["return_verified"], False)
            self.assertEqual(row["service_date"], fixture["shuttle_evidence"]["service_date"])
            self.assertTrue(date.fromisoformat(fixture["calendar"]["calendar_start"]) <=
                            date.fromisoformat(row["service_date"]) <=
                            date.fromisoformat(fixture["calendar"]["calendar_end"]))
            legs = row["legs"]
            self.assertEqual(legs[-1]["destination_stop_id"], "CG67:2187A")
            self.assertEqual(row["duration_min"] * 60, legs[-1]["arrival_seconds"] - legs[0]["departure_seconds"])
            self.assertEqual(len(row["connections"]), len(legs)-1)
            for left, right, connection in zip(legs, legs[1:], row["connections"]):
                self.assertEqual(connection["from_stop_id"], left["destination_stop_id"])
                self.assertEqual(connection["to_stop_id"], right["origin_stop_id"])
                self.assertEqual(connection["wait_seconds"], right["departure_seconds"] - left["arrival_seconds"])
                self.assertGreaterEqual(connection["wait_seconds"], connection["minimum_seconds"])
                if connection["from_stop_id"] != connection["to_stop_id"]:
                    for k,v in fixture["reviewed_link"].items():
                        self.assertEqual(connection[k],v)
            self.assertTrue(all(e["table_date"] != row["service_date"] for e in row["external"]))
        baseline = calculate(overlay)
        baseline_before = deepcopy(baseline)
        original_overlay = deepcopy(overlay)
        actual = pair_sets(baseline, ids)
        rows = audit_pairs(baseline, ids)
        self.assertEqual(len(rows), audit["expected_totals"]["denominator"])
        self.assertEqual(len({(r["base_id"],r["destination_id"]) for r in rows}), len(rows))
        self.assertEqual(totals(baseline), {"documented": 249, "assessed": 238})
        self.assertEqual(sum(r["assessed"] for r in rows), 238)
        self.assertEqual(sum(r["documented"] for r in rows), 249)
        self.assertFalse(expected_keys & actual["assessed"])
        for b,d in expected_keys:
            self.assertEqual(baseline[b]["evidence"][d]["category"], "no_time")
        for row in rows:
            print("REC11A_PAIR", json.dumps(row, ensure_ascii=False, sort_keys=True))
        data = {"denominator": len(rows), **totals(baseline),
                "outcomes": dict(Counter(r["outcome"] for r in rows)),
                "unassessed_outcomes": dict(Counter(r["outcome"] for r in rows if not r["assessed"])),
                "unassessed_flags_nonexclusive": dict(Counter(flag for r in rows if not r["assessed"] for flag in r["diagnostic_flags"])),
                "assessed_selected_rec06_rail_crosschecks": dict(Counter(r["rec06_crosscheck"] for r in rows if r["assessed"] and r["rec06_is_displayed_rail"])),
                "raw_rec06_crosschecks": dict(Counter((r.get("source_crosscheck") or {}).get("status", "absent") for r in overlay["by_pair"].values())),
                "live_overlay_matches_frozen_baseline": load_rec06() == overlay}
        print("REC11A_BASELINE", json.dumps(data, sort_keys=True))
        for mandatory in (False,True):
            if mandatory:
                paris_wishes = set_interest(empty_interests(), "paris", "must_visit", discovery)
                for d in ids:
                    if d != "paris":
                        paris_wishes = set_interest(paris_wishes,d,"interested",discovery)
                paris_scope = confirm_scope(paris_wishes,ids,discovery)
                evaluated = recommend_bases(paris_wishes,paris_scope,discovery=discovery,research=research,
                                            projection_options={"rec06_overlay":overlay})
                current = {c["base_id"]:c for c in evaluated["candidates"]}
            else:
                current = baseline
            current_before = deepcopy(current)
            scenario = counterfactual(current,ids,mandatory,fixture["samples"])
            before, after = (pair_sets(x,ids) for x in (current,scenario))
            self.assertEqual(after["assessed"] - before["assessed"], expected_keys)
            self.assertFalse(before["assessed"] - after["assessed"])
            self.assertEqual(current,current_before)
            self.assertEqual({b:c["evidence"] for b,c in current.items()},
                             {b:c["evidence"] for b,c in scenario.items()})
            changed = [{"base": b, "before": c["qualification"]["category"],
                        "after": scenario[b]["qualification"]["category"],
                        "assessed_before": c["qualification"]["assessed"]["numerator"],
                        "assessed_after": scenario[b]["qualification"]["assessed"]["numerator"]}
                       for b,c in sorted(current.items()) if c["qualification"] != scenario[b]["qualification"]]
            print("REC11A_SCENARIO", json.dumps({"paris_mandatory": mandatory,
                  "baseline": totals(current), "counterfactual": totals(scenario),
                  "added_pairs": sorted(expected_keys), "changes": changed,
                  "production_modified": False, "operationally_confirmed": False},sort_keys=True))
        self.assertEqual(baseline, baseline_before)
        self.assertEqual(overlay, original_overlay)
