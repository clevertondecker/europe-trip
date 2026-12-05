"""REC12B: continuous proximity, unchanged evidence and consumer parity."""
import json
import unittest
from copy import deepcopy
from fractions import Fraction
from base_recommendation_model import evaluate_matrix
from rec10_recommendation_policy import proximity_units
from test_rec02_recommendation import fixture
from tools.audit_rec12_recommendations import build_audit, binary_category
from tools.candidate_coverage_audit import candidate_report


class Rec12bProximityTest(unittest.TestCase):
    def test_linear_boundary_and_monotonicity(self):
        expected = {60:60, 120:60, 121:59, 126:54, 134:46, 150:30, 165:15, 179:1, 180:0, 181:0}
        for m,u in expected.items():
            self.assertEqual(proximity_units(m), u)
        self.assertTrue(all(proximity_units(m) >= proximity_units(m+1) for m in range(1, 300)))
        for bad in (None, 0, -1, True, 12.5):
            with self.assertRaises(ValueError):
                proximity_units(bad)

    def test_mulhouse_like_scope_and_actual_bands(self):
        times = [90]*6+[126,126,134]+[210]*4
        matrix = fixture({"a": {str(i):t for i,t in enumerate(times)}})
        before = deepcopy(matrix)
        q = evaluate_matrix(matrix)["candidates"][0]["qualification"]
        self.assertEqual(q["category"], "recommended")
        self.assertEqual(binary_category(q), "mixed")
        self.assertEqual(q["near_scope"]["numerator"], 6)
        self.assertEqual(Fraction(q["proximity_scope"]["numerator"], q["proximity_scope"]["denominator"]), Fraction(514,780))
        self.assertEqual(q["practical_bands"]["121_to_180"], ["6","7","8"])
        self.assertEqual(q["assessed"]["numerator"], 13)
        self.assertEqual(matrix,before)

    def test_local_integral_and_dispute_do_not_change_coverage(self):
        m = fixture({"a":{"a":"local","b":126,"c":None,"d":30,"e":None}})
        m["evidence"]["cells"]["a","c"]["rec06_reference"] = {
            "mode":"multimodal","kind":"secondary_complete_option",
            "duration_kind":"published_option_duration","duration_min":126,
            "source_url":"https://example.com","origin_station":"A","destination_station":"C","notes":"Integral"}
        m["evidence"]["cells"]["a","d"]["status"] = "crosscheck_pending"
        q=evaluate_matrix(m)["candidates"][0]["qualification"]
        self.assertEqual(q["assessed"]["numerator"],3)
        self.assertEqual(q["proximity_scope"]["numerator"],168)
        self.assertEqual(q["proximity_scope"]["denominator"],300)
        self.assertEqual(q["proximity_assessed"]["denominator"],180)
        self.assertEqual(q["disputed_ids"],["d"])
        self.assertEqual(q["gap_ids"],["e"])
        self.assertEqual(q["short_ids"],[])
        self.assertEqual(q["local_ids"],["a"])
        self.assertEqual(q["category"],"promising")
        self.assertFalse(q["operationally_confirmed"])

    def test_mandatory_and_long_veto_unchanged(self):
        m=fixture({"a":{"x":126,"y":126,"z":None}},{"z":"must_visit"})
        self.assertEqual(evaluate_matrix(m)["candidates"][0]["qualification"]["category"],"insufficient")
        m=fixture({"a":{"x":60,"y":181,"z":182}})
        self.assertEqual(evaluate_matrix(m)["candidates"][0]["qualification"]["category"],"low")

    def test_candidate_research_bound_uses_gradual_signal(self):
        result=evaluate_matrix(fixture({"a":{"x":126,"y":126,"z":None,"w":210}}))
        c=result["candidates"][0]
        econ={"missing_components":["housing"],"two_person_remote_work_verified":False,
              "complete_cost_range_brl":None,"housing_price_reference_count":0,
              "dining_reference":None,"remote_work_context_available":False}
        report=candidate_report({"a":c},["x","y","z","w"],
              {"a":{"name":"a","country":"Synthetic","corridor":"Synthetic"}},{"a":econ},
              core_destinations=("x",))
        s=report["bases"][0]["sensitivity"]
        self.assertEqual(s["near_count_bounds"],[0,1])
        self.assertEqual(s["proximity_scope_bounds"],{"lower_units":108,"upper_units":168,"denominator":240})
        self.assertTrue(s["proximity_threshold_possible"])
        self.assertEqual(s["additional_near_needed"],1)

    def test_live_same_data_binary_vs_gradual(self):
        report=build_audit()
        self.assertEqual(report["base_count"],34)
        self.assertEqual(report["pair_count"],442)
        self.assertEqual(sum(report["sections_binary"].values()),34)
        promoted=[]
        order={"low":0,"insufficient":1,"mixed":1,"promising":2,"recommended":3}
        for row in report["bases"]:
            old=row["category_binary"]
            new=row["category"]
            self.assertGreaterEqual(order[new],order[old])
            self.assertGreaterEqual(row["proximity_scope"]["value"],row["near_scope"]["value"])
            if new != old:
                promoted.append({"base":row["base_id"],"before":old,"after":new,
                                 "near":row["near_scope"]["value"],"gradual":row["proximity_scope"]["value"]})
        print("REC12B_RESULT "+json.dumps({"assessed":report["assessed_pairs"],
            "binary":report["sections_binary"],"gradual":report["sections"],
            "changed":promoted},ensure_ascii=False),flush=True)
