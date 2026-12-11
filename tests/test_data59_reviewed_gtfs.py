import unittest
from copy import deepcopy
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_composed_rail import COMPOSED_KIND
from rec06_data59_gtfs import CAPTURES, CHAINS
from tools.research_opportunities import _blocks
from tools.data52_test_cohort import without_data59
class Data59ReviewedTest(unittest.TestCase):
    def test_exact_chains(self):
        expected={("thionville","namur"):174,("namur","thionville"):197,
          ("esch","namur"):190,("namur","esch"):191,("thionville","trier"):125,
          ("trier","thionville"):125,("arlon","thionville"):72,
          ("haguenau","saarbrucken"):298,("saarbrucken","haguenau"):262,
          ("saverne","saarbrucken"):205,("saarbrucken","saverne"):368,
          ("selestat","haguenau"):70,("haguenau","selestat"):75}
        self.assertEqual(set(CHAINS),set(expected))
        rows=load_rec06()["by_pair"]
        for key,minutes in expected.items():
            row=rows[key]
            self.assertEqual(row["duration_min"],minutes)
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            self.assertIsNone(row["price_range_eur"])
            detail=composed_rail_detail(row)
            self.assertFalse(detail["operation_verified"])
            self.assertFalse(detail["independent_crosscheck"])
            self.assertTrue(all(c["wait_min"]>=20 for c in detail["connections"]))
            self.assertNotIn(key,without_data59(rows))
            bad=deepcopy(row);bad["duration_min"]+=1
            with self.assertRaises(ValueError):
                composed_rail_detail(bad)
        self.assertTrue(all(k.startswith("data59-") for k in CAPTURES))
        self.assertTrue(_blocks([composed_rail_detail(r) for r in rows.values() if r["kind"]==COMPOSED_KIND]))
if __name__=="__main__":
    unittest.main()
