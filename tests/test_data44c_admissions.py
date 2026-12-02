"""DATA44C additive batch; actual REC10/REC11 delta and preserved comparisons."""
import json
import unittest
from pathlib import Path
from rec06_base_research_model import load_rec06
from composed_admission_assertions import (
    assert_priority_delta_and_preservation, assert_minimum_comparison_and_projection_parity,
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
    def test_priority_delta_and_preservation(self):
        assert_priority_delta_and_preservation(self, RAIL_KEYS, SECONDARY_KEYS, "DATA44C_COVERAGE", unchanged_keys=WITHDRAWN_KEYS - RAIL_KEYS)

    def test_minimum_comparison_and_projection_parity(self):
        assert_minimum_comparison_and_projection_parity(self, RAIL_KEYS, SECONDARY_KEYS,
                                                         impact_label="DATA44C_BASE_IMPACT")

    def test_manifest_matches_active_records(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data44c_priority_admissions_2026_12.json").read_text(encoding="utf-8"))
        entries = manifest["admissions"]
        self.assertEqual(len(entries), len(SECONDARY_KEYS))
        self.assertEqual({(e["base_id"], e["destination_id"]) for e in entries}, SECONDARY_KEYS)
        live = load_rec06()["by_pair"]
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
