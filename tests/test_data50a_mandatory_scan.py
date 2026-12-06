"""Regression tests for DATA50A advisory mixed-feed endpoint separation."""
import unittest
from unittest.mock import patch

from tools.data50a_mandatory_scan import DAY, crossfeed_by_endpoint


class Data50aMandatoryScanTest(unittest.TestCase):
    def test_crossfeed_keeps_both_interlaken_stations(self):
        def leg(destination_id, destination_stop):
            return {"destination_id": destination_id, "destination_stop": destination_stop}

        ost = leg("interlaken", "Interlaken Ost")
        west = leg("interlaken", "Interlaken West")
        hub = leg("basel", "Basel SBB")
        scans = [{"feed": "swiss", "segments": [ost, west, hub]},
                 {"feed": "sncf", "segments": [hub]}]
        calls = []

        def join(inputs, pairs, day):
            self.assertEqual(day, DAY)
            calls.append((inputs, pairs))
            if ("kehl", "interlaken") not in pairs:
                return []
            endpoints = [l for l in inputs[0]["segments"] if l["destination_id"] == "interlaken"]
            self.assertEqual(len(endpoints), 1)
            self.assertIn(hub, inputs[0]["segments"])
            return [{"base_id": "kehl", "destination_id": "interlaken", "legs": endpoints}]

        with patch("tools.data50a_mandatory_scan.join_segments", side_effect=join):
            results = crossfeed_by_endpoint(scans)

        self.assertEqual([r["legs"][-1]["destination_stop"] for r in results],
                         ["Interlaken Ost", "Interlaken West"])
        self.assertEqual(len(calls), 3)
        self.assertEqual(scans[0]["segments"], [ost, west, hub])

    def test_rejects_unexpected_endpoint_from_join(self):
        unexpected = {"legs": [{"destination_stop": "Interlaken West"}]}
        with patch("tools.data50a_mandatory_scan.join_segments", side_effect=[[], [unexpected]]):
            with self.assertRaisesRegex(ValueError, "Crossfeed endpoint mismatch"):
                crossfeed_by_endpoint([{"segments": []}])


if __name__ == "__main__":
    unittest.main()
