import unittest
from copy import deepcopy
from base_recommendation_model import evaluate_matrix
from rec03a_suggestions_ui import _featured_ids
from test_rec02_recommendation import fixture
from rec06_base_research_model import load_rec06
from tools.audit_rec12_recommendations import binary_category
from ux97_comparison_visual_ui import _cell_html

class Rec06Tests(unittest.TestCase):
    def test_data_separates_rail_and_other_modes(self):
        data = load_rec06()
        self.assertTrue(data["by_pair"])
        self.assertEqual({x["mode"] for x in data["by_pair"].values()},
                         {"rail", "multimodal", "noncomparable"})
        refs={x["source_url"] for x in data["housing"]}
        self.assertTrue({
            "https://www.morningcroissant.com/apts/alsace-chic-colmar-45779",
            "https://www.morningcroissant.com/apts/flat-2-rooms-colmar-gare-45245",
            "https://www.morningcroissant.com/apts/city-centre-apartment-with-parking-35576",
            "https://www.morningcroissant.com/apts/le-clair-obscur-45150",
            "https://www.morningcroissant.fr/appartement/electricite-et-internet-inclus-45041",
            "https://www.morningcroissant.fr/appartement/proche-gare-t2-45m2-parking-38959",
            "https://www.morningcroissant.com/apts/a-new-and-comfortable-flat-41263",
            "https://www.morningcroissant.fr/appartement/appartement-strasbourg-34361",
        } <= refs)
        self.assertEqual(len(data["urban"]), 4)
        self.assertEqual(sum(x["base_id"] == "selestat" for x in data["urban"]), 1)
        self.assertTrue(all(not x["valid_for_2027"] and not x["return_verified"] for x in data["by_pair"].values()))
        self.assertTrue(all(x["quote_total_eur"] is None for x in data["housing"]))
        original = deepcopy(data["by_pair"])
        data["by_pair"].clear()
        self.assertEqual(load_rec06()["by_pair"], original)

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

    def test_invalid_housing_maximum_rejected(self):
        import json
        from pathlib import Path
        from copy import deepcopy
        from rec06_base_research_model import validate_research
        raw=json.loads((Path(__file__).resolve().parents[1]/"data"/"rec06_base_research_2026_11.json").read_text(encoding="utf-8"))
        for invalid in (0, -1, True, 2.5, "3"):
            broken=deepcopy(raw)
            broken["housing"][0]["maximum_months"]=invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_research(broken)
        broken=deepcopy(raw)
        broken["housing"][0]["minimum_months"]=2
        broken["housing"][0]["maximum_months"]=1
        with self.assertRaises(ValueError):
            validate_research(broken)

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
        from composed_admission_assertions import data50b2_arlon_historical_pairs
        overlay=load_rec06()
        overlay["by_pair"] = data50b2_arlon_historical_pairs(self, overlay["by_pair"])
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
        from pathlib import Path
        import json
        from rec06_base_research_model import validate_research
        snapshot = Path(__file__).resolve().parents[1] / "docs/audits/data36_rec06_snapshot_2026_11.json"
        overlay=validate_research(json.loads(snapshot.read_text()))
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
        from tools.audit_rec11_evidence import frozen_overlay
        rows=frozen_overlay()["by_pair"]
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


    def _data35_inputs(self):
        import json
        from pathlib import Path
        audit_dir = Path(__file__).resolve().parents[1] / "docs" / "audits"
        baseline = json.loads((audit_dir / "data35_baseline_2026_11.json").read_text())
        review = json.loads((audit_dir / "data35_source_review_2026_11.json").read_text())
        # Immutable input snapshot from the confirmed DATA35 measurement.
        # Later research rounds must not alter this experiment.
        from rec06_base_research_model import validate_research
        snapshot = json.loads((audit_dir / "data35_rec06_snapshot_2026_11.json").read_text())
        return baseline, review, validate_research(snapshot)

    def test_data35_source_review_integrity(self):
        from datetime import date
        from tools.audit_rec12_recommendations import binary_category
        baseline, review, overlay = self._data35_inputs()
        keys = {(r["base_id"], r["destination_id"]) for r in review["rows"]}
        self.assertEqual(len(keys), len(review["rows"]))
        self.assertEqual(len(keys), review["summary"]["added"])
        self.assertEqual(review["baseline_sha"], baseline["base_sha"])
        days = ("monday","tuesday","wednesday","thursday","friday","saturday","sunday")
        for r in review["rows"]:
            key = (r["base_id"], r["destination_id"])
            actual = overlay["by_pair"][key]
            if r["status"] == "cache_not_reproduced":
                self.assertFalse(r["reopened_after_inclusion"])
            else:
                self.assertTrue(r["reopened_after_inclusion"])
            self.assertEqual(r["source_url"], actual["source_url"])
            self.assertEqual(r["selected_duration_min"], actual["duration_min"])
            self.assertEqual(r["selected_average_min"], actual["average_min"])
            self.assertEqual(r["service_date"], actual["service_date"])
            self.assertEqual(r["mode"], actual["mode"])
            self.assertFalse(actual["return_verified"])
            self.assertFalse(actual["valid_for_2027"])
            if r["status"] == "revised":
                self.assertEqual(actual["quality_review"]["status"], "revised")
            if r["status"] == "inconclusive":
                self.assertEqual(actual["mode"], "noncomparable")
                self.assertFalse(r["eligible_for_coverage_evaluation"])
            if actual["kind"] == "official_dated_rail":
                self.assertIsNotNone(actual["service_sample"])
                self.assertEqual(r["weekday_sample"], days[date.fromisoformat(actual["service_date"]).weekday()])
                self.assertEqual(actual["capture_origin"], r["capture_origin"])
                self.assertEqual(actual["capture_review"], r["capture_review"])
                if actual["capture_origin"] == "cache":
                    self.assertIn(r["status"], ("cache_not_reproduced","cache_reread"))
                    self.assertFalse(r["eligible_for_coverage_evaluation"])
                if r["weekday_sample"] not in ("saturday","sunday"):
                    self.assertIn("dia útil", actual["notes"])
                if actual["service_sample"]["transfers"] == 0:
                    self.assertNotIn("transferência", actual["notes"])
                self.assertNotIn("1 conexões", actual["notes"])
        summary = review["summary"]
        self.assertEqual(summary["cache_not_reproduced"], sum(r["status"] == "cache_not_reproduced" for r in review["rows"]))
        self.assertEqual(summary["cache_reread"], sum(r["status"] == "cache_reread" for r in review["rows"]))
        self.assertEqual(summary["eligible_new_gaps"], sum(r["baseline_gap"] and r["eligible_for_coverage_evaluation"] for r in review["rows"]))
        self.assertEqual(summary["weekday_samples"] + summary["weekend_samples"], summary["official"])
        self.assertEqual(summary["documentary_new_gaps"], sum(r["baseline_gap"] and r["mode"] != "noncomparable" for r in review["rows"]))
        saver = overlay["by_pair"]["saverne","belfort"]
        self.assertEqual(saver["destination_station"], "Belfort-Ville")
        self.assertEqual((saver["duration_min"], saver["average_min"]), (132,174))
        self.assertIn("230 min", saver["notes"])
        self.assertEqual(saver["capture_review"], "secondary_summary_reproduced")



    def test_data35_catalogue_coverage_measurement(self):
        import json
        from base_recommendation_model import recommend_bases
        from base_research_expanded_model import load_research
        from recommendation_scope_model import confirm_scope
        from trip01_supplemental_discovery import build_exploration_discovery
        from ux502_destination_interests_model import empty_interests, set_interest
        from ux87_inline_base_comparison_ui import project_inline_comparison
        from rec06_base_research_model import complete_nonrail_reference

        baseline, review, overlay = self._data35_inputs()
        ids = baseline["scope"]
        keys = {(r["base_id"], r["destination_id"]) for r in review["rows"]}
        discovery = build_exploration_discovery()
        research = load_research(include_candidates=True)
        interests = empty_interests()
        for dest in ids:
            interests = set_interest(interests, dest, baseline["priority"], discovery)
        scope = confirm_scope(interests, ids, discovery)
        original = deepcopy((interests, scope, overlay))
        old = deepcopy(overlay)
        old["by_pair"] = {k:v for k,v in old["by_pair"].items() if k not in keys}

        def calculate(extra):
            result = recommend_bases(interests, scope, discovery=discovery, research=research,
                                     projection_options={"rec06_overlay":extra})
            return {c["base_id"]:c for c in result["candidates"]}

        before, after = calculate(old), calculate(overlay)
        self.assertEqual(set(before), set(after))
        self.assertEqual(len(after), 34)
        self.assertEqual(len(after)*len(ids), baseline["denominator"])
        expected = {r["base_id"]:r for r in baseline["rows"]}
        self.assertEqual(set(expected), set(before))
        rows = []
        for base in sorted(after):
            p, q = before[base]["qualification"], after[base]["qualification"]
            ref = expected[base]
            self.assertEqual((p["documented"]["numerator"], p["assessed"]["numerator"],
                              binary_category(p), p["near_scope"]["numerator"]),
                             (ref["documented"], ref["assessed"], ref["qualification"], ref["near"]), base)
            for field, recorded in (("gap_ids","gaps"),("disputed_ids","disputed"),("inconclusive_ids","inconclusive")):
                self.assertEqual(sorted(p[field]), sorted(ref[recorded]), (base, field))
            additions = [r for r in review["rows"] if r["base_id"] == base and r["baseline_gap"]]
            expected_doc = p["documented"]["numerator"] + sum(r["mode"] != "noncomparable" for r in additions)
            expected_assessed = p["assessed"]["numerator"] + sum(r["eligible_for_coverage_evaluation"] for r in additions)
            self.assertEqual(q["documented"]["numerator"], expected_doc, base)
            self.assertEqual(q["assessed"]["numerator"], expected_assessed, base)
            for dest in ids:
                prev, now = before[base]["evidence"][dest], after[base]["evidence"][dest]
                if (base, dest) not in keys:
                    self.assertEqual(prev, now)
                if prev["display_min"] is not None or prev["category"] == "local":
                    self.assertEqual(prev["display_min"], now["display_min"])
                if (base,dest) in keys and overlay["by_pair"][(base,dest)].get("capture_origin") == "cache":
                    self.assertEqual(now["status"], "unreproduced_snapshot")
                    self.assertEqual(now["display_basis"], "rec06_rail_reference")
                    self.assertIn(dest, q["disputed_ids"])
                    self.assertNotIn(dest, q["rail_ids"])
                if (base,dest) in keys and overlay["by_pair"][(base,dest)]["mode"] == "noncomparable":
                    self.assertNotEqual(now.get("display_basis"), "rec06_rail_reference")
                    self.assertFalse(complete_nonrail_reference(now))
            rows.append({"base_id":base, "before_documented":p["documented"]["numerator"],
                         "after_documented":q["documented"]["numerator"],
                         "before_assessed":p["assessed"]["numerator"],
                         "after_assessed":q["assessed"]["numerator"],
                         "before_qualification":p["category"], "after_qualification":q["category"],
                         "after_gaps":q["gap_ids"],"after_disputed":q["disputed_ids"],
                         "after_inconclusive":q["inconclusive_ids"],
                         "after_near":q["near_scope"]["numerator"]})
        for base in ("angers","annecy","rennes"):
            self.assertGreater(after[base]["qualification"]["assessed"]["numerator"], 0, base)
        for group in [sorted(after)[i:i+4] for i in range(0,len(after),4)]:
            projection = project_inline_comparison(interests,scope,group,discovery=discovery,
                                                   research=research,rec06_overlay=overlay)
            for base in group:
                for dest in ids:
                    self.assertEqual(projection["cells"][(base,dest)], after[base]["evidence"][dest])
        self.assertEqual((interests,scope,overlay), original)
        totals = {field:sum(r[field] for r in rows) for field in
                  ("before_documented","after_documented","before_assessed","after_assessed")}
        self.assertEqual(totals["before_documented"], baseline["total"]["documented"])
        self.assertEqual(totals["before_assessed"], baseline["total"]["assessed"])
        self.assertEqual(totals["after_documented"], totals["before_documented"] + review["summary"]["documentary_new_gaps"])
        self.assertEqual(totals["after_assessed"], totals["before_assessed"] + review["summary"]["eligible_new_gaps"])
        print("DATA35_RESULT", json.dumps({"denominator":baseline["denominator"],
                                          "totals":totals,"rows":rows}, ensure_ascii=False))
