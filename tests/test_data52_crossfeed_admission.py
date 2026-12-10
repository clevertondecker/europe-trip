"""Regression tests for the narrowly reviewed cross-feed rail return registry."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data52_crossfeed import CAPTURES, CONNECTIONS, validate_crossfeed
from tools.audit_data52_finalists import run


class Data52CrossfeedAdmissionTest(TestCase):
    def test_reviewed_samples_and_details(self):
        expected = {
            ("lauterbrunnen", "mulhouse"): (222, 2, [35, 21]),
            ("lauterbrunnen", "strasbourg"): (278, 2, [35, 21]),
            ("amsterdam", "strasbourg"): (447, 1, [71]),
            ("amsterdam", "mulhouse"): (544, 2, [71, 44]),
        }
        rows = load_rec06()["by_pair"]
        for pair, (minutes, transfers, waits) in expected.items():
            with self.subTest(pair=pair):
                row = rows[pair]
                self.assertEqual(row["duration_min"], minutes)
                self.assertEqual(row["service_sample"]["transfers"], transfers)
                self.assertEqual(row["direction_scope"], "destination_to_base")
                detail = composed_rail_detail(row)
                self.assertEqual([c["wait_min"] for c in detail["connections"]], waits)
                self.assertFalse(detail["operation_verified"])
                self.assertFalse(detail["independent_crosscheck"])
                self.assertFalse(row["valid_for_2027"] or row["return_verified"])
                self.assertIsNone(row["price_range_eur"])
                for leg in detail["legs"]:
                    self.assertEqual(leg["access_method"], "reviewed_gtfs_rows")

    def test_reject_misrepresented_return(self):
        original = load_rec06()["by_pair"][("amsterdam", "mulhouse")]
        for field, value in (
            ("duration_min", 543), ("valid_for_2027", True),
            ("return_verified", True), ("service_date", "2027-12-20"),
            ("direction_scope", "base_to_destination"), ("source_url", "https://example.com"),
            ("composition_id", "data52-gtfs-other"), ("destination_id", "strasbourg"),
            ("price_range_eur", [10, 20]), ("origin_station", "Amsterdam Zuid"),
        ):
            with self.subTest(field=field):
                row = deepcopy(original)
                row[field] = value
                with self.assertRaises(ValueError):
                    validate_crossfeed(row)

    def test_reject_invalid_capture(self):
        row = load_rec06()["by_pair"][("lauterbrunnen", "mulhouse")]
        for field, value in (
            ("feed_sha256", "wrong"), ("artifact_id", 0), ("service_date", "2026-12-19"),
            ("frequency_templates", ["invalid"]), ("route_type", "3"),
            ("calendar", ("TA", "20261213", "20271211", "1111110", ())),
            ("calendar", ("TA", "20261213", "20271211", "1111111", (("20261220", "2"),))),
            ("origin", ("ch:1:sloid:7384:0:556843", 1, "18:01", "1", "0")),
            ("destination", ("ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 5, "18:24", "0", "1")),
            ("destination", ("ch:1:sloid:10:3:6", 5, "18:24", "0", "0")),
            ("destination", ("ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 5, "18:50", "0", "0")),
        ):
            with self.subTest(field=field, value=value):
                bad = deepcopy(CAPTURES["r62"])
                bad[field] = value
                with patch.dict(CAPTURES, {"r62": bad}):
                    with self.assertRaises(ValueError):
                        validate_crossfeed(row)
        with patch.dict(CONNECTIONS, {("r62", "ic61"): ("Interlaken Ost", "interlaken_ost", 36, 5)}):
            with self.assertRaises(ValueError):
                validate_crossfeed(row)

    def test_producer_qualifies_documentary_not_operation(self):
        report = run(revision="data52-crossfeed")
        self.assertEqual(report["cities"]["strasbourg"]["documentary"]["inbound_qualified"], 10)
        self.assertEqual(report["cities"]["mulhouse"]["documentary"]["inbound_qualified"], 11)
        pending = {(x["origin_id"], x["destination_id"]) for x in report["pending_documentary_pairs"]}
        for origin in ("amsterdam", "lauterbrunnen"):
            for dest in ("strasbourg", "mulhouse"):
                self.assertNotIn((origin, dest), pending)
        self.assertFalse(report["valid_for_2027"])
