import unittest
from unittest.mock import patch

from fin22_sensitivity_model import BASE_IDS, housing_sensitivity


class HousingSensitivityTests(unittest.TestCase):
    def test_all_bases_use_same_window_and_preserve_unknown(self):
        with patch("housing_finance_model.housing_finance_options", return_value=[]) as options:
            with patch("fin22_sensitivity_model.housing_planning_summary",
                       side_effect=lambda base, *args: {"amount_brl": 100} if base == "colmar" else None) as summary:
                result = housing_sensitivity(["paris"], month=12, nights=50,
                    research={}, evidence={}, rec06={}, eur_fx=6, chf_fx=7)
        self.assertEqual(len(BASE_IDS), 15)
        self.assertEqual(len(set(BASE_IDS)), 15)
        self.assertEqual(tuple(result["cities"]), BASE_IDS)
        self.assertEqual(result["basket"]["checkout"], "2028-01-20")
        self.assertEqual(result["cities"]["colmar"]["amount_brl"], 100)
        self.assertIsNone(result["cities"]["barr"])
        self.assertFalse(result["official_plan_modified"])
        self.assertFalse(result["applied_to_official_budget"])
        options.assert_called_once()
        self.assertEqual(summary.call_count, 15)
        for call in summary.call_args_list:
            self.assertEqual(call.args[1], result["basket"])
