"""Catalog audit integration: current data and historic DATA40B checkpoint."""
import json
import unittest

from rec06_base_research_model import load_rec06, validate_research
from tools.audit_data40a_catalog import measure, priority_gap_inventory
from tools.audit_rec11_evidence import read


class Data40aCatalogAuditTest(unittest.TestCase):
    def test_live_catalog_measurement(self):
        report = measure()
        full = report["global"]
        pairs = report["pairs"]
        self.assertEqual(full["total"], report["base_count"] * report["destination_count"])
        self.assertEqual(len(pairs), full["total"])
        self.assertEqual(len({(p["base_id"], p["destination_id"]) for p in pairs}), full["total"])
        self.assertEqual(full["documented"], sum(p["documented"] for p in pairs))
        self.assertEqual(full["usable"], sum(p["usable"] for p in pairs))
        self.assertTrue(all(not p["usable"] or p["documented"] for p in pairs))
        for field in ("total", "documented", "usable"):
            self.assertEqual(full[field], sum(b[field] for b in report["bases"]))
            self.assertEqual(full[field], sum(d[field] for d in report["destinations"]))
            self.assertEqual(full[field], report["priority_destinations"][field] + report["other_destinations"][field])
        # Historical checkpoint is applicable only to this exact REC06 key set
        # and catalog size; subsequent expansion must not pin live totals.
        audit = read("data40b_regional_research_2026_11.json")
        baseline = validate_research(read(audit["baseline_snapshot"]))
        expected_keys = set(baseline["by_pair"]) | {
            (p["base_id"], p["destination_id"]) for p in audit["additions"]
        }
        expected = audit["expected"]
        if set(load_rec06()["by_pair"]) == expected_keys and full["total"] == expected["total"]:
            self.assertEqual(full["documented"], expected["documented"])
            self.assertEqual(full["usable"], expected["assessed"])
        gaps = priority_gap_inventory(report)
        self.assertEqual(gaps["missing"], gaps["total"] - gaps["usable"])
        self.assertEqual(sum(gaps["by_outcome"].values()), gaps["missing"])
        self.assertTrue(all(not r["usable"] for r in gaps["gaps"]))
        print("DATA44C_PRIORITY_GAPS", json.dumps(gaps, ensure_ascii=False, sort_keys=True))
        print("DATA40A_REVALIDATION", json.dumps({
            "global": full, "priority": report["priority_destinations"],
            "other": report["other_destinations"],
        }, sort_keys=True))

    def test_priority_gap_inventory_includes_documented_unusable_not_usable(self):
        report = {
            "bases": [{"id": "a", "priority_usable": 1}, {"id": "b", "priority_usable": 0}],
            "destinations": [{"id": "p", "priority": True}, {"id": "q", "priority": True},
                             {"id": "z", "priority": False}],
            "priority_destinations": {"total": 4, "usable": 1},
            "pairs": [
                {"base_id": b, "destination_id": d, "usable": u,
                 "documented": doc, "outcome": outcome}
                for b, d, u, doc, outcome in (
                    ("a", "p", True, True, "nonrail"),
                    ("a", "q", False, True, "disputed"),
                    ("b", "p", False, False, "unknown"),
                    ("b", "q", False, False, "unknown"),
                    ("b", "z", False, False, "unknown"),
                )
            ],
        }
        result = priority_gap_inventory(report)
        self.assertEqual(result["goal_80_percent"], 4)
        self.assertEqual(result["remaining_to_goal"], 3)
        self.assertEqual([(r["base_id"], r["destination_id"]) for r in result["gaps"]],
                         [("b", "p"), ("b", "q"), ("a", "q")])
        self.assertEqual(result["by_outcome"], {"unknown": 2, "disputed": 1})
        report["pairs"].pop(2)
        with self.assertRaises(ValueError):
            priority_gap_inventory(report)
