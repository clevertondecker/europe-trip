"""DATA52 explicit GTFS provenance and directional admissions."""
from copy import deepcopy
from unittest import TestCase

from rec06_base_research_model import load_rec06, _validate_source_crosscheck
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

    def test_selected_by_producer(self):
        report = run(revision="data52-regional")
        self.assertEqual(report["cities"]["strasbourg"]["documentary"]["inbound_qualified"], 7)
        self.assertEqual(report["cities"]["mulhouse"]["documentary"]["inbound_qualified"], 8)
        self.assertFalse(report["valid_for_2027"])
        self.assertNotIn(("obernai", "strasbourg"), {
            (x["origin_id"], x["destination_id"]) for x in report["pending_documentary_pairs"]})
