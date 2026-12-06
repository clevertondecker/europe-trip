"""Additive DATA50B2 mandatory destination admissions, preserve all other pairs."""
import json
import unittest
from copy import deepcopy
from pathlib import Path
from rec06_base_research_model import load_rec06, composed_rail_detail
from ux132_research_coverage_model import build_coverage_view
from tools.data50b2_coverage_audit import report
from tools.audit_rec12_recommendations import MUST, INTERESTED
from test_data37_reconciliation import projection_context
from rec11_evidence_model import classify_evidence

KEYS = {("esch", "obernai"), ("esch", "interlaken")}

class Data50b2MandatoryTest(unittest.TestCase):
    def test_exact_delta(self):
        live = load_rec06()
        prior = deepcopy(live)
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data50b2_esch_mandatory_admissions_2026_12.json").read_text())
        self.assertEqual({(e["record"]["base_id"], e["record"]["destination_id"])
                          for e in manifest["admissions"]}, KEYS)
        for entry in manifest["admissions"]:
            row = entry["record"]
            key = row["base_id"], row["destination_id"]
            self.assertIsNone(entry["original"])
            self.assertEqual(prior["by_pair"].pop(key), row)
            detail = composed_rail_detail(row)
            self.assertEqual(row["duration_min"], {"obernai": 232, "interlaken": 440}[key[1]])
            self.assertEqual([c["wait_min"] for c in detail["connections"]], entry["wait_minutes"])
            self.assertFalse(detail["operation_verified"] or row["valid_for_2027"] or row["return_verified"])
        old = build_coverage_view(projection_options={"rec06_overlay": prior})
        new = build_coverage_view(projection_options={"rec06_overlay": live})
        self.assertEqual(set(old["pairs"]), set(new["pairs"]))
        self.assertEqual({k for k in old["pairs"] if old["pairs"][k] != new["pairs"][k]}, KEYS)
        for ids in ([*MUST, *INTERESTED], [r["id"] for r in new["destinations"]]):
            b = report(old, ids)
            a = report(new, ids)
            before = next(r for r in b["bases"] if r["id"] == "esch")
            after = next(r for r in a["bases"] if r["id"] == "esch")
            self.assertEqual(after["timed"] - before["timed"], 2)
            self.assertEqual(after["usable_rail_count"] - before["usable_rail_count"], 2)
            self.assertEqual(before["eligible"], after["eligible"])
            print("DATA50B2_MANDATORY_DELTA", json.dumps({"scope_size": len(ids),
                "before": before["timed"], "after": after["timed"],
                "eligible": after["eligible"]}), flush=True)
        calculate, _, _, _, _ = projection_context([*MUST, *INTERESTED])
        before, after = calculate(prior), calculate(live)
        for base, c in before.items():
            q = after[base]["qualification"]
            self.assertEqual(c["minimum_comparable_destination_ids"], after[base]["minimum_comparable_destination_ids"])
            self.assertEqual(c["weighted_minimum_oneway"], after[base]["weighted_minimum_oneway"])
            if base != "esch":
                self.assertEqual(c["qualification"], q)
            else:
                self.assertEqual(q["assessed"]["numerator"] - c["qualification"]["assessed"]["numerator"], 2)
                for dest in ("obernai", "interlaken"):
                    self.assertIn(dest, q["rail_ids"])
                    cell = after[base]["evidence"][dest]
                    self.assertFalse(cell["comparison_minimum_eligible"])
                    self.assertEqual(classify_evidence(cell, q, dest)["level"], "C")
