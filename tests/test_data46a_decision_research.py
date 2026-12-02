"""DATA46A: replace an inconclusive reference without changing other pairs."""
import copy
import json
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data40a_catalog import measure
from rec06_composed_rail import minute, MINIMUM_EDITORIAL_WAIT
from composed_admission_assertions import (
    data46a_historical_pairs, assert_minimum_comparison_and_projection_parity,
)


class Data46aDecisionResearchTest(unittest.TestCase):
    @staticmethod
    def manifest():
        return json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data46a_decision_research_2026_12.json").read_text(encoding="utf-8"))

    def test_replacement_and_effective_delta(self):
        manifest = self.manifest()
        entry = manifest["admissions"][0]
        key = ("belfort", "interlaken")
        live = load_rec06()
        row = live["by_pair"][key]
        self.assertEqual(row, entry["record"])
        self.assertEqual(entry["original"]["mode"], "noncomparable")
        self.assertEqual(entry["original"]["duration_min"], 184)
        detail = composed_rail_detail(row)
        self.assertEqual([leg["capture_id"] for leg in detail["legs"]], entry["capture_ids"])
        self.assertEqual([c["wait_min"] for c in detail["connections"]], [37, 22])
        self.assertEqual(row["duration_min"], 229)
        self.assertFalse(row["return_verified"])
        self.assertFalse(row["valid_for_2027"])
        self.assertFalse(detail["operation_verified"])
        self.assertFalse(detail["independent_crosscheck"])
        prior = copy.deepcopy(live)
        prior["by_pair"] = data46a_historical_pairs(self, prior["by_pair"])
        with patch("tools.audit_data40a_catalog.current_projection_options",
                   return_value={"rec06_overlay": prior}):
            before = measure()
        with patch("tools.audit_data40a_catalog.current_projection_options",
                   return_value={"rec06_overlay": live}):
            after = measure()
        b = {(r["base_id"], r["destination_id"]): r for r in before["pairs"]}
        a = {(r["base_id"], r["destination_id"]): r for r in after["pairs"]}
        self.assertEqual(set(a), set(b))
        self.assertEqual({k for k in a if a[k] != b[k]}, {key})
        self.assertFalse(b[key]["usable"])
        self.assertTrue(a[key]["usable"])
        self.assertEqual(a[key]["level"], "C")
        for scope in ("priority_destinations", "global"):
            self.assertEqual(after[scope]["usable"] - before[scope]["usable"], 1)
        print("DATA46A_COVERAGE", json.dumps({
            "priority_before": before["priority_destinations"],
            "priority_after": after["priority_destinations"],
            "global_before": before["global"],
            "global_after": after["global"],
        }, ensure_ascii=False))

    def test_minimum_comparison_and_projection_parity(self):
        entry = self.manifest()["admissions"][0]
        key = ("belfort", "interlaken")
        assert_minimum_comparison_and_projection_parity(
            self, {key}, set(), original_rows={key: entry["original"]},
            impact_label="DATA46A_BASE_IMPACT")

    def test_editorial_followup_clocks_and_scope(self):
        manifest = self.manifest()
        follow = manifest["followup_research"]
        outbound = manifest["admissions"][0]["record"]["service_sample"]
        back = follow["interlaken_return"]
        self.assertEqual(back["date"], outbound["date"])
        self.assertEqual(date.fromisoformat(back["date"]).weekday(), 3)
        self.assertEqual(back["status"], "documented_schedule_composition_not_operationally_confirmed")
        legs = back["legs"]
        self.assertEqual(legs[0]["from"], "Interlaken West")
        self.assertEqual(legs[-1]["to"], "Belfort-Ville")
        for leg in legs:
            self.assertLess(minute(leg["departure"]), minute(leg["arrival"]))
            self.assertTrue(leg["sources"])
            for source in leg["sources"]:
                self.assertTrue(source["url"].startswith("https://"))
                self.assertTrue(source["locator"])
        waits = []
        for left, right in zip(legs, legs[1:]):
            self.assertEqual(left["to"], right["from"])
            waits.append(minute(right["departure"]) - minute(left["arrival"]))
        self.assertEqual(waits, back["connection_minutes"])
        self.assertTrue(all(wait >= MINIMUM_EDITORIAL_WAIT for wait in waits))
        self.assertEqual(back["duration_min"], minute(legs[-1]["arrival"]) - minute(legs[0]["departure"]))
        self.assertEqual(back["onsite_minutes"], minute(legs[0]["departure"]) - minute(outbound["arrival_local"]))
        self.assertEqual(back["round_trip_travel_minutes"], outbound["duration_min"] + back["duration_min"])
        weekend = follow["riquewihr_weekend"]
        self.assertEqual(date.fromisoformat(weekend["date"]).weekday(), 6)
        self.assertEqual(weekend["status"], "secondary_dated_both_directions_official_corridor_context")
        castle = follow["castle_shuttle"]
        self.assertEqual(date.fromisoformat(castle["sample_date"]).weekday(), 5)
        self.assertEqual(castle["status"], "official_seasonal_calendar_and_sample")
        for sample in (weekend, castle):
            out, ret = sample["outbound"], sample["return"]
            self.assertEqual((out["from"], out["to"]), (ret["to"], ret["from"]))
            for leg in (out, ret):
                self.assertGreater(leg["duration_min"], 0)
                self.assertEqual(leg["duration_min"], minute(leg["arrival"]) - minute(leg["departure"]))
            onsite = minute(ret["departure"]) - minute(out["arrival"])
            self.assertGreater(onsite, 0)
            if "onsite_minutes" in sample:
                self.assertEqual(sample["onsite_minutes"], onsite)

    def test_vianden_hypothesis_remains_editorial(self):
        manifest = self.manifest()
        key = ("belfort", "vianden")
        self.assertNotIn(key, {(a["record"]["base_id"], a["record"]["destination_id"])
                               for a in manifest["admissions"]})
        pending = next(p for p in manifest["pending"]
                       if (p["base_id"], p["destination_id"]) == key)
        self.assertEqual(pending["outcome"], "unknown")
        vianden = manifest["followup_research"]["vianden"]
        self.assertEqual(vianden["status"], "partial_context_only")
        self.assertEqual(vianden["sources"][0]["capture_status"], "indexed_date_not_reproduced")
        hypothesis = vianden["recheck_2026_12_02"]
        self.assertEqual(hypothesis["status"], "complete_clock_hypothesis_not_admitted")
        self.assertTrue(hypothesis["blockers"])
        legs = hypothesis["legs"]
        for leg in legs:
            self.assertLess(minute(leg["departure"]), minute(leg["arrival"]))
            self.assertTrue(leg["source_url"].startswith("https://"))
        self.assertEqual(hypothesis["nominal_wait_minutes"], [
            minute(right["departure"]) - minute(left["arrival"])
            for left, right in zip(legs, legs[1:])])
        self.assertEqual(hypothesis["hypothetical_elapsed_minutes"],
                         minute(legs[-1]["arrival"]) - minute(legs[0]["departure"]))
        # A later round may admit a genuinely documented route.
        live = load_rec06()["by_pair"].get(key)
        if live is not None:
            self.assertNotIn("DATA46A", live["notes"])
