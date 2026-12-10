"""Exact new DATA54 return samples, reusing original DATA53 leg identity."""
from copy import deepcopy
from unittest import TestCase
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data52_crossfeed import validate_crossfeed


class Data54MetzReturnTest(TestCase):
    def test_exact_chain_and_transfer_margins(self):
        live = load_rec06()["by_pair"]
        for origin, dest, duration, waits, arrival in (
            ("wengen", "metz", 440, [36, 35, 34, 21, 28], "23:01"),
            ("wengen", "thionville", 462, [36, 35, 34, 21, 28], "23:23"),
            ("lauterbrunnen", "thionville", 412, [35, 34, 21, 28], "23:23"),
            ("oeschinen", "thionville", 369, [38, 21, 28], "23:23"),
        ):
            row = live[origin, dest]
            self.assertEqual(row["direction_scope"], "destination_to_base")
            self.assertEqual(row["duration_min"], duration)
            self.assertEqual(row["service_sample"]["arrival_local"], arrival)
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
            detail = composed_rail_detail(row)
            self.assertEqual([c["wait_min"] for c in detail["connections"]], waits)
            self.assertFalse(detail["operation_verified"])
            wrong = deepcopy(row)
            wrong["service_sample"]["arrival_local"] = "23:30"
            with self.assertRaises(ValueError):
                validate_crossfeed(wrong)
        self.assertEqual(live["oeschinen", "thionville"]["origin_station"], "Kandersteg")
