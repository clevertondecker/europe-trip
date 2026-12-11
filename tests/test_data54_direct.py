"""Direct Obernai return: exact dual-feed observations and rejection of drift."""
from copy import deepcopy
from unittest import TestCase
from rec06_base_research_model import load_rec06, _validate_source_crosscheck, _validate_explicit_return


class Data54DirectTest(TestCase):
    def test_obernai_selestat(self):
        row = load_rec06()["by_pair"]["obernai", "selestat"]
        self.assertEqual(row["duration_min"], 31)
        self.assertEqual(row["direction_scope"], "destination_to_base")
        self.assertEqual(row["service_sample"]["transfers"], 0)
        self.assertEqual(row["source_crosscheck"]["concordance"], "same_duration_shared_operator_feed")
        self.assertFalse(row["valid_for_2027"] or row["return_verified"])
        _validate_source_crosscheck(row)
        _validate_explicit_return(row)
        for field, bad in (("trip_id", "different"), ("origin_stop_sequence", 99),
                           ("archive_sha256", "0" * 64), ("service_date", "2027-01-01")):
            changed = deepcopy(row)
            changed["source_crosscheck"]["observations"][0]["gtfs_capture"][field] = bad
            with self.assertRaises(ValueError):
                _validate_source_crosscheck(changed)
        changed = deepcopy(row)
        changed["source_crosscheck"]["observations"].pop()
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(changed)
