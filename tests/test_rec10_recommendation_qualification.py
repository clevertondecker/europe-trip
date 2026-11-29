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
        self.assertEqual(q["b"]["category"],"recommended")
        self.assertEqual(q["b"]["must_long_ids"],["y"])
        q = cities({"a":{"x":30,"y":240,"z":None,"w":30}},{"y":"must_visit"})
        self.assertEqual(q["a"]["category"],"promising")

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

    def test_complete_bus_and_partial_village(self):
        m = fixture({"a":{"x":None,"y":None,"z":30}}, {"x":"must_visit"})
        cell=m["evidence"]["cells"]["a","x"]
        cell["rec06_reference"]={"mode":"multimodal","kind":"official_bus_timetable",
            "duration_kind":"service_duration","duration_min":28,"source_url":"https://example.com",
            "origin_station":"Origin","destination_station":"Destination","notes":"Published bus"}
        m["evidence"]["cells"]["a","y"]["village_connection"]={
            "segments":[{"minimum_min":10}],"segment_sum_min":10}
        q=evaluate_matrix(m)["candidates"][0]["qualification"]
        self.assertEqual(q["integral_other_minutes"],{"x":28})
        self.assertEqual(q["partial_ids"],["y"])
        self.assertEqual(q["must_pending_ids"],[])
        self.assertEqual(q["rail_ids"],["z"])
        self.assertEqual(q["category"],"promising")
        self.assertEqual(sum(map(len,q["practical_bands"].values())),3)

    def test_integral_village_review_not_segment_sum(self):
        m=fixture({"a":{"x":None}})
        m["evidence"]["cells"]["a","x"]["village_connection"]={
            "segments":[{"minimum_min":10}],"segment_sum_min":10,
            "full_journey_review":{"accepted_for_display":True,"endpoint_status":"destination_explicit_in_option",
                "duration_kind":"option_duration","duration_min":126,"source_url":"https://example.com","notes":"Full option"}}
        q=evaluate_matrix(m)["candidates"][0]["qualification"]
        self.assertEqual(q["integral_other_minutes"],{"x":126})
        self.assertEqual(q["short_ids"],[])
        self.assertEqual(q["partial_ids"],[])

    def test_card_disputed_both_sides_and_original_comparison(self):
        from ux98_base_insights_presentation import logistics_card_facts
        m=fixture({"a":{"x":10,"y":25},"b":{"x":20,"y":50}})
        m["evidence"]["cells"]["a","x"]["legacy_divergent_sources"]=True
        m["evidence"]["cells"]["b","y"]["legacy_divergent_sources"]=True
        r=evaluate_matrix(m)
        cs={c["base_id"]:c for c in r["candidates"]}
        self.assertEqual(cs["a"]["logistics"]["pairs"][0]["outcome"],"win")
        self.assertNotIn("relevant_relative_peer_ids",cs["a"]["qualification"])
        facts=logistics_card_facts(cs["a"],{"x":"Rejected","y":"Valid"}, {"b":{"name":"Peer"}},
                                  candidates=cs,priorities={"x":"interested","y":"interested"},selected=("a","b"))
        self.assertEqual(facts["rail_count"],1)
        self.assertEqual(next(b["count"] for b in facts["bands"] if b["key"]=="disputed"),1)
        self.assertNotIn("Rejected",facts["advantage"] or "")
        self.assertNotIn("Peer",facts["advantage"] or "")

    def test_real_scope_diagnostic(self):
        import json
        from base_recommendation_model import recommend_bases
        from rec06_base_research_model import current_projection_options
        from trip01_supplemental_discovery import build_exploration_discovery
        from ux502_destination_interests_model import empty_interests,set_interest
        from recommendation_scope_model import confirm_scope
        ids=["basel","belfort","colmar","freiburg","haut_koenigsbourg","interlaken",
             "obernai","paris","riquewihr","strasbourg","vianden"]
        bases=("mulhouse","strasbourg","colmar","freiburg","belfort","metz","nancy","aachen","arlon","arras","baden_baden")
        discovery=build_exploration_discovery()
        for mandatory in (False,True):
            wishes=empty_interests()
            for d in ids:
                wishes=set_interest(wishes,d,"must_visit" if mandatory and d=="paris" else "interested",discovery)
            scope=confirm_scope(wishes,ids,discovery)
            r=recommend_bases(wishes,scope,discovery=discovery,projection_options=current_projection_options())
            self.assertFalse(r["official_plan_modified"])
            self.assertEqual(len(sum(r["qualification_sections"].values(),[])),len(r["candidates"]))
            self.assertTrue(set(bases) <= {c["base_id"].replace("-","_") for c in r["candidates"]})
            for c in r["candidates"]:
                q=c["qualification"]
                self.assertEqual(sum(map(len,q["practical_bands"].values())),len(ids))
                if c["base_id"].replace("-","_") in bases:
                    print("REC10_REAL",json.dumps({"paris_mandatory":mandatory,"base":c["base_id"],**q},ensure_ascii=False),flush=True)

    def test_local_only_is_not_rail_zero(self):
        r=result({"a":{"x":"local"}})
        a=r["candidates"][0]
        self.assertEqual(a["qualification"]["short_ids"],[])
        self.assertIsNone(a["weighted_minimum_oneway"]["value"])
        self.assertFalse(a["qualification"]["operationally_confirmed"])
