"""Offline pilot: exact endpoints, directional sample sums and unknown local access."""
import json
import unittest
from copy import deepcopy
from pathlib import Path
from tools.data49b_gtfs_pilot import compare_pilot


class Data49bPilotTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("docs/audits/data49b_strasbourg_obernai_pilot_2026_12.json").read_text())

    def test_sample_comparison_and_no_mutation(self):
        original = deepcopy(self.data)
        result = compare_pilot(self.data)
        rows = {r["base_id"]: r["strategies"] for r in result["rows"]}
        for base, expected in (("mulhouse", [310, 186, 183]), ("colmar", [217, 142, 134])):
            self.assertEqual([rows[base][s]["sample_sum_min"] for s in ("individual","grouped","reverse")], expected)
            self.assertEqual([rows[base][s]["intercity_legs"] for s in ("individual","grouped","reverse")], [4,3,3])
        self.assertTrue(all(s["sample_sum_min"] is None for s in rows["strasbourg"].values()))
        self.assertFalse(result["operationally_confirmed"])
        self.assertFalse(result["ranking_modified"])
        self.assertEqual(result["promotion_count"], 0)
        self.assertEqual(self.data, original)

    def test_missing_reverse_is_not_inferred(self):
        self.data["observations"] = [o for o in self.data["observations"]
                                     if (o["origin"],o["destination"]) != ("obernai","strasbourg")]
        result = compare_pilot(self.data)
        self.assertIsNone(result["rows"][0]["strategies"]["reverse"]["sample_sum_min"])

    def test_reject_changed_archive_provenance_and_repeated_trip(self):
        wrong = deepcopy(self.data)
        wrong["sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError,"incompatible pilot source/date"):
            compare_pilot(wrong)
        wrong = deepcopy(self.data)
        wrong["source_url"] = "https://example.test/other"
        with self.assertRaises(ValueError):
            compare_pilot(wrong)
        wrong = deepcopy(self.data)
        obs = next(o for o in wrong["observations"] if o["connections"])
        obs["legs"][1]["trip_id"] = obs["legs"][0]["trip_id"]
        with self.assertRaises(ValueError):
            compare_pilot(wrong)

    def test_reject_consistent_but_unreviewed_transfer_station(self):
        wrong = deepcopy(self.data)
        obs = next(o for o in wrong["observations"] if o["connections"])
        other = "StopPoint:OCETrain TER-unknown"
        obs["legs"][0]["destination_stop_id"] = other
        obs["legs"][1]["origin_stop_id"] = other
        obs["connections"][0]["from_stop_id"] = other
        obs["connections"][0]["to_stop_id"] = other
        with self.assertRaisesRegex(ValueError,"incompatible transfer"):
            compare_pilot(wrong)

    def test_reject_mixed_endpoint_and_transfer(self):
        wrong = deepcopy(self.data)
        wrong["observations"][0]["legs"][0]["destination_stop_id"] = "other"
        with self.assertRaises(ValueError):
            compare_pilot(wrong)
        wrong = deepcopy(self.data)
        obs = next(o for o in wrong["observations"] if o["connections"])
        obs["connections"][0]["wait_seconds"] = 0
        with self.assertRaises(ValueError):
            compare_pilot(wrong)
