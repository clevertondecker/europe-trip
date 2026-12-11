from copy import deepcopy
from unittest import TestCase
from rec06_base_research_model import load_rec06, _validate_explicit_return


class Data55BusReturnTest(TestCase):
    def test_exact_reviewed_sample(self):
        row = load_rec06()["by_pair"]["haut_koenigsbourg", "selestat"]
        _validate_explicit_return(row)
        self.assertEqual(row["duration_min"], 30)
        self.assertEqual(row["service_sample"]["departure_local"], "15:35")
        self.assertFalse(row["return_verified"] or row["valid_for_2027"])

    def test_reject_unreviewed_return(self):
        row = load_rec06()["by_pair"]["haut_koenigsbourg", "selestat"]
        for field, value in (("destination_id", "saverne"),
                             ("service_date", "2027-09-19"),
                             ("source_url", "https://example.org/table"),
                             ("return_verified", True), ("duration_min", 31)):
            bad = deepcopy(row)
            bad[field] = value
            with self.assertRaises(ValueError):
                _validate_explicit_return(bad)
        bad = deepcopy(row)
        bad["service_sample"]["departure_local"] = "17:35"
        with self.assertRaises(ValueError):
            _validate_explicit_return(bad)
