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
        self.assertEqual(len(data["by_pair"]), 16)
        self.assertEqual(sum(x["mode"] == "rail" for x in data["by_pair"].values()), 6)
        self.assertEqual(len(data["housing"]), 4)
        self.assertEqual(len(data["urban"]), 3)
        self.assertTrue(all(not x["valid_for_2027"] and not x["return_verified"] for x in data["by_pair"].values()))
        self.assertTrue(all(x["quote_total_eur"] is None for x in data["housing"]))
        data["by_pair"].clear()
        self.assertEqual(len(load_rec06()["by_pair"]), 16)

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
