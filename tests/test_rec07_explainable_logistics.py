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
        self.assertEqual(a["complete_tied_peer_ids"],["c"])
        self.assertEqual(logistics_card_facts(result["candidates"][0],{}, {})["rail_count"],2)

    def test_local_and_different_coverage_do_not_create_full_winner(self):
        matrix=fixture({"a":{"x":20,"y":40,"z":25},"b":{"x":80,"y":100,"z":"local"},
                        "c":{"x":10,"y":None,"z":None}},{"z":"must_visit"})
        before=deepcopy(matrix)
        result=evaluate_matrix(matrix)
        self.assertEqual(result["logistics_sections"]["demonstrated"],[])
        self.assertEqual(result["logistics_sections"]["partial"],["a"])
        b=result["candidates"][1]
        self.assertEqual(b["logistics"]["category"],"investigate")
        self.assertEqual(b["logistics"]["must_visit_local"],["z"])
        self.assertEqual(b["logistics"]["pairs"][0]["losses"],2)
        self.assertEqual(matrix,before)
        facts=logistics_card_facts(b,{"z":"Local desejado"},{"a":{"name":"Outra base"}})
        self.assertIn("Local desejado",facts["advantage"])
        self.assertEqual(facts["local_count"],1)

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

    def test_ux135_card_partition_selection_and_no_mutation(self):
        from ux99_base_cards_presentation import logistics_distribution
        matrix=fixture({"a":{"x":20,"y":200,"z":"local","w":None},
                        "b":{"x":50,"y":220,"z":30,"w":None},
                        "c":{"x":10,"y":100,"z":30,"w":None}})
        result=evaluate_matrix(matrix)
        before=deepcopy(result)
        candidates={c["base_id"]:c for c in result["candidates"]}
        names={"x":"Basel","y":"Paris","z":"Local","w":"Vianden"}
        cities={"a":{"name":"Base A"},"b":{"name":"Base B"},"c":{"name":"Base C"}}
        priorities={d:"interested" for d in names}
        for selected in ((),("a",),("a","b"),("a","c"),("a","b","c")):
            for base in candidates:
                facts=logistics_card_facts(candidates[base],names,cities,
                    candidates=candidates,priorities=priorities,selected=selected)
                self.assertEqual(sum(b["count"] for b in facts["bands"]),4)
                self.assertEqual(facts["rail_count"]+facts["local_count"]+
                                 facts["nonrail_count"]+facts["gap_count"],4)
                text=" ".join(x or "" for x in (facts["heading"],facts["summary"],
                                                facts["advantage"],facts["limitation"]))
                self.assertNotIn("ponderado",text)
                for peer in set(candidates)-set(selected)-{base}:
                    self.assertNotIn(cities[peer]["name"],text)
                html=logistics_distribution(facts)
                self.assertIn("Distribuição dos destinos",html)
                self.assertIn("25.0000%",html)
        self.assertEqual(result,before)

    def test_ux135_sparse_modes_and_zero_scope(self):
        matrix=fixture({"a":{"x":None,"y":None,"z":None},"b":{"x":None,"y":None,"z":None}})
        matrix["evidence"]["cells"]["a","x"]["rec06_reference"]={"mode":"multimodal",
            "kind":"official_bus_timetable","duration_kind":"service_duration","duration_min":45,
            "origin_station":"A","destination_station":"X","source_url":"https://example.com","notes":"Published service"}
        matrix["evidence"]["cells"]["a","y"]["rec06_reference"]={"mode":"noncomparable"}
        result=evaluate_matrix(matrix)
        a,b=result["candidates"]
        facts=logistics_card_facts(a,{}, {})
        self.assertEqual((facts["rail_count"],facts["nonrail_count"],facts["gap_count"]),(0,1,2))
        self.assertEqual(logistics_card_facts(b,{}, {})["heading"],
                         "Ainda faltam referências de transporte")
        self.assertIsNone(logistics_card_facts(b,{}, {})["advantage"])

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
        for base in ("mulhouse","belfort","colmar","strasbourg","freiburg","aachen","arlon"):
            facts=logistics_card_facts(candidates[base],{d["id"]:d.get("name",d["id"]) for d in result["destinations"]},{},
                candidates=candidates,priorities={d["id"]:d["priority"] for d in result["destinations"]},
                selected=("mulhouse","belfort","colmar","freiburg"))
            self.assertEqual(sum(x["count"] for x in facts["bands"]),11)
        pair=next(p for p in candidates["belfort"]["logistics"]["pairs"] if p["peer_id"]=="mulhouse")
        self.assertFalse(pair["equivalent"])
        self.assertEqual(pair["wins"]+pair["ties"]+pair["losses"],len(pair["destination_ids"]))
        self.assertIn("belfort",pair["local_ids"])
        self.assertFalse(result["official_plan_modified"])
        print("REC07_PAIR", "belfort", "mulhouse", pair)
        for base in ("mulhouse","strasbourg","colmar","freiburg","belfort"):
            for p in candidates[base]["logistics"]["pairs"]:
                if p["peer_id"] in ("mulhouse","strasbourg","colmar","freiburg","belfort") and base < p["peer_id"]:
                    print("REC07_ACTUAL",base,p["peer_id"],p["outcome"],p["wins"],p["ties"],p["losses"],
                          p["destination_ids"],p["omitted_destination_ids"],p["local_ids"],p["peer_local_ids"])

    def test_examples_follow_selection_and_priorities_without_changing_math(self):
        from base_recommendation_model import comparison_examples, comparison_routes
        result=evaluate_matrix(fixture({"a":{"x":10,"y":20},"b":{"x":40,"y":50},
                                        "c":{"x":11,"y":22},"d":{"x":5,"y":10}},
                                       {"x":"must_visit"}))
        c={row["base_id"]:row for row in result["candidates"]}
        v=c["a"]["logistics"]
        before=deepcopy(result)
        self.assertIn("c",comparison_examples(v["pairs"],["c"]))
        self.assertIn("d",comparison_examples(v["pairs"],["c"]))
        p=next(p for p in v["pairs"] if p["peer_id"]=="c")
        self.assertNotIn("routes",p)
        self.assertEqual(comparison_routes(c["a"],c["c"],p,{"x":"must_visit","y":"interested"})[0]["minutes"],10)
        self.assertEqual(before,result)

    def test_conditional_tie_and_priority_change(self):
        m=fixture({"a":{"x":10,"y":50,"z":"local"},"b":{"x":50,"y":10,"z":None}})
        a=evaluate_matrix(m)["candidates"][0]
        self.assertEqual(a["logistics"]["pairs"][0]["outcome"],"tie")
        self.assertEqual(a["logistics"]["category"],"partial")
        m["comparison"]["destinations"][0]["priority"]="must_visit"
        r=evaluate_matrix(m)
        self.assertEqual(r["candidates"][0]["logistics"]["pairs"][0]["outcome"],"win")
        self.assertFalse(r["global_ranking"])

    def test_measured_projection_cost_real_scope_and_catalog(self):
        import json
        from time import perf_counter
        from unittest.mock import patch
        from statistics import median
        import base_recommendation_model as engine
        from base_recommendation_evidence_model import build_recommendation_matrix
        from rec06_base_research_model import current_projection_options
        from trip01_supplemental_discovery import build_exploration_discovery
        from ux502_destination_interests_model import empty_interests,set_interest
        from comparison_destinations_model import active_ids
        discovery=build_exploration_discovery()
        scope=["basel","belfort","colmar","freiburg","haut_koenigsbourg","interlaken",
               "obernai","paris","riquewihr","strasbourg","vianden"]
        original=engine._explain_logistics
        for label,ids in (("11_destinations",scope),
                          ("full_catalog",[d["id"] for d in discovery["destinations"]])):
            wishes=empty_interests()
            for d in ids:
                wishes=set_interest(wishes,d,"must_visit" if d in ("basel","paris") else "interested",discovery)
            ids=active_ids(wishes,discovery)
            matrix=build_recommendation_matrix(wishes,ids,discovery=discovery,
                                              projection_options=current_projection_options())
            measurements=[]
            def measured(*args):
                t=perf_counter()
                out=original(*args)
                measurements.append(perf_counter()-t)
                return out
            with patch.object(engine,"_explain_logistics",side_effect=measured):
                for _ in range(3):
                    result=engine.evaluate_matrix(matrix)
            candidates=result["candidates"]
            pairs=[p for c in candidates for p in c["logistics"]["pairs"]]
            directions={(c["base_id"],p["peer_id"]):p for c in candidates for p in c["logistics"]["pairs"]}
            self.assertEqual(len(directions),len(pairs))
            for (a,b),p in directions.items():
                reverse=directions[b,a]
                self.assertEqual(p["wins"],reverse["losses"])
                self.assertEqual(p["ties"],reverse["ties"])
                self.assertNotIn("routes",p)
            print("REC07_BENCH",json.dumps({"scope":label,"bases":len(candidates),
                 "destinations":len(ids),"median_ms":round(median(measurements)*1000,3),
                 "max_ms":round(max(measurements)*1000,3),
                 "undirected_pairs":len(pairs)//2,"directed_summaries":len(pairs),
                 "directed_summary_bytes":len(json.dumps(pairs).encode()),
                 "duplicated_route_cells_avoided":sum(len(p["destination_ids"]) for p in pairs),
                 "sections":{k:len(v) for k,v in result["logistics_sections"].items()}}),flush=True)
            if label=="11_destinations":
                c={row["base_id"]:row for row in candidates}
                for a,b in (("mulhouse","belfort"),("mulhouse","strasbourg"),
                            ("mulhouse","colmar"),("mulhouse","freiburg")):
                    pair=directions.get((a,b))
                    print("REC07_PRIORITY",a,b,pair,flush=True)
                    self.assertIsNotNone(pair)
