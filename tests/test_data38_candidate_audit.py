import json
import unittest
from pathlib import Path

from rec06_base_research_model import validate_research

AUDITS = Path(__file__).resolve().parents[1] / "docs/audits"


class Data38CandidateAuditTests(unittest.TestCase):
    def test_inventory_and_research_boundary(self):
        report = json.loads((AUDITS / "data38_candidate_review_2026_11.json").read_text())
        baseline = json.loads((AUDITS / "data37_batch_research_2026_11.json").read_text())
        rows = report["rows"]
        pairs = {(r["base_id"], r["destination_id"]) for r in rows}
        pending = {(r["base_id"], r["destination_id"]) for r in baseline["pending"]}
        recovered = {(r["base_id"], r["destination_id"]) for r in baseline["reconciliations"]}
        self.assertEqual(report["baseline"], baseline["expected_totals"])
        self.assertEqual(len(pairs), len(rows))
        self.assertEqual(len(rows), report["integrity"]["pairs"])
        self.assertTrue(pairs <= pending - recovered)
        self.assertEqual(sum(r["single_network_min"] is not None for r in rows), 21)
        self.assertEqual(sum(len(r["services"]) for r in rows), 79)
        self.assertEqual(sum(r["external_status"] == "potential_disruption" for r in rows), 12)
        self.assertEqual(sum(r["promoted"] for r in rows), report["promotion_count"])
        self.assertEqual(report["promotion_count"], 0)
        for row in rows:
            self.assertEqual(row["integrity"], "export_verified")
            self.assertFalse(row["return_verified"])
            self.assertFalse(row["valid_for_2027"])
            self.assertIn(row["external_status"], {"potential_disruption", "partial", "pending"})
            self.assertGreater(row["duration_min"], 0)
            self.assertTrue(set(row["source_ids"]) <= report["sources"].keys())
            if row["external_status"] == "potential_disruption":
                self.assertEqual(row["destination_id"], "interlaken")
                self.assertIn("ic61", row["source_ids"])
            if row["external_status"] == "pending":
                self.assertFalse(row["source_ids"])

    def test_baseline_snapshot_is_valid(self):
        snapshot = validate_research(json.loads((AUDITS / "data37_rec06_snapshot_2026_11.json").read_text()))
        self.assertEqual(len(snapshot["by_pair"]), 108)
