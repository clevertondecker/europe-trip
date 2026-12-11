"""DATA62 must not loosen the legacy crosscheck or promote single captures."""
import copy
import unittest
from rec06_data62_direct import REVIEWS, build_row, validate_review, is_admission
from rec06_base_research_model import _validate_source_crosscheck, _validate_explicit_return


class Data62DirectTests(unittest.TestCase):
    def test_exact_reviewed_services(self):
        expected = {"data62-direct-epernay-reims": 34, "data62-direct-paris-reims": 46, "data62-direct-saverne-nancy": 59, "data62-direct-beaune-dijon": 18}
        self.assertEqual(set(REVIEWS), set(expected))
        for review_id, minutes in expected.items():
            row = build_row(review_id)
            self.assertEqual(row["duration_min"], minutes)
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            self.assertEqual(row["source_crosscheck"]["concordance"], "same_duration_shared_operator_feed")
            _validate_source_crosscheck(row)
            if row["direction_scope"] == "destination_to_base":
                _validate_explicit_return(row)
            self.assertTrue(is_admission(row))

    def test_reject_mutations(self):
        row = build_row("data62-direct-paris-reims")
        for field, value in (("base_id", "reims"), ("destination_id", "paris"),
                             ("service_date", "2026-12-27"), ("duration_min", 47),
                             ("return_verified", True), ("valid_for_2027", True)):
            bad = {**row, field: value}
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_review(bad)
        for change in ("one_source", "independent", "wrong_station", "wrong_service", "wrong_clock", "remove_review_id"):
            bad = copy.deepcopy(row)
            review = bad["source_crosscheck"]
            if change == "one_source":
                review["observations"].pop()
            elif change == "independent":
                review["concordance"] = "same_duration_independent_source"
                review["observations"][1]["feed_relation"] = "independent"
            elif change == "wrong_station":
                review["observations"][1]["gtfs_capture"]["origin_stop_id"] = "8711301"
            elif change == "wrong_service":
                review["observations"][1]["service_id"] = "2744"
            elif change == "wrong_clock":
                review["observations"][1]["departure_local"] = "15:29"
            else:
                bad.pop("data62_direct_review_id")
            with self.subTest(change=change), self.assertRaises(ValueError):
                _validate_source_crosscheck(bad)
