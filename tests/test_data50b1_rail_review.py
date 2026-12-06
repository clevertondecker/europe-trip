"""Review frozen DATA50A output without promoting candidate-only evidence."""
import json
import unittest
from pathlib import Path

from tools.data50a_mandatory_scan import DAY, PENDING

AUDIT = Path(__file__).resolve().parents[1] / "docs/audits/data50b1_rail_candidate_review_2026_12_06.json"


class Data50b1RailReviewTest(unittest.TestCase):
    def test_frozen_candidates_are_directional_and_advisory(self):
        data = json.loads(AUDIT.read_text(encoding="utf-8"))
        self.assertEqual(data["service_date"], DAY.isoformat())
        self.assertEqual(data["qualification_count"], 0)
        self.assertIs(data["production_data_modified"], False)
        self.assertEqual({r["label"] for r in data["runs"]},
                         {"mandatory", "germany_long", "germany_regional", "luxembourg", "belgium"})
        self.assertEqual(len(data["runs"]), 5)
        observed = set()
        sample_count = 0
        for run in data["runs"]:
            report = run["report"]
            self.assertEqual(report["service_date"], DAY.isoformat())
            self.assertEqual({tuple(p) for p in report["scope"]}, PENDING)
            self.assertEqual(report["promotion_count"], 0)
            feeds = report["feeds"] if run["label"] == "mandatory" else [report]
            for feed in feeds:
                self.assertRegex(feed["sha256"], r"^[0-9a-f]{64}$")
                self.assertTrue(feed["calendar"]["date_covered"])
                self.assertGreater(feed["calendar"]["active_services"], 0)
            candidates = (report["crossfeed_candidates"] + report["single_feed_candidates"]
                          if run["label"] == "mandatory" else report["candidates"])
            if run["label"] == "mandatory":
                self.assertFalse(report["direct_candidates"])
                self.assertIs(report["operationally_confirmed"], False)
            pairs = set()
            for c in candidates:
                pair = (c["base_id"], c["destination_id"])
                pairs.add(pair)
                sample_count += 1
                self.assertIn(pair, PENDING)
                self.assertEqual(c["service_date"], DAY.isoformat())
                self.assertEqual(c["status"], "candidate_only")
                self.assertIs(c["valid_for_2027"], False)
                self.assertIs(c["return_verified"], False)
                legs = c["legs"]
                self.assertIn(len(legs), (1, 2, 3))
                self.assertEqual(c["transfers"], len(legs) - 1)
                self.assertEqual(c["duration_seconds"],
                                 legs[-1]["arrival_seconds"] - legs[0]["departure_seconds"])
                self.assertEqual(len(c["connections"]), len(legs) - 1)
                for leg in legs:
                    self.assertLess(leg["departure_seconds"], leg["arrival_seconds"])
                    self.assertTrue(leg["origin_stop_id"] and leg["destination_stop_id"])
                for left, right, connection in zip(legs, legs[1:], c["connections"]):
                    self.assertEqual(connection["from_stop_id"], left["destination_stop_id"])
                    self.assertEqual(connection["to_stop_id"], right["origin_stop_id"])
                    self.assertEqual(connection["wait_seconds"],
                                     right["departure_seconds"] - left["arrival_seconds"])
                    self.assertGreaterEqual(connection["wait_seconds"], connection["minimum_seconds"])
                expected = "Interlaken West" if pair[1] == "interlaken" else "Obernai"
                self.assertEqual(legs[-1]["destination_stop"], expected)
            self.assertEqual(pairs, {tuple(p) for p in report["candidate_pairs"]})
            self.assertEqual(PENDING - pairs, {tuple(p) for p in report["unresolved_pairs"]})
            observed.update(pairs)
        self.assertEqual(sample_count, 6)
        self.assertEqual(len(observed), 5)
        self.assertEqual(len(PENDING - observed), 9)


if __name__ == "__main__":
    unittest.main()
