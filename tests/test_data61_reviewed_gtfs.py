import json
import unittest
from copy import deepcopy
from pathlib import Path
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_composed_rail import COMPOSED_KIND
from rec06_data61_gtfs import CHAINS, CAPTURES
from tools.data52_test_cohort import without_data61
from tools.research_opportunities import _blocks
from tools.data61_short_gap_scan import scope, PLAN

class Data61Review(unittest.TestCase):
    def test_plan_is_unique_and_not_previously_queried(self):
        groups = scope(json.loads(PLAN.read_text(encoding="utf-8")))
        self.assertEqual(len(groups["outbound"] | groups["inbound"]), 20)
        self.assertEqual(len(groups["outbound"] & groups["inbound"]), 2)

    def test_exact_reviewed_chains_and_negative_controls(self):
        expected = {("basel","freiburg"):(88,27,4),
                    ("basel","belfort"):(101,43,None),
                    ("stuttgart","offenburg"):(143,42,None)}
        self.assertEqual(set(CHAINS),set(expected))
        rows=load_rec06()["by_pair"]
        for key,(minutes,wait,published) in expected.items():
            row=rows[key]
            self.assertEqual(row["direction_scope"],"destination_to_base")
            self.assertEqual(row["duration_min"],minutes)
            self.assertIs(row["return_verified"],False)
            self.assertIs(row["valid_for_2027"],False)
            self.assertIsNone(row["price_range_eur"])
            detail=composed_rail_detail(row)
            self.assertFalse(detail["independent_crosscheck"])
            self.assertFalse(detail["operation_verified"])
            self.assertEqual(detail["connections"][0]["wait_min"],wait)
            self.assertEqual(detail["connections"][0]["published_minimum_min"],published)
            self.assertNotIn(key,without_data61(rows))
            for field,value in (("duration_min",minutes+1),("valid_for_2027",True),
                                ("origin_station","Another station"),("direction_scope","base_to_destination")):
                bad=deepcopy(row)
                bad[field]=value
                with self.assertRaises(ValueError):
                    composed_rail_detail(bad)
        self.assertEqual(len(CAPTURES),6)
        self.assertTrue(all(k.startswith("data61-") for k in CAPTURES))
        self.assertTrue(_blocks([composed_rail_detail(r) for r in rows.values() if r["kind"]==COMPOSED_KIND]))
