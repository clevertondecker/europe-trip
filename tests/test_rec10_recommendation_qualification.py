"""REC10 qualification; REC02/REC07 comparison contracts remain intact."""
import unittest
from copy import deepcopy
from test_rec02_recommendation import fixture
from base_recommendation_model import evaluate_matrix


def result(rows, priorities=None):
    return evaluate_matrix(fixture(rows, priorities))


def cities(rows, priorities=None):
    return {c["base_id"]: c["qualification"] for c in result(rows, priorities)["candidates"]}


class QualificationTests(unittest.TestCase):
    def test_observed_scenarios_and_no_relative_shortcut(self):
        rows = {
            "aachen": {str(i): t for i,t in enumerate([160,190,200,220,230,260])},
            "arlon": {str(i): t for i,t in enumerate([140,150,190,230])},
            "arras": {str(i): t for i,t in enumerate([50,190,270])},
            "baden-baden": {str(i): t for i,t in enumerate([50,100,160])},
            "good": {str(i): 60 for i in range(11)},
        }
        r = result(rows)
        q = {c["base_id"]: c["qualification"] for c in r["candidates"]}
        self.assertEqual(q["good"]["category"], "recommended")
        for b in ("aachen","arlon","arras","baden-baden"):
            self.assertEqual(q[b]["category"], "insufficient")
        self.assertTrue(q["aachen"]["unfavorable_signal"])
        self.assertTrue(q["baden-baden"]["favorable_signal"])
        self.assertEqual(q["baden-baden"]["documented"]["numerator"], 3)
        self.assertEqual(set(sum(r["qualification_sections"].values(), [])), set(rows))

    def test_coverage_boundaries(self):
        for n, expected in ((4,"insufficient"),(5,"promising"),(7,"promising"),
                            (8,"recommended"),(9,"recommended"),(10,"recommended")):
            with self.subTest(n=n):
                q = cities({"a": {str(i): 60 for i in range(n)},
                            "scope": {str(i): None for i in range(10)}})
                self.assertEqual(q["a"]["category"], expected)

    def test_complete_long_and_small_scope(self):
        q = cities({"a":{"x":300,"y":290},"b":{"x":60,"y":90}})
        self.assertEqual(q["a"]["category"],"low")
        self.assertEqual(q["b"]["category"],"recommended")
        self.assertEqual(cities({"a":{"x":30}})["a"]["category"],"recommended")

    def test_missing_priority_and_long_priority(self):
        q = cities({"a":{"x":30,"y":None,"z":30},
                    "b":{"x":30,"y":240,"z":30}},{"y":"must_visit"})
        self.assertEqual(q["a"]["category"],"insufficient")
        self.assertEqual(q["a"]["must_pending_ids"],["y"])
        self.assertNotIn(q["b"]["category"],("recommended","promising"))

    def test_local_nonrail_dispute_and_mutation(self):
        m = fixture({"a":{"x":"local","y":30,"z":None,"w":None}})
        m["evidence"]["cells"]["a","y"]["data26c_quality_review"] = {
            "modality_status":"rail_summary","selected_summary_reproduced":False}
        m["evidence"]["cells"]["a","z"]["rec06_reference"]={"mode":"multimodal"}
        m["evidence"]["cells"]["a","w"]["rec06_reference"]={"mode":"noncomparable"}
        before = deepcopy(m)
        r = evaluate_matrix(m)
        q = r["candidates"][0]["qualification"]
        self.assertEqual(q["documented"]["numerator"],3)
        self.assertEqual(q["assessed"]["numerator"],1)
        self.assertEqual(q["disputed_ids"],["y"])
        self.assertEqual(q["nonrail_pending_assessment_ids"],["z"])
        self.assertEqual(q["gap_ids"],["w"])
        self.assertEqual(q["short_ids"],[])
        self.assertEqual(q["category"],"insufficient")
        self.assertEqual(m,before)
        self.assertFalse(r["official_plan_modified"])

    def test_partial_win_or_tie_never_qualifies_on_its_own(self):
        r = result({"a":{"x":20,"y":30},"b":{"x":20,"y":30},
                    "c":{"x":40,"y":60}, "scope":{str(i):None for i in range(9)}})
        self.assertIn("a",r["logistics_sections"]["partial"])
        self.assertEqual(r["qualification_sections"]["recommended"],[])
        self.assertEqual(r["qualification_sections"]["promising"],[])

    def test_priorities_and_order(self):
        rows={"a":{"x":20,"y":20,"z":None},"b":{"x":20,"y":20,"z":20}}
        a=cities(rows)["a"]
        self.assertEqual(a["category"],"promising")
        self.assertEqual(cities(rows,{"z":"must_visit"})["a"]["category"],"insufficient")
        self.assertEqual(result(rows),result(dict(reversed(list(rows.items())))))

    def test_local_only_is_not_rail_zero(self):
        r=result({"a":{"x":"local"}})
        a=r["candidates"][0]
        self.assertEqual(a["qualification"]["short_ids"],[])
        self.assertIsNone(a["weighted_minimum_oneway"]["value"])
        self.assertFalse(a["qualification"]["operationally_confirmed"])
