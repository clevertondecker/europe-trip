"""DATA54 explicit return admissions and historical isolation."""
from copy import deepcopy
from unittest import TestCase
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data52_crossfeed import validate_crossfeed

EXPECTED = {"mulhouse": (272, "21:43"), "strasbourg": (328, "22:39"),
            "selestat": (306, "22:17"), "saint_louis": (258, "21:29")}


class Data54ReturnsTest(TestCase):
    def test_retained_wengen_endpoints(self):
        pairs = load_rec06()["by_pair"]
        for dest, (minutes, arrival) in EXPECTED.items():
            with self.subTest(dest=dest):
                row = pairs["wengen", dest]
                self.assertEqual(row["direction_scope"], "destination_to_base")
                self.assertEqual(row["duration_min"], minutes)
                self.assertEqual(row["service_sample"]["arrival_local"], arrival)
                self.assertEqual(row["service_sample"]["transfers"], 3)
                self.assertFalse(row["return_verified"])
                self.assertFalse(row["valid_for_2027"])
                self.assertIsNone(row["price_range_eur"])
                detail = validate_crossfeed(row)
                self.assertEqual([l["service"] for l in detail["legs"]],
                                 ["WAB 366", "R62 168", "IC61 984", "TER 96250"])
                self.assertEqual([c["wait_min"] for c in detail["connections"]], [36, 35, 21])
                self.assertFalse(detail["operation_verified"])
                broken = deepcopy(row)
                broken["duration_min"] += 1
                with self.assertRaises(ValueError):
                    validate_crossfeed(broken)

    def test_data53_colmar_still_has_original_composition(self):
        row = load_rec06()["by_pair"]["wengen", "colmar"]
        self.assertEqual(row["duration_min"], 293)
        self.assertTrue(row["composition_id"].startswith("data53-gtfs-"))
        self.assertEqual(validate_crossfeed(row)["legs"][-1]["arrival"], "22:04")

    def test_lauterbrunnen_reuses_exact_boarding_not_wengen_duration(self):
        pairs = load_rec06()["by_pair"]
        for dest, minutes in (("colmar", 243), ("selestat", 256), ("saint_louis", 208)):
            row = pairs["lauterbrunnen", dest]
            self.assertEqual(row["duration_min"], minutes)
            self.assertEqual(row["service_sample"]["departure_local"], "18:01")
            self.assertEqual(row["service_sample"]["transfers"], 2)
            detail = validate_crossfeed(row)
            self.assertEqual([l["service"] for l in detail["legs"]], ["R62 168", "IC61 984", "TER 96250"])
            self.assertEqual([c["wait_min"] for c in detail["connections"]], [35, 21])
            self.assertFalse(detail["operation_verified"])
