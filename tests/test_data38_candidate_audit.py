import json
import unittest
from pathlib import Path

from rec06_base_research_model import validate_research
from test_data37_reconciliation import projection_context, totals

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

    def test_historical_matrix_matches_baseline_without_promotions(self):
        audit = json.loads((AUDITS / "data37_batch_research_2026_11.json").read_text())
        snapshot = validate_research(json.loads((AUDITS / "data37_rec06_snapshot_2026_11.json").read_text()))
        live = validate_research(json.loads((AUDITS / "data37_rec06_snapshot_2026_11.json").read_text()))
        calculate, _, _, _, _ = projection_context(audit["scope"])
        before, after = calculate(snapshot), calculate(live)
        expected = audit["expected_totals"]
        self.assertEqual(set(before), set(after))
        self.assertEqual(len(after) * len(audit["scope"]), expected["denominator"])
        self.assertEqual(totals(after), {k: expected[k] for k in ("documented", "assessed")})
        self.assertEqual(totals(before), totals(after))
        self.assertEqual(live["by_pair"], snapshot["by_pair"])
        self.assertEqual(live["housing"], snapshot["housing"])
        self.assertEqual(live["urban"], snapshot["urban"])
        for base in before:
            self.assertEqual(after[base]["evidence"], before[base]["evidence"], base)
            self.assertEqual(after[base]["qualification"], before[base]["qualification"], base)
        print("DATA38_HISTORICAL_RESULT", json.dumps(expected))

    def test_new_sample_inventory_matches_export_digest_and_deltas(self):
        import hashlib
        report = json.loads((AUDITS / "data38_sample_comparison_2026_11.json").read_text())
        original = json.loads((AUDITS / "data38_candidate_review_2026_11.json").read_text())
        old = {(r["base_id"], r["destination_id"]): r["duration_min"] for r in original["rows"]}
        self.assertEqual(report["baseline"], original["baseline"])
        self.assertEqual(report["promotion_count"], 0)
        def duration(legs):
            return legs[-1][5] - legs[0][4]
        by_day = []
        for sample in report["samples"]:
            rows = sample["rows"]
            encoded = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), sample["rows_sha256"])
            pairs = {(r[0], r[1]): r for r in rows}
            self.assertEqual(len(pairs), len(rows))
            self.assertEqual(len(rows), sample["candidate_pairs"])
            self.assertEqual(sum(r[3] is not None for r in rows), sample["single_network_alternatives"])
            self.assertEqual(sample["external_review"], "pending_for_all_rows")
            self.assertEqual(sample["promotion_count"], 0)
            for b, d, legs, alt, flags in rows:
                for journey in (legs, alt):
                    if journey is None:
                        continue
                    self.assertTrue(1 <= len(journey) <= 3)
                    self.assertTrue(all(x[4] < x[5] for x in journey))
                    waits = [right[4]-left[5] for left, right in zip(journey, journey[1:])]
                    self.assertTrue(all(20 <= w <= 180 for w in waits))
                    self.assertEqual(duration(journey), sum(x[5]-x[4] for x in journey)+sum(waits))
                self.assertEqual(len({l[0] for l in legs}), 2)
                if alt is not None:
                    self.assertEqual(len({l[0] for l in alt}), 1)
                    if duration(alt) < duration(legs):
                        self.assertIn("better_single_network_sample", flags)
                if d == "interlaken":
                    self.assertEqual(legs[-1][3], "Interlaken West")
            by_day.append(pairs)
        union = set(old).union(*(set(pairs) for pairs in by_day))
        self.assertEqual(len(union), report["distinct_pairs"])
        self.assertEqual(set(by_day[0]), set(old))
        self.assertEqual(set(by_day[1])-set(old), {("angers","freiburg"),("le_mans","freiburg")})
        self.assertEqual(set(old)-set(by_day[1]), {("le_mans","belfort"),("le_mans","interlaken")})
        self.assertEqual(len(report["deltas"]), len(union))
        self.assertEqual({tuple(x["pair"]) for x in report["deltas"]}, union)
        for item in report["deltas"]:
            key = tuple(item["pair"])
            self.assertEqual(item["original_min"], old.get(key))
            for value, pairs in zip(item["samples"], by_day):
                row = pairs.get(key)
                if row is None:
                    self.assertIsNone(value)
                    continue
                cross = duration(row[2])
                single = duration(row[3]) if row[3] else None
                self.assertEqual(value, {"cross": cross, "single": single,
                    "prefer_single": single is not None and single < cross})
