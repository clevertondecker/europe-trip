"""Exact DATA54 outbound samples and calendar/role regressions."""
from copy import deepcopy
from unittest import TestCase
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data52_crossfeed import validate_crossfeed
from tools.data52_test_cohort import DATA54_PAIRS, without_data54


class Data54OutboundTests(TestCase):
    def test_exact_reviewed_samples(self):
        live = load_rec06()["by_pair"]
        for base, dest, minutes, waits in (
            ("belfort", "wengen", 335, [31, 22, 36, 34]),
            ("selestat", "lauterbrunnen", 255, [22, 36]),
            ("selestat", "wengen", 300, [22, 36, 34]),
            ("saint_louis", "wengen", 250, [22, 36, 34]),
        ):
            row = live[base, dest]
            self.assertEqual(row["duration_min"], minutes)
            self.assertEqual(row["direction_scope"], "base_to_destination")
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
            detail = composed_rail_detail(row)
            self.assertEqual([c["wait_min"] for c in detail["connections"]], waits)
            self.assertFalse(detail["operation_verified"])
            bad = deepcopy(row)
            bad["direction_scope"] = "destination_to_base"
            with self.assertRaises(ValueError):
                validate_crossfeed(bad)

    def test_historical_cohort_exactly_excludes_data54(self):
        live = load_rec06()["by_pair"]
        tagged = {k for k, v in live.items() if v.get("notes", "").startswith("DATA54:")}
        self.assertEqual(tagged, DATA54_PAIRS)
        self.assertEqual(set(live) - set(without_data54(live)), tagged)
        self.assertEqual(len(tagged), 25)
