import unittest
from copy import deepcopy
from test_rec02_recommendation import fixture
from base_recommendation_model import evaluate_matrix
from rec09_base_fit_model import compose_base_decision,_interval_relation

def economic_fixture(bases,ids):
    return {"base_ids":bases,"basket":{"destination_ids":ids,"nights":59,"travelers":2},
            "cities":{b:{"name":b,"housing":{"same_window_observations":[],"rec06_listings":[],
                 "documentary_candidates":[]},"complete_cost_range_brl":None,
                 "documented_subtotal_range_brl":None,"missing_components":["housing"]}
                 for b in bases},"pairs":[]}

class BaseFitTest(unittest.TestCase):
    def test_tradeoff_and_unknown_remote(self):
        r=evaluate_matrix(fixture({"a":{"x":20,"y":40},"b":{"x":40,"y":80}}))
        e=economic_fixture(["a","b"],["x","y"])
        h={"cities":{b:{"hypothetical_full_basket_eur":v,"known_subtotal_eur":v,
                        "missing_categories":[]} for b,v in (("a",3000),("b",2000))}}
        before=deepcopy((r,e,h))
        out=compose_base_decision(r,e,{"cities":[]},hypotheses=h)
        self.assertTrue(out["pairs"][0]["tradeoff"])
        self.assertTrue(out["partial_conclusion_available"])
        self.assertAlmostEqual(out["cities"]["a"]["dimension_advantages"][0]["difference_min"],30)
        self.assertTrue(out["cities"]["b"]["alternative_with_pending_evidence"])
        self.assertEqual(out["pairs"][0]["hypothetical_difference_eur"],1000)
        self.assertEqual(out["decision_state"],"inconclusive")
        self.assertIsNone(out["recommended_base"])
        self.assertEqual((r,e,h),before)

    def test_partial_hypotheses_do_not_become_total_or_tradeoff(self):
        r=evaluate_matrix(fixture({"a":{"x":20,"y":40},"b":{"x":40,"y":80}}))
        e=economic_fixture(["a","b"],["x","y"])
        h={"cities":{b:{"hypothetical_full_basket_eur":None,"known_subtotal_eur":v,
                        "missing_categories":["outings"]} for b,v in (("a",3000),("b",2000))},
           "shared_categories":[{"category":"housing","amounts_eur":{"a":3000,"b":2000}}]}
        out=compose_base_decision(r,e,{"cities":[]},hypotheses=h)
        pair=out["pairs"][0]
        self.assertFalse(pair["tradeoff"])
        self.assertEqual(pair["hypothetical_relation"],"unknown")
        self.assertIsNone(pair["hypothetical_difference_eur"])
        self.assertEqual(pair["hypothetical_shared_categories"][0]["a_eur"],3000)
        self.assertIsNone(out["recommended_base"])
    def test_unknown_not_zero_and_local(self):
        r=evaluate_matrix(fixture({"a":{"x":20,"y":40,"z":"local"},
                                   "b":{"x":20,"y":40,"z":None}},{"z":"must_visit"}))
        e=economic_fixture(["a","b"],["x","y","z"])
        out=compose_base_decision(r,e,{"cities":[]})
        self.assertFalse(out["pairs"][0]["tradeoff"])
        self.assertEqual(out["pairs"][0]["logistics"]["outcome"],"tie")
        self.assertEqual(out["cities"]["a"]["logistics"]["must_visit_local"],["z"])
        self.assertFalse(out["cities"]["a"]["stay"]["two_person_remote_work_verified"])
        self.assertEqual(out["cities"]["b"]["logistics"]["must_visit_pending"],["z"])
        self.assertIsNone(out["pairs"][0]["balanced_advantage"])
    def test_intervals_and_scope(self):
        self.assertEqual(_interval_relation([100,120],[110,150]),"overlap")
        self.assertEqual(_interval_relation([100,120],[130,150]),"lower")
        self.assertEqual(_interval_relation([100,100],[100,100]),"tie")
        self.assertEqual(_interval_relation(None,[0,0]),"unknown")
        r=evaluate_matrix(fixture({"a":{"x":20},"b":{"x":40}}))
        with self.assertRaises(ValueError):
            compose_base_decision(r,economic_fixture(["a","b"],["y"]),{"cities":[]})
    def test_real_scope_and_render(self):
        from base_research_expanded_model import load_research
        from trip01_supplemental_discovery import build_exploration_discovery
        from ux502_destination_interests_model import empty_interests,set_interest
        from recommendation_scope_model import confirm_scope
        from base_recommendation_model import recommend_bases
        from rec06_base_research_model import current_projection_options
        from rec08_economic_comparison_model import project_economics
        from city_research_round2 import load_round2
        ids=["basel","belfort","colmar","freiburg","haut_koenigsbourg","interlaken",
             "obernai","paris","riquewihr","strasbourg","vianden"]
        bases=["strasbourg","mulhouse","colmar","freiburg","belfort"]
        discovery=build_exploration_discovery()
        research=load_research(include_candidates=True)
        wants=empty_interests()
        for d in ids:
            wants=set_interest(wants,d,"must_visit" if d=="basel" else "interested",discovery)
        scope=confirm_scope(wants,ids,discovery)
        rec=recommend_bases(wants,scope,discovery=discovery,research=research,
                            projection_options=current_projection_options())
        local={c["base_id"]:c["local_destination_ids"] for c in rec["candidates"] if c["base_id"] in bases}
        eco=project_economics(bases,ids,research=research,local_by_base=local)
        decision=compose_base_decision(rec,eco,load_round2())
        self.assertEqual(decision["base_ids"],bases)
        self.assertEqual(len(decision["pairs"]),10)
        self.assertFalse(decision["global_ranking"])
        self.assertIsNone(decision["recommended_base"])
        for base,row in decision["cities"].items():
            self.assertEqual(row["economics"]["missing_components"],eco["cities"][base]["missing_components"])
            print("REC09_ACTUAL",base,len(row["logistics"]["bands"]["up_to_60"]),
                  len(row["logistics"]["bands"]["local"]),row["economics"]["missing_components"],
                  len(row["stay"]["documentary_candidates"]),len(row["stay"]["listing_references"]),flush=True)
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from rec09_base_fit_model import compose_base_decision
from rec09_base_fit_ui import render_base_fit
from test_rec09_base_fit import economic_fixture
from test_rec02_recommendation import fixture
from base_recommendation_model import evaluate_matrix
r=evaluate_matrix(fixture({"a":{"x":20,"y":40},"b":{"x":40,"y":60}}))
render_base_fit(compose_base_decision(r,economic_fixture(["a","b"],["x","y"]),{"cities":[]}),{})
""",default_timeout=90).run()
        self.assertFalse(app.exception,str(app.exception))
        self.assertTrue(any("O que pesa na decisão" in m.value for m in app.markdown))
        self.assertTrue(any("Dados insuficientes" in m.value for m in app.info))
