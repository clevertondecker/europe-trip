"""DATA50B2: two rail references replace retained integral bus options."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from rec06_base_research_model import DATA, load_rec06, composed_rail_detail
from rec06_composed_rail import validate_composed_rail
from rec10_recommendation_policy import usable_time
from rec11_evidence_model import classify_evidence
from ux132_research_coverage_model import build_coverage_view
from tools.data50b2_coverage_audit import report
from tools.audit_rec12_recommendations import MUST, INTERESTED
from test_data37_reconciliation import projection_context
from composed_admission_assertions import data50b2_historical_pairs

KEYS = {("esch", "basel"), ("esch", "colmar")}

class Data50b2EschAdmissionTest(unittest.TestCase):
    def test_evidence_and_exact_projection_delta(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data50b2_esch_rail_admissions_2026_12.json").read_text())
        live = load_rec06()
        prior = deepcopy(live)
        prior["by_pair"] = data50b2_historical_pairs(self, live["by_pair"])
        self.assertEqual({k for k in live["by_pair"] if live["by_pair"][k] != prior["by_pair"][k]}, KEYS)
        for entry in manifest["admissions"]:
            row = entry["record"]
            key = row["base_id"], row["destination_id"]
            self.assertEqual(live["by_pair"][key], row)
            self.assertEqual(row["duration_min"], {"basel": 288, "colmar": 229}[key[1]])
            detail = composed_rail_detail(row)
            self.assertEqual([leg["capture_id"] for leg in detail["legs"]], entry["capture_ids"])
            self.assertEqual([c["wait_min"] for c in detail["connections"]], entry["wait_minutes"])
            self.assertEqual(detail["connections"][0]["wait_min"], 45)
            self.assertFalse(row["return_verified"] or row["valid_for_2027"] or detail["operation_verified"])
        old = build_coverage_view(projection_options={"rec06_overlay": prior})
        new = build_coverage_view(projection_options={"rec06_overlay": live})
        self.assertEqual(set(old["pairs"]), set(new["pairs"]))
        self.assertEqual({k for k in old["pairs"] if old["pairs"][k] != new["pairs"][k]}, KEYS)
        for ids in ([*MUST, *INTERESTED], [r["id"] for r in new["destinations"]]):
            before, after = report(old, ids), report(new, ids)
            a = {r["id"]: r for r in before["bases"]}
            b = {r["id"]: r for r in after["bases"]}
            for base in a:
                if base != "esch":
                    self.assertEqual(a[base], b[base])
                else:
                    self.assertEqual(b[base]["timed"] - a[base]["timed"], 2)
                    self.assertEqual(b[base]["usable_rail_count"] - a[base]["usable_rail_count"], 2)
                    self.assertEqual(b[base]["eligible"], a[base]["eligible"])
            print("DATA50B2_ESCH_DELTA", json.dumps({"scope_size": len(ids),
                "before": a["esch"]["timed"], "after": b["esch"]["timed"],
                "eligible": b["esch"]["eligible"]}), flush=True)
        calculate, _, _, _, _ = projection_context([*MUST, *INTERESTED])
        before, after = calculate(prior), calculate(live)
        for base, c in before.items():
            self.assertEqual(c["minimum_comparable_destination_ids"], after[base]["minimum_comparable_destination_ids"])
            self.assertEqual(c["weighted_minimum_oneway"], after[base]["weighted_minimum_oneway"])
            self.assertEqual(c["qualification"]["assessed"]["numerator"], after[base]["qualification"]["assessed"]["numerator"])
            if base != "esch":
                self.assertEqual(c["qualification"], after[base]["qualification"])
            else:
                for dest in ("basel", "colmar"):
                    self.assertIn(dest, c["qualification"]["integral_other_minutes"])
                    self.assertIn(dest, after[base]["qualification"]["rail_ids"])
                    cell = after[base]["evidence"][dest]
                    self.assertTrue(usable_time(cell))
                    self.assertFalse(cell["comparison_minimum_eligible"])
                    self.assertEqual(classify_evidence(cell, after[base]["qualification"], dest)["level"], "C")

    def test_cfl_capture_rejects_mutations(self):
        row = load_rec06()["by_pair"]["esch", "basel"]
        evidence = json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text())
        for field, value in (("service", "RB 6886"), ("source_url", "https://example.org/fake.pdf"),
                             ("annual_calendar", {}), ("annual_sections", []),
                             ("calendar_note", "unreviewed"), ("annual_calendar_pages", [])):
            with self.subTest(field=field):
                altered = deepcopy(evidence)
                cap = next(c for c in altered["captures"] if c["id"] == "data50b2-esch-lux-rb6885")
                cap[field] = value
                with self.assertRaises(ValueError):
                    validate_composed_rail(row, altered)
