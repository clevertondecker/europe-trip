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
    ("thionville", "riquewihr"),
    ("reims", "vianden"),
    ("reims", "riquewihr"),
    ("trier", "colmar"),
    ("offenburg", "belfort"),
    ("namur", "basel"),
    ("esch", "basel"),
    ("haguenau", "freiburg"),
    ("besancon", "obernai"),
    ("reims", "freiburg"),
    ("liege", "freiburg"),
    ("trier", "belfort"),
    ("liege", "belfort"),
    ("esch", "colmar"),
    ("esch", "freiburg"),
    ("liege", "obernai"),
    ("trier", "obernai"),
    ("le_mans", "freiburg"),
}

class Data44cAdmissionsTest(unittest.TestCase):
    def test_priority_delta_and_preservation(self):
        assert_priority_delta_and_preservation(self, set(), SECONDARY_KEYS, "DATA44C_COVERAGE")

    def test_minimum_comparison_and_projection_parity(self):
        assert_minimum_comparison_and_projection_parity(self, set(), SECONDARY_KEYS)

    def test_manifest_matches_active_records(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data44c_priority_admissions_2026_12.json").read_text(encoding="utf-8"))
        entries = manifest["admissions"]
        self.assertEqual(len(entries), len(SECONDARY_KEYS))
        self.assertEqual({(e["base_id"], e["destination_id"]) for e in entries}, SECONDARY_KEYS)
        live = load_rec06()["by_pair"]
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
