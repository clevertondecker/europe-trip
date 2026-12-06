"""Regression tests for DATA50A advisory mixed-feed endpoint separation."""
import io
import zipfile
import unittest
from unittest.mock import patch

from tools.data50a_mandatory_scan import DAY, crossfeed_by_endpoint
from tools.data37_crossfeed_candidates import calendar_metadata
from tools.data37_gtfs_candidates import rows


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

    def test_padded_calendar_dates_preserve_identifiers(self):
        with zipfile.ZipFile(io.BytesIO(), "w") as archive:
            archive.writestr("calendar.txt",
                "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
                " service-a,1,1,1,1,1,1,1, 20261201,20261231 \n")
            archive.writestr("calendar_dates.txt",
                "service_id,date,exception_type\n service-b, 20261206 ,1\n")
            archive.writestr("feed_info.txt",
                "feed_start_date,feed_end_date\n 20261201,20261231 \n")
            archive.writestr("stops.txt", "stop_id,stop_name\n stop-a,Test\n")
            calendar = calendar_metadata(archive, DAY)
            self.assertTrue(calendar["date_covered"])
            self.assertEqual(calendar["active_services"], 2)
            self.assertEqual(calendar["calendar_start"], "2026-12-01")
            self.assertEqual(next(rows(archive, "stops.txt"))["stop_id"], " stop-a")
            self.assertEqual(next(rows(archive, "calendar.txt"))["service_id"], " service-a")

    def test_rejects_unexpected_endpoint_from_join(self):
        unexpected = {"legs": [{"destination_stop": "Interlaken West"}]}
        with patch("tools.data50a_mandatory_scan.join_segments", side_effect=[[], [unexpected]]):
            with self.assertRaisesRegex(ValueError, "Crossfeed endpoint mismatch"):
                crossfeed_by_endpoint([{"segments": []}])


if __name__ == "__main__":
    unittest.main()
