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
from rec06_base_research_model import load_rec06, validate_research, source_crosscheck_pending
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
    if len(rows) != len(raw["routes"]):
        raise ValueError("duplicate historical pairs")
    for item in audit["promotions"]:
        key = item["base_id"], item["destination_id"]
        if rows.get(key) != item["original_record"]:
            raise ValueError("DATA39A baseline mismatch")
        rows[key] = item["record"]
    raw["routes"] = list(rows.values())
    return validate_research(raw)


def selected_provenance(cell, q, d):
    """Source actually used by REC10; an attachment is not a selection."""
    if d in q["local_ids"]:
        return {"family":"local","source_url":None,"minutes":None,"crosscheck":"not_applicable"}
    if d in q["rail_ids"]:
        row = cell.get("rec06_reference") or {}
        rec06 = cell.get("display_basis") == "rec06_rail_reference"
        return {"family":"rec06_rail" if rec06 else "other_rail_projection",
                "source_url":cell.get("source_url"),"minutes":cell["display_min"],
                "crosscheck":(row.get("source_crosscheck") or {}).get("status","absent") if rec06 else "not_in_rec06_contract",
                "kind":row.get("kind") if rec06 else cell.get("source_kind"),
                "duration_kind":row.get("duration_kind") if rec06 else cell.get("fastest_provenance")}
    if d not in q["integral_other_minutes"]:
        return None
    minutes = q["integral_other_minutes"][d]
    if _integral_option(cell) != minutes:
        raise ValueError("nonrail selection mismatch")
    # Use the canonical selector, suppressing only its village fallback.
    # Equal durations do not imply equal sources.
    if _integral_option({**cell,"village_connection":None}) is not None:
        row = cell["rec06_reference"]
        family = "rec06_nonrail"
        crosscheck = (row.get("source_crosscheck") or {}).get("status","absent")
    else:
        row = cell["village_connection"]["full_journey_review"]
        family = "village_integral"
        crosscheck = "not_in_rec06_contract"
    if row["duration_min"] != minutes or not row["source_url"]:
        raise ValueError("selected integral source mismatch")
    return {"family":family,"source_url":row["source_url"],"minutes":minutes,
            "crosscheck":crosscheck,"kind":row.get("kind"),"duration_kind":row.get("duration_kind")}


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
            possible_nonrail = _integral_option(cell)
            selected = selected_provenance(cell,q,d)
            selected_nonrail = q["integral_other_minutes"].get(d)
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
            if source_crosscheck_pending(extra):
                reasons.append("rec06_attached_crosscheck_pending")
            if village.get("segments") and selected_nonrail is None:
                reasons.append("village_segments_without_usable_integral_option")
            if cell.get("category") != "no_time" and extra.get("mode") == "multimodal":
                reasons.append("multimodal_attached_to_timed_or_local_cell")
                if d in q["disputed_ids"] and _integral_option({**cell,"category":"no_time"}) is not None:
                    reasons.append("integral_alternative_masked_by_disputed_rail")
            if d in q["nonrail_pending_assessment_ids"]:
                reasons.append("nonrail_pending_assessment")
            if selected is None and not reasons:
                reasons.append("no_qualified_reference_identified")
            result.append({"base_id": b, "destination_id": d, "outcome": outcome,
                           "documented": (b,d) in actual["documented"],
                           "assessed": (b,d) in actual["assessed"],
                           "category": cell.get("category"), "status": cell.get("status"),
                           "display_basis": cell.get("display_basis"),
                           "display_min": cell.get("display_min"),
                           "display_source_url": cell.get("source_url"),
                           "attached_rec06_source_url": extra.get("source_url"),
                           "selected": selected,
                           "rec06_kind": extra.get("kind"),
                           "rec06_crosscheck": (extra.get("source_crosscheck") or {}).get("status", "absent") if extra else None,
                           "rec06_is_displayed_rail": cell.get("display_basis") == "rec06_rail_reference",
                           "selected_nonrail_minutes": selected_nonrail,
                           "possible_nonrail_minutes": possible_nonrail,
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
    if len(by_pair) != len(samples):
        raise ValueError("duplicate scenario pairs")
    def hypothetical(cell):
        key = cell["base_id"], cell["destination_id"]
        if key in by_pair and cell["category"] == "no_time" and _integral_option(cell) is None:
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
        fixture = read("data39b_fifth_scan_2026_11.json")
        samples = fixture["castle_reviews"]
        audit = read("data39a_documentary_recovery_2026_11.json")
        ids = audit["scope"]
        overlay = frozen_overlay()
        calculate, wishes, scope, discovery, research = projection_context(ids)
        self.assertEqual(len(samples), 3)
        self.assertEqual(fixture["promotion_count"],0)
        self.assertEqual(fixture["contract_status"],"unique_per_feed_date")
        artifacts = {r[0]:r for r in fixture["artifacts"]}
        bus = fixture["shuttle_evidence"]
        self.assertTrue(bus["calendar_day_active"])
        def seconds(clock):
            h,m = map(int,clock.split(":"))
            return h*3600+m*60
        expected_keys = {("offenburg","haut_koenigsbourg"), ("saint_louis","haut_koenigsbourg"),
                         ("saverne","haut_koenigsbourg")}
        self.assertEqual({(r["base_id"],r["destination_id"]) for r in samples}, expected_keys)
        for row in samples:
            self.assertIs(row["promoted"], False)
            self.assertIs(row["valid_for_2027"], False)
            self.assertIs(row["return_verified"], False)
            self.assertEqual(row["service_date"], fixture["shuttle_evidence"]["service_date"])
            self.assertTrue(date.fromisoformat(bus["valid_from"]) <=
                            date.fromisoformat(row["service_date"]) <=
                            date.fromisoformat(bus["valid_to"]))
            self.assertEqual(artifacts[row["artifact_id"]][1:3],[row["service_date"],"fluo_integrated"])
            legs = row["legs"]
            self.assertEqual(legs[-1]["destination_stop_id"], "CG67:2187A")
            self.assertEqual(row["duration_min"] * 60, legs[-1]["arrival_seconds"] - legs[0]["departure_seconds"])
            self.assertEqual(legs[0]["origin_stop_id"],{
                "offenburg":"SNCF:OCETrainTER80143099","saint_louis":"SNCF:OCETrainTER87182139",
                "saverne":"SNCF:OCETrainTER87212225"}[row["base_id"]])
            self.assertEqual(len({l["trip_id"] for l in legs}),len(legs))
            for leg in legs:
                self.assertLess(leg["origin_stop_sequence"],leg["destination_stop_sequence"])
                self.assertLess(leg["departure_seconds"],leg["arrival_seconds"])
            self.assertEqual(legs[-1]["origin_stop_id"],"CG67:2089A")
            self.assertEqual(legs[-1]["departure_seconds"],seconds(bus["departure_local"]))
            self.assertEqual(legs[-1]["arrival_seconds"],seconds(bus["arrival_local"]))
            waits=[]
            for i,(left,right) in enumerate(zip(legs,legs[1:])):
                a,b=left["destination_stop_id"],right["origin_stop_id"]
                if i==len(legs)-2:
                    self.assertEqual((a,b),("SNCF:OCETrainTER87214056","CG67:2089A"))
                else:
                    self.assertEqual(a,b)
                waits.append(right["departure_seconds"]-left["arrival_seconds"])
            self.assertEqual(waits,row["transfer_wait_seconds"])
            self.assertTrue(all(t>=1200 for t in waits))
            self.assertTrue(row["external"])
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
        live_overlay = load_rec06()
        live = calculate(live_overlay) if live_overlay != overlay else baseline
        live_rows = audit_pairs(live,ids)
        for label,inventory,projected,source in (
            ("data39a_overlay_on_current_engine",rows,baseline,overlay),
            ("live",live_rows,live,live_overlay)):
            selected = [r["selected"] for r in inventory if r["assessed"]]
            self.assertTrue(all(r["assessed"] == (r["selected"] is not None) for r in inventory))
            families = Counter(s["family"] for s in selected)
            crosschecks = Counter(s["crosscheck"] for s in selected)
            self.assertEqual(sum(families.values()),totals(projected)["assessed"])
            self.assertEqual(sum(crosschecks.values()),totals(projected)["assessed"])
            for row in inventory:
                print("REC11A_PAIR",json.dumps({"projection":label,**row},ensure_ascii=False,sort_keys=True))
            data = {"projection":label,"denominator":len(inventory),**totals(projected),
                    "outcomes":dict(Counter(r["outcome"] for r in inventory)),
                    "unassessed_outcomes":dict(Counter(r["outcome"] for r in inventory if not r["assessed"])),
                    "unassessed_flags_nonexclusive":dict(Counter(flag for r in inventory if not r["assessed"] for flag in r["diagnostic_flags"])),
                    "assessed_selected_sources":dict(families),
                    "assessed_selected_crosschecks":dict(crosschecks),
                    "assessed_rec06_crosschecks_by_mode":{
                        family:dict(Counter(s["crosscheck"] for s in selected if s["family"]==family))
                        for family in ("rec06_rail","rec06_nonrail")},
                    "raw_rec06_crosschecks":dict(Counter((r.get("source_crosscheck") or {}).get("status","absent") for r in source["by_pair"].values()))}
            print("REC11A_BASELINE",json.dumps(data,sort_keys=True))
        live_sets=pair_sets(live,ids)
        print("REC11A_LIVE_DELTA",json.dumps({"overlay_equal":live_overlay==overlay,
            **{metric:{"added":sorted(live_sets[metric]-actual[metric]),
                       "removed":sorted(actual[metric]-live_sets[metric])}
               for metric in ("documented","assessed")}},sort_keys=True))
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
            scenario = counterfactual(current,ids,mandatory,samples)
            before, after = (pair_sets(x,ids) for x in (current,scenario))
            self.assertEqual(after["assessed"] - before["assessed"], expected_keys)
            self.assertFalse(before["assessed"] - after["assessed"])
            self.assertEqual(after["documented"]-before["documented"],expected_keys-before["documented"])
            self.assertFalse(before["documented"]-after["documented"])
            self.assertEqual(current,current_before)
            self.assertEqual({b:c["evidence"] for b,c in current.items()},
                             {b:c["evidence"] for b,c in scenario.items()})
            changed = [{"base": b, "before": c["qualification"]["category"],
                        "after": scenario[b]["qualification"]["category"],
                        "assessed_before": c["qualification"]["assessed"]["numerator"],
                        "assessed_after": scenario[b]["qualification"]["assessed"]["numerator"],
                        "weighted_before":c["qualification"]["assessed_weighted"],
                        "weighted_after":scenario[b]["qualification"]["assessed_weighted"],
                        "near_before":c["qualification"]["near_scope"],
                        "near_after":scenario[b]["qualification"]["near_scope"],
                        "must_pending_before":c["qualification"]["must_pending_ids"],
                        "must_pending_after":scenario[b]["qualification"]["must_pending_ids"]}
                       for b,c in sorted(current.items()) if c["qualification"] != scenario[b]["qualification"]]
            print("REC11A_SCENARIO", json.dumps({"paris_mandatory": mandatory,
                  "baseline": totals(current), "counterfactual": totals(scenario),
                  "added_pairs": sorted(expected_keys), "changes": changed,
                  "production_modified": False, "operationally_confirmed": False},sort_keys=True))
        self.assertEqual(baseline, baseline_before)
        self.assertEqual(overlay, original_overlay)


    def test_selected_nonrail_provenance_same_duration_and_pending(self):
        extra={"kind":"secondary_complete_option","mode":"multimodal",
               "duration_kind":"published_option_duration","duration_min":90,
               "source_url":"https://example.com/rec06","origin_station":"A",
               "destination_station":"B","notes":"complete"}
        village={"full_journey_review":{"accepted_for_display":True,
                 "endpoint_status":"destination_explicit_in_option","duration_kind":"option_duration",
                 "duration_min":90,"source_url":"https://example.com/village","notes":"complete"}}
        cell={"category":"no_time","source_url":"https://example.com/rail",
              "rec06_reference":extra,"village_connection":village}
        q={"local_ids":[],"rail_ids":[],"integral_other_minutes":{"d":90}}
        self.assertEqual(selected_provenance(cell,q,"d")["family"],"rec06_nonrail")
        self.assertEqual(selected_provenance(cell,q,"d")["source_url"],extra["source_url"])
        pending={**cell,"rec06_reference":{**extra,"source_crosscheck":{"status":"pending"}}}
        self.assertEqual(selected_provenance(pending,q,"d")["family"],"village_integral")
        self.assertEqual(selected_provenance(pending,q,"d")["source_url"],village["full_journey_review"]["source_url"])
        q["integral_other_minutes"]={}
        self.assertIsNone(selected_provenance(cell,q,"d"))
        q["rail_ids"]=["d"]
        rail={**cell,"category":"reference_only","display_basis":"data26c_priority_reference","display_min":80}
        self.assertEqual(selected_provenance(rail,q,"d")["family"],"other_rail_projection")
        self.assertEqual(selected_provenance(rail,q,"d")["crosscheck"],"not_in_rec06_contract")
