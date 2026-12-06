"""DATA50B2 Namur: four rail references, three net assessed pairs."""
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

EXPECTED = {"basel": 364, "obernai": 308, "belfort": 370, "interlaken": 516}
KEYS = {("namur", dest) for dest in EXPECTED}


class Data50b2NamurAdmissionTest(unittest.TestCase):
    def test_exact_projection_delta(self):
        live = load_rec06()
        prior = deepcopy(live)
        entries = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data50b2_namur_admissions_2026_12.json").read_text())["admissions"]
        self.assertEqual(len(entries), 4)
        self.assertEqual({(e["record"]["base_id"], e["record"]["destination_id"]) for e in entries}, KEYS)
        for entry in entries:
            row = entry["record"]
            key = row["base_id"], row["destination_id"]
            self.assertEqual(prior["by_pair"].pop(key), row)
            if key[1] == "basel":
                self.assertEqual(entry["original"]["kind"], "secondary_complete_option")
                self.assertEqual((entry["original"]["base_id"], entry["original"]["destination_id"]), key)
                prior["by_pair"][key] = entry["original"]
            else:
                self.assertIsNone(entry["original"])
            detail = composed_rail_detail(row)
            self.assertEqual(row["duration_min"], EXPECTED[key[1]])
            self.assertEqual([leg["capture_id"] for leg in detail["legs"]], entry["capture_ids"])
            self.assertEqual([c["wait_min"] for c in detail["connections"]], entry["wait_minutes"])
            self.assertEqual(detail["connections"][0]["wait_min"], 26)
            self.assertFalse(detail["operation_verified"] or row["valid_for_2027"] or row["return_verified"])
        old = build_coverage_view(projection_options={"rec06_overlay": prior})
        new = build_coverage_view(projection_options={"rec06_overlay": live})
        self.assertEqual(set(old["pairs"]), set(new["pairs"]))
        self.assertEqual({k for k in old["pairs"] if old["pairs"][k] != new["pairs"][k]}, KEYS)
        for ids in ([*MUST, *INTERESTED], [r["id"] for r in new["destinations"]]):
            before, after = report(old, ids), report(new, ids)
            a = {r["id"]: r for r in before["bases"]}
            b = {r["id"]: r for r in after["bases"]}
            for base in a:
                if base != "namur":
                    self.assertEqual(a[base], b[base])
                else:
                    self.assertEqual(b[base]["timed"] - a[base]["timed"], 4)
                    self.assertEqual(b[base]["usable_rail_count"] - a[base]["usable_rail_count"], 4)
                    self.assertEqual(b[base]["eligible"], a[base]["eligible"])
            print("DATA50B2_NAMUR_DELTA", json.dumps({"scope_size": len(ids),
                "before": a["namur"]["timed"], "after": b["namur"]["timed"],
                "eligible": b["namur"]["eligible"]}), flush=True)
        calculate, _, _, _, _ = projection_context([*MUST, *INTERESTED])
        before, after = calculate(prior), calculate(live)
        for base, c in before.items():
            q = after[base]["qualification"]
            self.assertEqual(c["minimum_comparable_destination_ids"], after[base]["minimum_comparable_destination_ids"])
            self.assertEqual(c["weighted_minimum_oneway"], after[base]["weighted_minimum_oneway"])
            if base != "namur":
                self.assertEqual(c["qualification"], q)
            else:
                self.assertEqual(q["assessed"]["numerator"] - c["qualification"]["assessed"]["numerator"], 3)
                self.assertIn("basel", c["qualification"]["integral_other_minutes"])
                for dest in EXPECTED:
                    self.assertIn(dest, q["rail_ids"])
                    cell = after[base]["evidence"][dest]
                    self.assertTrue(usable_time(cell))
                    self.assertFalse(cell["comparison_minimum_eligible"])
                    self.assertEqual(classify_evidence(cell, q, dest)["level"], "C")

    def test_sncb_capture_rejects_mutations(self):
        row = load_rec06()["by_pair"]["namur", "basel"]
        evidence = json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text())
        for field, value in (("service", "IC 2108"), ("source_url", "https://example.org/fake.pdf"),
                             ("annual_calendar", {}), ("annual_sections", []),
                             ("calendar_note", "unreviewed"), ("annual_calendar_pages", [])):
            with self.subTest(field=field):
                altered = deepcopy(evidence)
                cap = next(c for c in altered["captures"] if c["id"] == "data50b2-nam-lux-2107")
                cap[field] = value
                with self.assertRaises(ValueError):
                    validate_composed_rail(row, altered)
