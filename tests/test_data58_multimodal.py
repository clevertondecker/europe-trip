import unittest
from copy import deepcopy
from rec06_base_research_model import load_rec06
from rec06_data52_multimodal import validate_multimodal_composition
from tools.data52_test_cohort import without_data58

class Data58MultimodalTest(unittest.TestCase):
    def test_exact_chains(self):
        rows=load_rec06()["by_pair"]
        for key,duration in [(("reims","dinan"),381),(("arras","dinan"),398)]:
            row=rows[key]
            self.assertEqual(row["duration_min"],duration)
            self.assertFalse(row["return_verified"])
            self.assertFalse(row["valid_for_2027"])
            d=validate_multimodal_composition(row)
            self.assertEqual([l["mode"] for l in d["legs"]],["rail","rail","bus"])
            self.assertEqual(d["connections"][-1]["wait_seconds"],3180)
            self.assertEqual(d["connections"][-1]["editorial_minimum_seconds"],1800)
            self.assertIsNone(d["connections"][-1]["published_minimum_seconds"])
            self.assertFalse(d["operation_verified"])
            self.assertNotIn(key,without_data58(rows))
            for field,value in [("duration_min",duration-1),("mode","rail"),
                                ("destination_station","Gare Routière"),("return_verified",True)]:
                altered=deepcopy(row)
                altered[field]=value
                with self.assertRaises(ValueError):
                    validate_multimodal_composition(altered)

if __name__=="__main__":
    unittest.main()
