import unittest
from copy import deepcopy
from base_recommendation_model import evaluate_matrix
from rec03a_suggestions_ui import _featured_ids
from test_rec02_recommendation import fixture
from rec06_base_research_model import load_rec06
from ux97_comparison_visual_ui import _cell_html

class Rec06Tests(unittest.TestCase):
    def test_data_separates_rail_and_other_modes(self):
        data = load_rec06()
        self.assertEqual(len(data["by_pair"]), 62)
        self.assertEqual(sum(x["mode"] == "rail" for x in data["by_pair"].values()), 23)
        self.assertEqual(len(data["housing"]), 4)
        self.assertEqual(len(data["urban"]), 3)
        self.assertTrue(all(not x["valid_for_2027"] and not x["return_verified"] for x in data["by_pair"].values()))
        self.assertTrue(all(x["quote_total_eur"] is None for x in data["housing"]))
        data["by_pair"].clear()
        self.assertEqual(len(load_rec06()["by_pair"]), 62)

    def test_rec02_time_and_local_highlights_are_preserved(self):
        result = evaluate_matrix(fixture({"slow":{"x":100,"y":100}, "fast":{"x":10,"y":20}}))
        self.assertEqual(_featured_ids(result), ["fast"])
        local = evaluate_matrix(fixture({"a":{"x":"local"}, "b":{"x":None}}, {"x":"must_visit"}))
        self.assertEqual(_featured_ids(local), ["a"])
        self.assertEqual(local["candidates"][0]["must_visit"]["local"], ["x"])
        self.assertEqual(local["candidates"][0]["must_visit"]["missing"], [])
        self.assertIsNone(local["candidates"][0]["weighted_minimum_oneway"]["value"])
        from ux98_base_insights_presentation import project_base_insights
        self.assertIn("imperdivel_local", [x["code"] for x in project_base_insights(local["candidates"][0])["advantages"]])
        tied = evaluate_matrix(fixture({str(i):{"x":20,"y":30} for i in range(6)}))
        self.assertEqual(_featured_ids(tied), [str(i) for i in range(6)])

    def test_multimodal_does_not_appear_as_rail_time(self):
        ref = load_rec06()["by_pair"][("colmar","riquewihr")]
        html = _cell_html({"category":"no_time", "display_min":None, "rec06_reference":ref})
        self.assertIn("Não comparável",html)
        self.assertIn("Conexão integral publicada",html)
        self.assertNotIn("ux97-cell-time",html)

    def test_real_scope_suggestions_and_inline_comparison_share_evidence(self):
        from base_recommendation_model import recommend_bases
        from base_research_expanded_model import load_research
        from recommendation_scope_model import confirm_scope
        from trip01_supplemental_discovery import build_exploration_discovery
        from ux502_destination_interests_model import empty_interests, set_interest
        from ux87_inline_base_comparison_ui import project_inline_comparison
        from trip_plan_model import BASES
        destinations = ["basel","belfort","colmar","freiburg","haut_koenigsbourg",
                        "interlaken","obernai","paris","riquewihr","strasbourg","vianden"]
        discovery = build_exploration_discovery()
        research = load_research(include_candidates=True)
        interests = empty_interests()
        for destination in destinations:
            interests = set_interest(interests, destination, "interested", discovery)
        scope = confirm_scope(interests, destinations, discovery)
        extra = load_rec06()
        result = recommend_bases(interests, scope, discovery=discovery, research=research,
                                 projection_options={"rec06_overlay": extra})
        by_base = {c["base_id"]: c for c in result["candidates"]}
        selected = ["belfort", "colmar", "freiburg", "mulhouse", "strasbourg"]
        projection = project_inline_comparison(interests, scope, selected, discovery=discovery,
                                               research=research, rec06_overlay=extra)
        for base in selected:
            for destination in destinations:
                self.assertEqual(projection["cells"][(base,destination)],
                                 by_base[base]["evidence"][destination])
        cell = projection["cells"][("colmar", "riquewihr")]
        self.assertEqual(cell["category"], "no_time")
        self.assertIsNone(cell["display_min"])
        self.assertEqual(cell["rec06_reference"]["duration_min"], 28)
        self.assertEqual(set(_featured_ids(result)), set(result["highlight_ids"]))
        from ux132_research_coverage_model import build_coverage_view
        coverage = build_coverage_view(discovery=discovery,research=research,
                                       projection_options={"rec06_overlay":extra})
        for base in selected:
            for destination in destinations:
                self.assertEqual(coverage["pairs"][(base,destination)]["cell"],
                                 projection["cells"][(base,destination)])
        from rec06_base_research_model import complete_nonrail_reference
        self.assertTrue(complete_nonrail_reference(cell))
        self.assertFalse(complete_nonrail_reference({"category":"local"}))
        self.assertFalse(complete_nonrail_reference({"category":"no_time","rec06_reference":{"mode":"noncomparable"}}))

    def test_housing_conditions_and_route_provenance(self):
        data = load_rec06()
        alsace = next(x for x in data["housing"] if x["name"] == "Alsace Chic")
        self.assertEqual(alsace["short_stay_surcharge_eur_month"], 100)
        self.assertIn("heating", alsace["utilities_excluded"])
        self.assertIsNone(alsace["internet_speed_mbps"])
        self.assertEqual(alsace["remote_work_suitability"], "unverified")
        b = data["by_pair"][("belfort","obernai")]
        self.assertEqual(b["duration_min"], 126)
        self.assertEqual(b["service_sample"]["duration_min"], 150)
        self.assertEqual(b["duration_kind"], "published_route_minimum")


    def test_selected_reference_has_independent_provenance(self):
        from unittest.mock import patch
        from rail_reference_projection_model import decorate_comparison
        key = ("belfort", "obernai")
        extra = load_rec06()["by_pair"][key]
        raw = {"rows":[{"base_id":key[0], "destination_id":key[1],
                        "evidence_status":"unknown", "minimum_oneway_min":None,
                        "source_url":"https://example.org/historical"}]}
        stale = {"display_basis":"unknown", "display_min":None,
                 "status":"unreproduced_snapshot", "arrival_station":"Wrong station",
                 "rechecked_average_min":999, "original_snapshot_average_min":998,
                 "average_provenance":"disagrees_with_current_page",
                 "source_url":"https://example.org/stale"}
        options = {name:{"by_pair":{}} for name in (
            "gap_overlay","connectivity_overlay","priority_overlay","lille_overlay",
            "data13_overlay","supplemental_overlay","candidate_overlay",
            "data25_overlay","data26c_overlay")}
        with patch("rail_reference_projection_model.planning_reference",return_value=stale):
            cell = decorate_comparison(raw, references={}, rec06_overlay={"by_pair":{key:extra}},
                                       **options)["cells"][key]
        self.assertEqual(cell["display_min"],126)
        self.assertEqual(cell["average_min"],180)
        self.assertEqual(cell["source_url"],extra["source_url"])
        self.assertEqual(cell["published_arrival_station"],extra["destination_station"])
        self.assertNotIn("arrival_station",cell)
        self.assertNotIn("rechecked_average_min",cell)
        self.assertNotIn("average_provenance",cell)
        self.assertFalse(cell["valid_for_2027"])

    def test_data33_directional_evidence_and_live_projection(self):
        from base_recommendation_model import recommend_bases
        from base_research_expanded_model import load_research
        from recommendation_scope_model import confirm_scope
        from trip01_supplemental_discovery import build_exploration_discovery
        from ux502_destination_interests_model import empty_interests, set_interest
        from ux87_inline_base_comparison_ui import project_inline_comparison
        from rec06_base_research_model import complete_nonrail_reference
        ids=["basel","belfort","colmar","freiburg","haut_koenigsbourg",
             "interlaken","obernai","paris","riquewihr","strasbourg","vianden","lucerne"]
        bases=["aachen","arlon","arras","trier","liege"]
        discovery=build_exploration_discovery()
        research=load_research(include_candidates=True)
        interests=empty_interests()
        for ident in ids:
            interests=set_interest(interests,ident,"interested",discovery)
        scope=confirm_scope(interests,ids,discovery)
        overlay=load_rec06()
        before=deepcopy((interests,scope,overlay))
        old=deepcopy(overlay)
        old["by_pair"]={k:v for k,v in old["by_pair"].items() if v["checked_at"]!="2026-11-29"}
        baseline=project_inline_comparison(interests,scope,bases,discovery=discovery,
                                           research=research,rec06_overlay=old)
        current=project_inline_comparison(interests,scope,bases,discovery=discovery,
                                          research=research,rec06_overlay=overlay)
        rec=recommend_bases(interests,scope,discovery=discovery,research=research,
                            projection_options={"rec06_overlay":overlay})
        rec_by_base={c["base_id"]:c for c in rec["candidates"]}
        for key,cell in current["cells"].items():
            self.assertEqual(cell,rec_by_base[key[0]]["evidence"][key[1]])
            original=baseline["cells"][key]
            if original["display_min"] is not None or original["category"]=="local":
                self.assertEqual(cell["display_min"],original["display_min"])
                self.assertEqual(cell["category"],original["category"])
        for key in (("aachen","belfort"),("arras","belfort"),("arras","obernai"),("arras","strasbourg")):
            self.assertEqual(current["cells"][key]["display_min"],overlay["by_pair"][key]["duration_min"])
            self.assertEqual(current["cells"][key]["category"],"reference_only")
        for key in (("aachen","vianden"),("arlon","vianden"),("arras","riquewihr"),("trier","vianden")):
            cell=current["cells"][key]
            self.assertIsNone(cell["display_min"])
            self.assertTrue(complete_nonrail_reference(cell))
        for key in (("arlon","belfort"),("arras","interlaken")):
            cell=current["cells"][key]
            self.assertIsNone(cell["display_min"])
            self.assertFalse(complete_nonrail_reference(cell))
        self.assertEqual((interests,scope,overlay),before)
        for base in bases:
            print("DATA33_COVERAGE",base,
                  sum(baseline["cells"][base,d]["display_min"] is not None for d in ids),
                  sum(current["cells"][base,d]["display_min"] is not None for d in ids),
                  sum(complete_nonrail_reference(current["cells"][base,d]) for d in ids))

    def test_data34_candidate_qualification_audit(self):
        from base_recommendation_model import recommend_bases
        from base_research_expanded_model import load_research
        from recommendation_scope_model import confirm_scope
        from trip01_supplemental_discovery import build_exploration_discovery
        from ux502_destination_interests_model import empty_interests, set_interest
        ids=["basel","belfort","colmar","freiburg","haut_koenigsbourg",
             "interlaken","obernai","paris","riquewihr","strasbourg","vianden"]
        added={"selestat","saint_louis","kehl","offenburg","saverne","haguenau","lorrach","baden_baden","karlsruhe"}
        discovery=build_exploration_discovery()
        research=load_research(include_candidates=True)
        interests=empty_interests()
        for ident in ids:
            interests=set_interest(interests,ident,"interested",discovery)
        scope=confirm_scope(interests,ids,discovery)
        overlay=load_rec06()
        old=deepcopy(overlay)
        old["by_pair"]={k:v for k,v in old["by_pair"].items() if k[0] not in added}
        before=deepcopy((interests,scope))
        def calculate(evidence):
            result=recommend_bases(interests,scope,discovery=discovery,research=research,
                                    projection_options={"rec06_overlay":evidence})
            return {c["base_id"]:c for c in result["candidates"]}
        baseline=calculate(old)
        current=calculate(overlay)
        self.assertEqual(set(baseline),set(current))
        for base,c in current.items():
            previous=baseline[base]
            q=c["qualification"]
            p=previous["qualification"]
            if base not in added:
                self.assertEqual(q,p)
            else:
                self.assertGreaterEqual(q["assessed"]["numerator"],p["assessed"]["numerator"])
                for dest in ids:
                    cell=previous["evidence"][dest]
                    if cell["display_min"] is not None or cell["category"]=="local":
                        self.assertEqual(c["evidence"][dest]["display_min"],cell["display_min"])
            print("DATA34_QUALIFICATION",base,p["category"],q["category"],
                  p["assessed"]["numerator"],q["assessed"]["numerator"],
                  q["near_scope"]["numerator"],"pending",q["gap_ids"],
                  "disputed",q["disputed_ids"],"inconclusive",q["inconclusive_ids"])
        self.assertEqual((interests,scope),before)
        castle=current["selestat"]["evidence"]["haut_koenigsbourg"]
        self.assertIsNone(castle["display_min"])
        self.assertEqual(castle["rec06_reference"]["duration_min"],30)

    def test_data34_quality_rechecks_preserve_original_and_fail_closed(self):
        from rec06_base_research_model import complete_nonrail_reference, _validate_quality_review
        from rec10_recommendation_policy import _integral_option
        rows=load_rec06()["by_pair"]
        expected={
            ("saverne","obernai"):(67,112,"rail",67,113),
            ("saverne","freiburg"):(105,151,"rail",104,146),
            ("karlsruhe","obernai"):(102,153,"rail",99,153),
            ("haguenau","haut_koenigsbourg"):(181,None,"multimodal",156,None),
            ("offenburg","haut_koenigsbourg"):(148,None,"noncomparable",148,None),
            ("baden_baden","haut_koenigsbourg"):(198,None,"noncomparable",198,None),
        }
        for key,(minutes,average,mode,old_minutes,old_average) in expected.items():
            with self.subTest(key=key):
                row=rows[key]
                review=row["quality_review"]
                self.assertEqual((row["duration_min"],row["average_min"],row["mode"]),
                                 (minutes,average,mode))
                self.assertEqual((review["original"]["duration_min"],review["original"]["average_min"]),
                                 (old_minutes,old_average))
                self.assertEqual(review["source_url"],row["source_url"])
                self.assertFalse(row["valid_for_2027"])
                self.assertFalse(row["return_verified"])
                _validate_quality_review(row)
                if mode=="noncomparable":
                    cell={"category":"no_time","display_min":None,"rec06_reference":row}
                    self.assertFalse(complete_nonrail_reference(cell))
                    self.assertIsNone(_integral_option(cell))
                    promoted=deepcopy(row)
                    promoted.update(mode="multimodal",kind="secondary_complete_option",
                                    duration_kind="published_option_duration")
                    with self.assertRaises(ValueError):
                        _validate_quality_review(promoted)
                else:
                    self.assertEqual(review["status"],"revised")
                    corrupted=deepcopy(row)
                    corrupted["duration_min"]+=1
                    with self.assertRaises(ValueError):
                        _validate_quality_review(corrupted)
