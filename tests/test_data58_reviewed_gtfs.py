import unittest
from copy import deepcopy
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data58_gtfs import CAPTURES, CHAINS
from rec06_data56_gtfs import CAPTURES as DATA56
from rec06_data57_gtfs import CAPTURES as DATA57
from tools.research_opportunities import _blocks
from rec06_composed_rail import COMPOSED_KIND

class Data58ReviewedTest(unittest.TestCase):
    def test_exact_rows(self):
        expected = {("dinan","le_mans"):238, ("saint_malo","angers"):175,
                    ("saint_malo","le_mans"):133, ("reims","saint_malo"):336,
                    ("arras","saint_malo"):353, ("strasbourg","lorrach"):126,
                    ("lorrach","selestat"):105, ("arras","saumur"):407,
                    ("saumur","le_mans"):98, ("saumur","rennes"):141,
                    ("colmar","lorrach"):94}
        rows = load_rec06()["by_pair"]
        self.assertEqual(set(CHAINS),set(expected))
        self.assertTrue(set(CAPTURES).isdisjoint(DATA56))
        self.assertTrue(set(CAPTURES).isdisjoint(DATA57))
        for key, minutes in expected.items():
            row=rows[key]
            self.assertEqual(row["duration_min"],minutes)
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            self.assertIsNone(row["price_range_eur"])
            detail=composed_rail_detail(row)
            self.assertFalse(detail["operation_verified"])
            self.assertFalse(detail["independent_crosscheck"])
            self.assertTrue(all(c["wait_min"]>=20 for c in detail["connections"]))
            altered=deepcopy(row)
            altered["duration_min"]+=1
            with self.assertRaises(ValueError):
                composed_rail_detail(altered)
        self.assertTrue(_blocks([composed_rail_detail(r) for r in rows.values() if r["kind"]==COMPOSED_KIND]))

if __name__=="__main__":
    unittest.main()
