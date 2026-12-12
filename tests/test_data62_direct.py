"""DATA62 must not loosen the legacy crosscheck or promote single captures."""
import copy
import unittest
from rec06_data62_direct import REVIEWS, build_row, validate_review, is_admission
from rec06_base_research_model import _validate_source_crosscheck, _validate_explicit_return


class Data62DirectTests(unittest.TestCase):
    def test_exact_reviewed_services(self):
        expected = {"data62-direct-epernay-reims": 34, "data62-direct-paris-reims": 46, "data62-direct-saverne-nancy": 60, "data62-direct-beaune-dijon": 18}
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

    def test_live_catalog_matches_reviewed_registry(self):
        from rec06_base_research_model import load_rec06
        from tools.data52_test_cohort import without_data62
        rows = load_rec06()["by_pair"]
        expected = {tuple(key): build_row(rid) for rid, (key, _, _) in REVIEWS.items()}
        for key, row in expected.items():
            self.assertEqual(rows[key], row)
        from rec06_data62_gtfs import CHAINS
        self.assertEqual(without_data62(rows), {k:v for k,v in rows.items() if k not in expected and k not in CHAINS})
        key = next(iter(expected))
        unrelated = {**expected[key], "data62_direct_review_id": "unrelated"}
        self.assertEqual(without_data62({key: unrelated}), {key: unrelated})

    def test_strict_json_types(self):
        from rec06_data62_direct import validate_observation
        row = build_row("data62-direct-saverne-nancy")
        self.assertEqual(row["service_sample"]["departure_local"], "08:49")
        for field, value in (("duration_min", 60.0), ("valid_for_2027", 0), ("return_verified", 0)):
            bad = {**row, field: value}
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_review(bad)
            self.assertFalse(is_admission(bad))
        for field, value in (("transfers", False), ("duration_min", 60.0)):
            bad = copy.deepcopy(row)
            obs = bad["source_crosscheck"]["observations"][0]
            obs[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_observation(obs)
        bad = copy.deepcopy(row)
        obs = bad["source_crosscheck"]["observations"][0]
        obs["gtfs_capture"]["origin_stop_sequence"] = 2.0
        with self.assertRaises(ValueError):
            validate_observation(obs)
