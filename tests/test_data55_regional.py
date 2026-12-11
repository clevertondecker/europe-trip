import unittest
from copy import deepcopy
from rec06_base_research_model import load_rec06
from rec06_data52_crossfeed import validate_crossfeed


class Data55RegionalTests(unittest.TestCase):
    def test_exact_samples_and_mutations(self):
        rows = load_rec06()["by_pair"]
        for key, duration, waits in (
            (("basel", "saverne"), 142, [40]),
            (("amsterdam", "saverne"), 603, [71, 132]),
            (("belfort", "saverne"), 187, [36, 40]),
        ):
            row = rows[key]
            evidence = validate_crossfeed(row)
            self.assertEqual(row["duration_min"], duration)
            self.assertEqual([c["wait_min"] for c in evidence["connections"]], waits)
            self.assertFalse(evidence["operation_verified"])
            self.assertFalse(row["valid_for_2027"])
            for field, value in (("duration_min", duration - 1), ("return_verified", True),
                                 ("valid_for_2027", True), ("service_date", "2027-12-20")):
                bad = deepcopy(row)
                bad[field] = value
                with self.assertRaises(ValueError):
                    validate_crossfeed(bad)
