"""Historical DATA39B audit invariants; not a second routing engine."""
import json
import unittest
from collections import Counter
from pathlib import Path

AUDITS = Path(__file__).resolve().parents[1] / "docs/audits"


class Data39bReplayAuditTest(unittest.TestCase):
    def test_fifth_scan_recovery_and_counts(self):
        read = lambda n: json.loads((AUDITS / n).read_text())
        a = read("data39b_fifth_scan_2026_11.json")
        third = read("data39b_third_scan_2026_11.json")
        fourth = read("data39b_fourth_scan_2026_11.json")
        def pairs(rows):
            return {(r["base_id"], r["destination_id"]) for r in rows}
        prior = pairs([r for r in third["rows"] if r["status"] != "rejected_homonym"])
        current = pairs(a["rows"])
        self.assertEqual(len(current), len(a["rows"]))
        self.assertEqual(current - prior, {tuple(p) for p in a["new_pairs"]})
        self.assertFalse(prior - current)
        self.assertNotIn(("rennes", "belfort"), current)
        self.assertEqual({tuple(p) for p in a["recovered_pairs"]}, pairs(fourth["lost_pairs"]))
        self.assertTrue(pairs(fourth["lost_pairs"]) <= current)
        reports = [dict(zip(a["artifact_columns"], r)) for r in a["artifacts"]]
        self.assertEqual(len(reports), 12)
        self.assertEqual(len({(r["feed"], r["date"]) for r in reports}), len(reports))
        ids = {r["artifact_id"] for r in reports}
        self.assertEqual(len(ids), len(reports))
        counts = Counter()
        for row in a["rows"]:
            self.assertFalse(row["promoted"] or row["valid_for_2027"] or row["return_verified"])
            self.assertEqual(len({s[0] for s in row["samples"]}), len(row["samples"]))
            for artifact, duration in row["samples"]:
                self.assertIn(artifact, ids)
                self.assertGreater(duration, 0)
                counts[artifact] += 1
        for report in reports:
            self.assertEqual(counts[report["artifact_id"]], report["research_pairs"])
        self.assertEqual(sum(counts.values()), a["summary"]["research_occurrences"])
        self.assertEqual(len(current), a["summary"]["distinct_research"])
        self.assertEqual(sum(len(r["artifact_ids"]) for r in a["controls"]), a["summary"]["control_occurrences"])
        self.assertEqual(a["promotion_count"], 0)

    def test_castle_evidence_stays_candidate_only(self):
        a = json.loads((AUDITS / "data39b_fifth_scan_2026_11.json").read_text())
        new = {tuple(p) for p in a["new_pairs"]}
        self.assertEqual(new, {(r["base_id"], r["destination_id"]) for r in a["castle_reviews"]})
        for r in a["castle_reviews"]:
            legs = r["legs"]
            self.assertFalse(r["promoted"] or r["valid_for_2027"] or r["return_verified"])
            self.assertEqual(r["duration_min"] * 60, legs[-1]["arrival_seconds"] - legs[0]["departure_seconds"])
            self.assertEqual(legs[-1]["destination_stop_id"], "CG67:2187A")
            self.assertEqual(legs[-1]["origin_stop_id"], "CG67:2089A")
            self.assertEqual(legs[-1]["arrival_seconds"] - legs[-1]["departure_seconds"], 1800)
            self.assertEqual(legs[-2]["destination_stop_id"], "SNCF:OCETrainTER87214056")
            self.assertEqual(r["transfer_wait_seconds"], [b["departure_seconds"]-c["arrival_seconds"] for c,b in zip(legs,legs[1:])])
            self.assertTrue(all(t >= 1200 for t in r["transfer_wait_seconds"]))
            self.assertTrue(all(e["table_date"] != r["service_date"] for e in r["external"]))
