"""DATA57 new evidence remains directional and bound to reviewed source rows."""
import json
from copy import deepcopy
from pathlib import Path
import unittest
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data52_crossfeed import validate_crossfeed
from rec06_data57_gtfs import CHAINS, CAPTURES, CONNECTIONS

class Data57ReviewedTest(unittest.TestCase):
    def test_rows(self):
        by_pair = load_rec06()["by_pair"]
        expected = {("saint_louis","lorrach"):56, ("lorrach","saint_louis"):57,
                    ("thionville","esch"):59, ("metz","esch"):84,
                    ("thionville","arlon"):61, ("lorrach","lucerne"):123,
                    ("lucerne","saint_louis"):95, ("selestat","lorrach"):106}
        self.assertEqual(set(CHAINS), set(expected))
        for pair, minutes in expected.items():
            row = by_pair[pair]
            self.assertEqual(row["duration_min"], minutes)
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            self.assertIsNone(row["price_range_eur"])
            detail = composed_rail_detail(row)
            self.assertEqual(len(detail["legs"]), 2)
            self.assertFalse(detail["operation_verified"])
            self.assertGreaterEqual(detail["connections"][0]["wait_min"], 20)
            self.assertEqual(detail["connections"][0]["operation_verified"], False)

    def test_combined_catalog_and_frozen_cohort(self):
        from tools.data52_test_cohort import without_data57
        from rec06_data56_gtfs import CHAINS as DATA56
        from directed_outing_evidence_model import pair
        rows = load_rec06()["by_pair"]
        self.assertTrue(set(DATA56).isdisjoint(CHAINS))
        self.assertEqual(sum(r.get("composition_id", "").startswith("data56-gtfs-")
                             for r in rows.values()), 46)
        self.assertEqual(sum(r.get("composition_id", "").startswith("data57-gtfs-")
                             for r in rows.values()), 8)
        expected = {k:v for k,v in rows.items() if k not in CHAINS}
        self.assertEqual(without_data57(rows), expected)
        self.assertEqual(without_data57({pair(*k):v for k,v in rows.items()}),
                         {pair(*k):v for k,v in expected.items()})
        key = next(iter(CHAINS))
        unrelated = {**rows[key], "composition_id":"unrelated"}
        self.assertEqual(without_data57({key:unrelated}), {key:unrelated})

    def test_global_capture_identity(self):
        from rec06_data56_gtfs import CAPTURES as DATA56
        from tools.research_opportunities import _blocks
        self.assertTrue(set(CAPTURES).isdisjoint(DATA56))
        rows = load_rec06()["by_pair"]
        from rec06_composed_rail import COMPOSED_KIND
        details = [composed_rail_detail(r) for r in rows.values()
                   if r["kind"] == COMPOSED_KIND]
        self.assertTrue(_blocks(details))

    def test_reject_mutation(self):
        row = deepcopy(load_rec06()["by_pair"][("metz","esch")])
        row["duration_min"] = 111
        with self.assertRaises(ValueError):
            validate_crossfeed(row)
        row = deepcopy(load_rec06()["by_pair"][("lucerne","saint_louis")])
        row["direction_scope"] = "base_to_destination"
        with self.assertRaises(ValueError):
            validate_crossfeed(row)

    def test_blanks_and_boundary(self):
        self.assertEqual(CAPTURES["data57-c02"]["origin"][3], "0")
        self.assertEqual(CAPTURES["data57-c02"]["destination"][4], "0")
        self.assertEqual(CONNECTIONS["data57-c12","data57-c13"], ("Basel SBB","basel",20,6))
        self.assertEqual(CONNECTIONS["data57-c08","data57-c09"], ("Luxembourg, Gare Centrale","luxembourg",20,5))

if __name__ == "__main__":
    unittest.main()
