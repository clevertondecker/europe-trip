import unittest
from copy import deepcopy
from rec06_base_research_model import load_rec06
from rec06_data52_multimodal import validate_multimodal_composition
from tools.data52_test_cohort import without_data59

class Data59MultimodalTest(unittest.TestCase):
    def test_chains(self):
        rows=load_rec06()["by_pair"]
        for key,minutes in [(("dinan","reims"),340),(("dinan","arras"),366),
                            (("saint_malo","reims"),272),(("saint_malo","arras"),298),(("saumur","arras"),405)]:
            row=rows[key]
            self.assertEqual(row["duration_min"],minutes)
            d=validate_multimodal_composition(row)
            self.assertFalse(d["operation_verified"])
            self.assertFalse(d["independent_crosscheck"])
            self.assertTrue(all(c["wait_seconds"]>=1800 for c in d["connections"]))
            self.assertEqual([l["mode"] for l in d["legs"]],["bus","rail","subway","rail"]
                             if key[0]=="dinan" else ["rail","rail","subway","rail"] if key[0]=="saumur" else ["rail","subway","rail"])
            self.assertNotIn(key,without_data59(rows))
            for field,value in [("duration_min",minutes+1),("valid_for_2027",True),("return_verified",True),
                                ("direction_scope","base_to_destination")]:
                bad=deepcopy(row);bad[field]=value
                with self.assertRaises(ValueError):
                    validate_multimodal_composition(bad)

    def test_distinct_paris_terminals(self):
        rows=load_rec06()["by_pair"]
        est=validate_multimodal_composition(rows["saint_malo","reims"])
        nord=validate_multimodal_composition(rows["saint_malo","arras"])
        self.assertEqual(est["legs"][-2]["destination_binding"],"paris_est")
        self.assertEqual(nord["legs"][-2]["destination_binding"],"paris_nord")
        self.assertNotEqual(est["legs"][-2]["destination_station"],nord["legs"][-2]["destination_station"])
if __name__=="__main__":
    unittest.main()
