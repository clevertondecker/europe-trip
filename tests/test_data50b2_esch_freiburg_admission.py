"""DATA50B2: Freiburg replaces the retained integral bus reference."""
import json
import unittest
from copy import deepcopy
from datetime import date
from pathlib import Path

from rec06_base_research_model import DATA, load_rec06, composed_rail_detail
from rec06_composed_rail import validate_composed_rail, _validate_capture
from rec10_recommendation_policy import usable_time
from rec11_evidence_model import classify_evidence
from ux132_research_coverage_model import build_coverage_view
from tools.data50b2_coverage_audit import report
from tools.audit_rec12_recommendations import MUST, INTERESTED
from test_data37_reconciliation import projection_context

KEYS = {("esch", "freiburg")}

class Data50b2FreiburgAdmissionTest(unittest.TestCase):
    def test_evidence_and_exact_projection_delta(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data50b2_esch_freiburg_admission_2026_12.json").read_text())
        live = load_rec06()
        prior = deepcopy(live)
        self.assertEqual(len(manifest["admissions"]), 1)
        entry = manifest["admissions"][0]
        self.assertEqual(entry["original"]["kind"], "secondary_complete_option")
        self.assertEqual((entry["original"]["base_id"], entry["original"]["destination_id"]), ("esch", "freiburg"))
        prior["by_pair"]["esch", "freiburg"] = entry["original"]
        self.assertEqual({k for k in live["by_pair"] if live["by_pair"][k] != prior["by_pair"][k]}, KEYS)
        for entry in manifest["admissions"]:
            row = entry["record"]
            key = row["base_id"], row["destination_id"]
            self.assertEqual(live["by_pair"][key], row)
            self.assertEqual(row["duration_min"], 350)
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
                    self.assertEqual(b[base]["timed"] - a[base]["timed"], 1)
                    self.assertEqual(b[base]["usable_rail_count"] - a[base]["usable_rail_count"], 1)
                    self.assertEqual(b[base]["eligible"], a[base]["eligible"])
            print("DATA50B2_FREIBURG_DELTA", json.dumps({"scope_size": len(ids),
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
                for dest in ("freiburg",):
                    self.assertIn(dest, c["qualification"]["integral_other_minutes"])
                    self.assertIn(dest, after[base]["qualification"]["rail_ids"])
                    cell = after[base]["evidence"][dest]
                    self.assertTrue(usable_time(cell))
                    self.assertFalse(cell["comparison_minimum_eligible"])
                    self.assertEqual(classify_evidence(cell, after[base]["qualification"], dest)["level"], "C")

    def test_mode_binding_rejects_mutations(self):
        row = load_rec06()["by_pair"]["esch", "freiburg"]
        evidence = json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text())
        for field, value in (("service_number", "105"), ("page", True),
                             ("source_url", "https://example.org/fake.pdf"),
                             ("edition_valid_from", "2026-06-14"), ("arrival", "15:53")):
            with self.subTest(field=field):
                altered = deepcopy(evidence)
                cap = next(c for c in altered["captures"] if c["id"] == "data50b2-bas-frei-104")
                cap["rail_mode_evidence"][field] = value
                with self.assertRaises(ValueError):
                    validate_composed_rail(row, altered)

    def test_consistent_clock_mutations_cannot_escape_reviewed_mode_binding(self):
        evidence = json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text())
        capture = next(c for c in evidence["captures"] if c["id"] == "data50b2-bas-frei-104")
        service_day = date.fromisoformat(capture["service_date"])
        checked = date.fromisoformat(capture["checked_at"])
        # Test the capture directly, so a mismatch in the parent journey
        # cannot mask a weakness in the capture validator.
        _validate_capture(capture, service_day, checked)
        for departure, arrival, elapsed in (("15:17", "15:52", 35),
                                            ("15:16", "15:53", 37),
                                            ("15:26", "15:52", 26)):
            with self.subTest(departure=departure, arrival=arrival):
                altered = deepcopy(capture)
                altered["stops"][0]["clock"] = departure
                altered["stops"][-1]["clock"] = arrival
                altered["direct_option"].update(departure=departure,
                                                arrival=arrival, duration_min=elapsed)
                with self.assertRaises(ValueError):
                    _validate_capture(altered, service_day, checked)
