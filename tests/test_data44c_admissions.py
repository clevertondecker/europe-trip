"""DATA44C additive batch; actual REC10/REC11 delta and preserved comparisons."""
import copy
import json
import unittest
from unittest.mock import patch
from pathlib import Path
from rec06_base_research_model import DATA, load_rec06, composed_rail_detail
from rec06_composed_rail import validate_composed_rail
from tools.audit_data40a_catalog import priority_gap_inventory
from composed_admission_assertions import (
    assert_priority_delta_and_preservation, assert_minimum_comparison_and_projection_parity,
    data50b2_historical_pairs,
)

SECONDARY_KEYS = {
    ("saarbrucken", "vianden"),
    ("reims", "vianden"),
    ("trier", "colmar"),
    ("namur", "basel"),
    ("esch", "basel"),
    ("haguenau", "freiburg"),
    ("trier", "belfort"),
    ("liege", "belfort"),
    ("esch", "colmar"),
    ("esch", "freiburg"),
    ("liege", "obernai"),
    ("trier", "obernai"),
    ("le_mans", "freiburg"),
}
RAIL_KEYS = {
    ("besancon", "obernai"),
    ("reims", "freiburg"),
    ("offenburg", "belfort"),
    ("haguenau", "interlaken"),
    ("reims", "belfort"),
    ("reims", "interlaken"),
}
WITHDRAWN_KEYS = {
    ("thionville", "riquewihr"),
    ("reims", "riquewihr"),
    ("offenburg", "belfort"),
    ("besancon", "obernai"),
    ("reims", "freiburg"),
    ("liege", "freiburg"),
}

class Data44cAdmissionsTest(unittest.TestCase):
    def historical_overlay(self):
        live = load_rec06()
        live["by_pair"] = data50b2_historical_pairs(self, live["by_pair"])
        entries = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data50b2_esch_freiburg_admission_2026_12.json").read_text())["admissions"]
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        key = ("esch", "freiburg")
        self.assertEqual(live["by_pair"][key], entry["record"])
        self.assertEqual((entry["original"]["base_id"], entry["original"]["destination_id"]), key)
        self.assertEqual(entry["original"]["kind"], "secondary_complete_option")
        live["by_pair"][key] = entry["original"]
        entries = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data50b2_namur_admissions_2026_12.json").read_text())["admissions"]
        replacements = [entry for entry in entries if entry["original"] is not None]
        self.assertEqual(len(replacements), 1)
        entry = replacements[0]
        key = ("namur", "basel")
        self.assertEqual(live["by_pair"][key], entry["record"])
        self.assertEqual((entry["original"]["base_id"], entry["original"]["destination_id"]), key)
        self.assertEqual(entry["original"]["kind"], "secondary_complete_option")
        live["by_pair"][key] = entry["original"]
        entries = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data50b2_liege_admissions_2026_12.json").read_text())["admissions"]
        replacements = [entry for entry in entries if entry["original"] is not None]
        self.assertEqual(len(replacements), 2)
        self.assertEqual({(entry["record"]["base_id"], entry["record"]["destination_id"]) for entry in replacements},
                         {("liege", "belfort"), ("liege", "obernai")})
        for entry in replacements:
            key = (entry["record"]["base_id"], entry["record"]["destination_id"])
            self.assertEqual(live["by_pair"][key], entry["record"])
            self.assertEqual((entry["original"]["base_id"], entry["original"]["destination_id"]), key)
            self.assertEqual(entry["original"]["kind"], "secondary_complete_option")
            live["by_pair"][key] = entry["original"]
        entries = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data50b2_trier_admissions_2026_12.json").read_text())["admissions"]
        self.assertEqual(len(entries), 3)
        self.assertEqual({(entry["record"]["base_id"], entry["record"]["destination_id"]) for entry in entries},
                         {("trier", "belfort"), ("trier", "obernai"), ("trier", "colmar")})
        for entry in entries:
            key = (entry["record"]["base_id"], entry["record"]["destination_id"])
            self.assertEqual(live["by_pair"][key], entry["record"])
            self.assertEqual((entry["original"]["base_id"], entry["original"]["destination_id"]), key)
            self.assertEqual(entry["original"]["kind"], "secondary_complete_option")
            live["by_pair"][key] = entry["original"]
        return live

    def test_priority_delta_and_preservation(self):
        with patch("composed_admission_assertions.load_rec06", return_value=self.historical_overlay()):
            before, after = assert_priority_delta_and_preservation(
                self, RAIL_KEYS, SECONDARY_KEYS, "DATA44C_COVERAGE",
                unchanged_keys=WITHDRAWN_KEYS - RAIL_KEYS)
        inventory = priority_gap_inventory(after)
        self.assertGreater(inventory["total"], 0)
        self.assertGreaterEqual(inventory["usable"], inventory["goal_80_percent"])
        self.assertEqual(inventory["remaining_to_goal"], 0)
        self.assertGreaterEqual(5 * after["priority_destinations"]["usable"],
                                4 * after["priority_destinations"]["total"])
        self.assertEqual(before["priority_destinations"]["total"],
                         after["priority_destinations"]["total"])

    def test_minimum_comparison_and_projection_parity(self):
        with patch("composed_admission_assertions.load_rec06", return_value=self.historical_overlay()):
            assert_minimum_comparison_and_projection_parity(self, RAIL_KEYS, SECONDARY_KEYS,
                                                             impact_label="DATA44C_BASE_IMPACT")

    def test_manifest_matches_active_records(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data44c_priority_admissions_2026_12.json").read_text(encoding="utf-8"))
        entries = manifest["admissions"]
        self.assertEqual(len(entries), len(SECONDARY_KEYS))
        self.assertEqual({(e["base_id"], e["destination_id"]) for e in entries}, SECONDARY_KEYS)
        live = self.historical_overlay()["by_pair"]
        self.assertEqual(manifest["proposed_new"], len(SECONDARY_KEYS | RAIL_KEYS))
        withdrawn = manifest["review"]["withdrawn"]
        self.assertEqual({(e["entry"]["base_id"], e["entry"]["destination_id"]) for e in withdrawn},
                         WITHDRAWN_KEYS)
        self.assertFalse((WITHDRAWN_KEYS - RAIL_KEYS) & live.keys())
        self.assertFalse(WITHDRAWN_KEYS & SECONDARY_KEYS)
        for item in withdrawn:
            self.assertEqual(item["entry"]["duration_min"], item["record"]["duration_min"])
            self.assertTrue(item["reason"])
            self.assertTrue(item["recheck"]["url"])
        for item in manifest["review"]["revised"]:
            previous = item["record"]
            self.assertEqual(item["entry"]["duration_min"], previous["duration_min"])
            self.assertIn((previous["base_id"], previous["destination_id"]), SECONDARY_KEYS)
        rails = manifest["rail_admissions"]
        self.assertEqual(len(rails), len(RAIL_KEYS))
        self.assertEqual({(r["base_id"], r["destination_id"]) for r in rails}, RAIL_KEYS)
        for r in rails:
            k = r["base_id"], r["destination_id"]
            self.assertEqual(r["baseline_gap"]["outcome"], "unknown")
            self.assertFalse(r["baseline_gap"]["usable"])
            self.assertEqual(live[k]["composition_id"], r["composition_id"])
            self.assertEqual(live[k]["duration_min"], r["duration_min"])
            self.assertEqual((r["baseline_gap"]["base_id"],
                              r["baseline_gap"]["destination_id"]), k)
            detail = composed_rail_detail(live[k])
            self.assertEqual(r["capture_ids"], [leg["capture_id"] for leg in detail["legs"]])
            self.assertEqual(r["connection_minutes"],
                             [connection["wait_min"] for connection in detail["connections"]])
            self.assertEqual(r["operation_verified"], detail["operation_verified"])
            self.assertEqual(r["independent_duration_confirmed"], detail["independent_crosscheck"])
            self.assertTrue(all(w >= 15 for w in r["connection_minutes"]))
            self.assertFalse(r["operation_verified"])
            self.assertFalse(r["independent_duration_confirmed"])
        for entry in entries:
            key = entry["base_id"], entry["destination_id"]
            row = live[key]
            gap = entry["baseline_gap"]
            self.assertEqual((gap["base_id"], gap["destination_id"]), key)
            self.assertFalse(gap["usable"])
            self.assertEqual(gap["outcome"], "unknown")
            for field in ("duration_min", "source_url", "origin_station", "destination_station", "service_date"):
                self.assertEqual(row[field], entry[field])
            self.assertEqual(entry["chain"][0], row["origin_station"])
            self.assertEqual(entry["chain"][-1], row["destination_station"])
            self.assertFalse(entry["independent_duration_confirmed"])
            self.assertFalse(entry["operation_verified"])
            self.assertEqual(manifest["official_contexts"][entry["context_id"]]["scope"],
                             "last_leg_corridor_context_only")

    def test_directional_page_identity_fails_closed(self):
        row = load_rec06()["by_pair"][("reims", "belfort")]
        evidence = json.loads(DATA.with_name(
            "rec06_composed_rail_evidence_2026_12.json").read_text(encoding="utf-8"))
        journey = validate_composed_rail(row, evidence)
        feeder_id, outbound_id = (leg["capture_id"] for leg in journey["legs"][:2])
        # Change the source URL on the row as well when mutating the first
        # capture, so rejection must come from the exact page binding.
        mutations = (
            (feeder_id, "source_url", "https://www.sncf-connect.com/train/horaires/reims/bezannes"),
            (feeder_id, "date_heading", "Quels sont les horaires des trains Reims - Bezannes le Jeudi 3 décembre 2026 ?"),
            (outbound_id, "source_url", "https://www.sncf-connect.com/train/horaires/champagne-ardenne-tgv/strasbourg"),
            (outbound_id, "date_heading", "Quels sont les horaires des trains Champagne-Ardenne TGV - Strasbourg le Jeudi 3 décembre 2026 ?"),
        )
        for capture_id, field, value in mutations:
            with self.subTest(capture=capture_id, field=field):
                modified_row, modified_evidence = copy.deepcopy(row), copy.deepcopy(evidence)
                capture = next(c for c in modified_evidence["captures"] if c["id"] == capture_id)
                capture[field] = value
                if capture_id == feeder_id and field == "source_url":
                    modified_row[field] = value
                with self.assertRaises(ValueError):
                    validate_composed_rail(modified_row, modified_evidence)
