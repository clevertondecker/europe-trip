"""DATA46A: replace an inconclusive reference without changing other pairs."""
import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data40a_catalog import measure


class Data46aDecisionResearchTest(unittest.TestCase):
    def test_replacement_and_effective_delta(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data46a_decision_research_2026_12.json").read_text(encoding="utf-8"))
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
        self.assertNotIn(("belfort", "vianden"), live["by_pair"])
        prior = copy.deepcopy(live)
        prior["by_pair"][key] = entry["original"]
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
