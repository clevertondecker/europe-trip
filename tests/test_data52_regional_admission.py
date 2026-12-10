"""DATA52 explicit GTFS provenance and directional admissions."""
from copy import deepcopy
from unittest import TestCase

from rec06_base_research_model import load_rec06, _validate_source_crosscheck, _multimodal_evidence, validate_official_multimodal
from tools.audit_data52_finalists import run


class Data52RegionalAdmissionTest(TestCase):
    def test_real_direct_service(self):
        row = load_rec06()["by_pair"][("obernai", "strasbourg")]
        self.assertEqual(row["direction_scope"], "destination_to_base")
        self.assertEqual(row["service_sample"], {
            "date": "2026-12-12", "departure_local": "16:31", "arrival_local": "17:00",
            "duration_min": 29, "transfers": 0})
        self.assertFalse(row["valid_for_2027"] or row["return_verified"])
        _validate_source_crosscheck(row)
        for field, value in (
            ("trip_id", "invalid"), ("origin_stop_id", "wrong"),
            ("departure_seconds", 59400), ("service_date", "2026-12-13"),
            ("archive_sha256", "invalid"), ("artifact_id", 0),
        ):
            with self.subTest(field=field):
                bad = deepcopy(row)
                bad["source_crosscheck"]["observations"][0]["gtfs_capture"][field] = value
                with self.assertRaises(ValueError):
                    _validate_source_crosscheck(bad)
        bad = deepcopy(row)
        bad["source_crosscheck"]["observations"][0]["capture_origin"] = "current_page"
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(bad)

    def test_second_direct_service(self):
        row = load_rec06()["by_pair"][("strasbourg", "mulhouse")]
        self.assertEqual(row["service_sample"], {
            "date": "2026-12-19", "departure_local": "20:21", "arrival_local": "21:25",
            "duration_min": 64, "transfers": 0})
        self.assertFalse(row["valid_for_2027"] or row["return_verified"])
        _validate_source_crosscheck(row)

    def test_bus_first_real_return_and_negative_cases(self):
        proof = _multimodal_evidence()
        for dest, minutes, wait in (("mulhouse", 68, 1260), ("strasbourg", 86, 1560)):
            row = load_rec06()["by_pair"][("riquewihr", dest)]
            self.assertEqual(row["duration_min"], minutes)
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
            self.assertEqual(validate_official_multimodal(row, proof)["connections"][0]["wait_seconds"], wait)
            for change in ("calendar", "pickup", "dropoff", "direction", "forbidden", "short", "route", "frequency"):
                with self.subTest(dest=dest, change=change):
                    bad = deepcopy(proof)
                    capture = bad["reviewed_return_captures"][0]
                    if change == "calendar":
                        capture["service_exceptions"].append({"service_id": "REGEN_1353", "date": "20261220", "exception_type": "2"})
                    elif change == "pickup":
                        capture["legs"][0]["origin"]["pickup_type"] = "1"
                    elif change == "dropoff":
                        capture["legs"][0]["destination"]["drop_off_type"] = "1"
                    elif change == "direction":
                        capture["transfer_rules"][0]["from_stop_id"], capture["transfer_rules"][0]["to_stop_id"] = (
                            capture["transfer_rules"][0]["to_stop_id"], capture["transfer_rules"][0]["from_stop_id"])
                    elif change == "forbidden":
                        capture["transfer_rules"][0]["transfer_type"] = "3"
                    elif change == "short":
                        for j in capture["journeys"]:
                            j["connections"][0]["minimum_seconds"] = 1800
                    elif change == "route":
                        capture["legs"][0]["route_short_name"] = "500"
                    else:
                        capture["frequency_templates"].append({"trip_id": capture["legs"][0]["trip_id"]})
                    with self.assertRaises(ValueError):
                        validate_official_multimodal(row, bad)

    def test_rec11_recognizes_valid_gtfs_without_independence(self):
        from rec11_evidence_model import _official_direct_sample
        for key in (("obernai", "strasbourg"), ("strasbourg", "mulhouse")):
            row = load_rec06()["by_pair"][key]
            sample, error = _official_direct_sample(row)
            self.assertIsNone(error)
            self.assertEqual(sample["duration_min"], row["duration_min"])
            self.assertEqual(row["source_crosscheck"]["concordance"], "same_duration_shared_operator_feed")
            bad = deepcopy(row)
            bad["source_crosscheck"]["observations"][0]["gtfs_capture"]["archive_sha256"] = "invalid"
            self.assertIsNotNone(_official_direct_sample(bad)[1])

    def test_selected_by_producer(self):
        report = run(revision="data52-regional")
        self.assertEqual(report["cities"]["strasbourg"]["documentary"]["inbound_qualified"], 10)
        self.assertEqual(report["cities"]["mulhouse"]["documentary"]["inbound_qualified"], 11)
        self.assertFalse(report["valid_for_2027"])
        self.assertNotIn(("obernai", "strasbourg"), {
            (x["origin_id"], x["destination_id"]) for x in report["pending_documentary_pairs"]})
