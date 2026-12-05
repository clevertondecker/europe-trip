"""Small synthetic capture tests; no network, no catalog mutation."""
import copy
import hashlib
import json
from urllib.parse import urlencode
import unittest

from tools.transitous_pilot import SOURCE, inspect_capture


class TransitousPilotTest(unittest.TestCase):
    def setUp(self):
        self.a = {"lat": 48.0, "lon": 8.0, "name": "Origin", "stopId": "a", "pickupType": "NORMAL"}
        self.b = {"lat": 47.0, "lon": 7.0, "name": "Destination", "stopId": "b", "dropoffType": "NORMAL"}
        self.leg = {"from": self.a, "to": self.b, "mode": "REGIONAL_RAIL",
                    "startTime": "2026-12-05T07:20:00Z", "endTime": "2026-12-05T08:20:00Z",
                    "duration": 3600, "agencyName": "Synthetic operator", "tripId": "synthetic",
                    "source": "synthetic.zip", "scheduled": True, "cancelled": False}
        self.row = {"startTime": self.leg["startTime"], "endTime": self.leg["endTime"],
                    "duration": 3600, "transfers": 0, "legs": [self.leg]}
        self.capture = {"from": self.a, "to": self.b, "itineraries": [self.row]}

    def inspect(self, **overrides):
        params = dict(base_id="a", destination_id="b", origin=self.a, destination=self.b,
                      query_time="2026-12-05T08:00:00+01:00", scope="centre_to_destination",
                      window_minutes=180)
        params.update(overrides)
        return inspect_capture(json.dumps(self.capture).encode(), **params)

    def test_duration_and_wait_are_distinct(self):
        report = self.inspect()
        item = report["itineraries"][0]
        self.assertEqual((item["elapsed_seconds"], item["wait_before_departure_seconds"],
                          item["arrival_from_query_seconds"]), (3600, 1200, 4800))
        self.assertEqual(report["shortest_returned_in_window_index"], 0)
        self.assertEqual(report["earliest_arrival_in_window_index"], 0)
        self.assertFalse(report["admission"])
        self.assertFalse(report["valid_for_2027"])

    def test_reject_wrong_query_endpoint(self):
        with self.assertRaisesRegex(ValueError, "endpoint mismatch"):
            self.inspect(destination={"lat": 46.0, "lon": 7.0})

    def test_reject_bad_leg_duration(self):
        self.leg["duration"] = 1
        report = self.inspect()
        self.assertEqual(report["validated_count"], 0)
        self.assertIsNone(report["shortest_returned_in_window_index"])
        self.assertIn("duration mismatch", report["rejected"][0]["reason"])

    def test_reject_missing_provenance_and_cancelled(self):
        second = copy.deepcopy(self.row)
        second["legs"][0]["cancelled"] = True
        del self.leg["source"]
        self.capture["itineraries"].append(second)
        report = self.inspect()
        self.assertEqual(len(report["rejected"]), 2)

    def test_reject_incomplete_endpoints(self):
        self.leg["to"] = {"lat": 46.0, "lon": 7.0}
        self.assertEqual(self.inspect()["validated_count"], 0)

    def test_window_and_no_result_are_not_no_service(self):
        report = self.inspect(window_minutes=10)
        self.assertEqual(report["validated_count"], 1)
        self.assertEqual(report["in_window_count"], 0)
        self.assertIsNone(report["earliest_arrival_in_window_index"])
        self.capture["itineraries"] = []
        self.assertEqual(self.inspect()["returned_count"], 0)

    def test_aerial_lift_and_recorded_query(self):
        self.leg["mode"] = "AERIAL_LIFT"
        raw = json.dumps(self.capture).encode()
        params = {"fromPlace":"48.0,8.0","toPlace":"47.0,7.0",
                  "time":"2026-12-05T08:00:00+01:00","transitModes":"AERIAL_LIFT"}
        metadata = {"request_url":SOURCE+"?"+urlencode(params), "http_status":200,
                    "captured_at":"2026-12-01T12:00:00+01:00",
                    "sha256":hashlib.sha256(raw).hexdigest()}
        report = self.inspect(capture_metadata=metadata)
        self.assertEqual(report["validated_count"],1)
        self.assertEqual(report["query_parameters"],{"transitModes":"AERIAL_LIFT"})
        params["toPlace"] = "46.0,7.0"
        metadata["request_url"] = SOURCE+"?"+urlencode(params)
        with self.assertRaisesRegex(ValueError,"detailed capture/query mismatch"):
            self.inspect(capture_metadata=metadata)

    def test_require_timezone(self):
        with self.assertRaisesRegex(ValueError, "offset"):
            self.inspect(query_time="2026-12-05T08:00:00")

    def test_distinguish_shortest_from_earliest(self):
        second = copy.deepcopy(self.row)
        second.update(startTime="2026-12-05T08:00:00Z", endTime="2026-12-05T08:50:00Z",
                      duration=3000)
        second["legs"][0].update(startTime=second["startTime"], endTime=second["endTime"],
                                  duration=3000)
        self.capture["itineraries"].append(second)
        report = self.inspect()
        self.assertEqual(report["shortest_returned_in_window_index"], 1)
        self.assertEqual(report["earliest_arrival_in_window_index"], 0)


    def two_services(self, *, same_trip=False, interline=None, transfers=0):
        midpoint = {"lat":47.5,"lon":7.5,"name":"Middle","stopId":"m",
                    "pickupType":"NORMAL","dropoffType":"NORMAL"}
        first, second = copy.deepcopy(self.leg), copy.deepcopy(self.leg)
        first.update(to=midpoint,endTime="2026-12-05T07:50:00Z",duration=1800)
        second.update(startTime="2026-12-05T07:50:00Z",duration=1800,**{"from":midpoint})
        if not same_trip:
            second["tripId"] = "second-trip"
        if interline is not None:
            second["interlineWithPreviousLeg"] = interline
        self.row.update(legs=[first,second],transfers=transfers)

    def test_distinct_services_require_transfer(self):
        self.two_services(transfers=0)
        report = self.inspect()
        self.assertEqual(report["validated_count"],0)
        self.assertIn("transfer count inconsistent",report["rejected"][0]["reason"])
        self.row["transfers"] = 1
        item = self.inspect()["itineraries"][0]
        self.assertEqual(item["transfer_count_bounds"],[1,1])
        self.assertFalse(item["transfer_count_ambiguous"])

    def test_through_service_and_ambiguous_trip_split(self):
        self.two_services(interline=True)
        self.assertEqual(self.inspect()["itineraries"][0]["transfer_count_bounds"],[0,0])
        self.two_services(same_trip=True)
        item = self.inspect()["itineraries"][0]
        self.assertEqual(item["transfer_count_bounds"],[0,1])
        self.assertTrue(item["transfer_count_ambiguous"])


if __name__ == "__main__":
    unittest.main()
