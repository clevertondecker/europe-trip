"""REC07: explain, not rank, the existing REC02 output."""
import unittest
from copy import deepcopy
from test_rec02_recommendation import fixture
from base_recommendation_model import evaluate_matrix
from ux98_base_insights_presentation import logistics_card_facts

class ExplainableLogisticsTests(unittest.TestCase):
    def test_complete_group_and_ties(self):
        result=evaluate_matrix(fixture({"a":{"x":20,"y":60},"b":{"x":30,"y":60},"c":{"x":20,"y":60}}))
        self.assertEqual(result["logistics_sections"]["demonstrated"],["a","c"])
        self.assertEqual(result["highlight_ids"],["a","c"])
        a=result["candidates"][0]["logistics"]
        self.assertEqual(a["pairs"][0]["wins"],1)
        self.assertEqual(a["pairs"][0]["ties"],1)
        self.assertEqual(a["pairs"][1]["outcome"],"tie")

    def test_local_and_different_coverage_do_not_promote(self):
        matrix=fixture({"a":{"x":20,"y":40,"z":25},"b":{"x":80,"y":100,"z":"local"},
                        "c":{"x":10,"y":None,"z":None}},{"z":"must_visit"})
        before=deepcopy(matrix)
        result=evaluate_matrix(matrix)
        self.assertEqual(result["logistics_sections"]["demonstrated"],[])
        self.assertEqual(result["logistics_sections"]["partial"],[])
        b=result["candidates"][1]
        self.assertEqual(b["logistics"]["category"],"investigate")
        self.assertEqual(b["logistics"]["must_visit_local"],["z"])
        self.assertEqual(b["logistics"]["pairs"][0]["losses"],2)
        self.assertEqual(matrix,before)
        facts=logistics_card_facts(b,{"z":"Local desejado"},{"a":{"name":"Outra base"}})
        self.assertTrue(any("Local desejado" in x for x in facts["lines"]))
        self.assertIn("sem vantagem ampla",facts["heading"])

    def test_partial_same_subset_only(self):
        result=evaluate_matrix(fixture({"a":{"x":20,"y":40,"z":None},"b":{"x":60,"y":80,"z":None}},
                                       {"z":"must_visit"}))
        self.assertEqual(result["logistics_sections"]["partial"],["a"])
        self.assertEqual(result["logistics_sections"]["demonstrated"],[])
        self.assertEqual(result["candidates"][0]["logistics"]["pairs"][0]["must_visit_omitted"],["z"])

    def test_bands_partition_and_no_imputed_zero(self):
        matrix=fixture({"a":{"a":60,"b":61,"c":120,"d":121,"e":180,"f":181,
                             "g":"local","h":None,"i":None,"j":None}})
        matrix["evidence"]["cells"]["a","h"]["rec06_reference"]={"mode":"multimodal"}
        matrix["evidence"]["cells"]["a","i"]["rec06_reference"]={"mode":"noncomparable"}
        v=evaluate_matrix(matrix)["candidates"][0]["logistics"]
        self.assertEqual(v["bands"],{"up_to_60":["a"],"61_to_120":["b","c"],
            "121_to_180":["d","e"],"over_180":["f"],"local":["g"],"nonrail":["h"],
            "inconclusive":["i"],"unknown":["j"]})
        self.assertEqual(sum(map(len,v["bands"].values())),v["scope_count"])

    def test_actual_scope_and_belfort_comparison(self):
        from base_recommendation_model import recommend_bases
        from rec06_base_research_model import current_projection_options
        from trip01_supplemental_discovery import build_exploration_discovery
        from ux502_destination_interests_model import empty_interests,set_interest
        from recommendation_scope_model import confirm_scope
        ids=["basel","belfort","colmar","freiburg","haut_koenigsbourg","interlaken",
             "obernai","paris","riquewihr","strasbourg","vianden"]
        discovery=build_exploration_discovery()
        wishes=empty_interests()
        for d in ids:
            wishes=set_interest(wishes,d,"interested",discovery)
        scope=confirm_scope(wishes,ids,discovery)
        result=recommend_bases(wishes,scope,discovery=discovery,projection_options=current_projection_options())
        candidates={c["base_id"]:c for c in result["candidates"]}
        self.assertEqual(set(sum(result["logistics_sections"].values(),[])),set(candidates))
        for base in ("mulhouse","belfort","colmar","strasbourg","freiburg"):
            c=candidates[base]
            v=c["logistics"]
            self.assertEqual(sum(map(len,v["bands"].values())),len(ids))
            print("REC07_SCOPE",base,v["category"],v["bands"])
        pair=next(p for p in candidates["belfort"]["logistics"]["pairs"] if p["peer_id"]=="mulhouse")
        self.assertFalse(pair["equivalent"])
        self.assertEqual(pair["wins"]+pair["ties"]+pair["losses"],len(pair["destination_ids"]))
        self.assertIn("belfort",pair["local_ids"])
        self.assertFalse(result["official_plan_modified"])
