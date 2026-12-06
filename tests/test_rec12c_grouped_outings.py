"""REC12C group partition, explicit direction and preserved recommendation."""
import unittest
from copy import deepcopy
from streamlit.testing.v1 import AppTest
from base_recommendation_model import evaluate_matrix, recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import current_projection_options
from rec12c_grouped_outings_model import group_hypotheses, project_grouped_outings
from test_rec02_recommendation import fixture
from tools.audit_rec12_recommendations import example_scope
from trip01_supplemental_discovery import build_exploration_discovery


class GroupedOutingsTests(unittest.TestCase):
    def test_scope_and_missing_direction(self):
        m = fixture({"a":{"interlaken":134,"lauterbrunnen":200,"wengen":220,"paris":90}},
                    {"wengen":"must_visit"})
        result = evaluate_matrix(m)
        before = deepcopy(result)
        view = project_grouped_outings(result,["a"])
        self.assertEqual(view["destination_count"],4)
        self.assertEqual(view["hypothetical_outing_count"],2)
        self.assertEqual(view["ungrouped"][0]["id"],"paris")
        self.assertEqual(view["groups"][0]["destinations"][-1]["priority"],"must_visit")
        legs = view["rows"][0]["legs"]
        self.assertEqual([l["role"] for l in legs],["entry","internal","internal","return"])
        self.assertEqual([l["minutes"] for l in legs],[134,20,12,None])
        self.assertEqual(legs[1]["origin_station"],"Interlaken Ost")
        self.assertEqual(legs[-1]["status"],"unknown")
        self.assertIsNone(view["rows"][0]["total_travel_minutes"])
        self.assertIsNone(view["rows"][0]["savings_minutes"])
        self.assertIsNone(view["weekends_required"])
        self.assertFalse(view["rows"][0]["weekend_feasible"])
        self.assertEqual(result,before)
        with self.assertRaises(ValueError):
            project_grouped_outings(result,["a","a"])
        with self.assertRaises(ValueError):
            project_grouped_outings(result,["missing"])

    def test_no_unselected_stop_or_reversed_reference(self):
        result=evaluate_matrix(fixture({"a":{"interlaken":90,"wengen":120}}))
        view=project_grouped_outings(result,["a"])
        self.assertEqual([d["id"] for d in view["groups"][0]["destinations"]],
                         ["interlaken","wengen"])
        self.assertEqual(view["rows"][0]["legs"][1]["status"],"unknown")
        result=evaluate_matrix(fixture({"interlaken":{"interlaken":"local","lauterbrunnen":None}}))
        view=project_grouped_outings(result,["interlaken"])
        legs=view["rows"][0]["legs"]
        self.assertEqual(legs[0]["status"],"local")
        self.assertIsNone(legs[0]["minutes"])
        # An explicit published return is context, not an inferred reversal.
        self.assertEqual(legs[-1]["status"],"corridor_context")
        self.assertEqual(legs[-1]["origin_station"],"Lauterbrunnen")
        self.assertEqual(legs[-1]["destination_station"],"Interlaken Ost")
        self.assertEqual(legs[-1]["minutes"],23)
        self.assertFalse(legs[-1]["return_verified"])
        self.assertFalse(legs[-1]["valid_for_2027"])
        # A different route with no directional return evidence stays unknown.
        result=evaluate_matrix(fixture({"a":{"interlaken":90,"lauterbrunnen":120}}))
        view=project_grouped_outings(result,["a"])
        self.assertEqual(view["rows"][0]["legs"][-1]["status"],"unknown")

    def test_no_group_for_single_and_alias(self):
        result=evaluate_matrix(fixture({"a":{"interlaken":90,"paris":60}}))
        self.assertFalse(group_hypotheses(result)["groups"])
        result=evaluate_matrix(fixture({"a":{"luxembourg_city":90,"vianden":120}}))
        view=group_hypotheses(result)
        self.assertEqual(view["groups"][0]["id"],"lux_vianden")
        self.assertEqual(view["groups"][0]["destinations"][0]["id"],"luxembourg_city")

    def test_real_scope_without_policy_dependency(self):
        discovery=build_exploration_discovery()
        interests,scope=example_scope(discovery)
        result=recommend_bases(interests,scope,discovery=discovery,
            research=load_research(include_candidates=True),
            projection_options=current_projection_options())
        before=deepcopy(result)
        preview=project_grouped_outings(result,["mulhouse","colmar","strasbourg"])
        self.assertEqual(preview["destination_count"],13)
        self.assertEqual(preview["hypothetical_outing_count"],10)
        self.assertEqual({g["id"] for g in preview["groups"]},
                         {"jungfrau","colmar_villages","strasbourg_obernai"})
        self.assertEqual(len(preview["rows"]),9)
        self.assertTrue(all(not r["valid_for_2027"] for r in preview["rows"]))
        self.assertEqual(result,before)


class GroupedOutingsUITests(unittest.TestCase):
    def test_open_panel_multiple_bases_shared_sources_and_switch_group(self):
        # Exercise the opt-in branch, not merely the collapsed default.
        result = evaluate_matrix(fixture({
            "a":{"interlaken":134,"lauterbrunnen":200,"wengen":220,
                 "colmar":30,"riquewihr":60},
            "b":{"interlaken":150,"lauterbrunnen":210,"wengen":230,
                 "colmar":50,"riquewihr":80},
        }))
        original = deepcopy(result)
        app = AppTest.from_string("""
import streamlit as st
from rec12c_grouped_outings_ui import render_grouped_outing_preview
result = st.session_state["fixture"]
names = {d["id"]: d["name"] for d in result["destinations"]}
render_grouped_outing_preview(result, names, ["a", "b"], lookup=lambda pairs: {})
""", default_timeout=30)
        app.session_state["fixture"] = result
        app.run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        app.checkbox(key="rec03a_rec12c_preview").check().run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertEqual(app.selectbox(key="rec03a_rec12c_group").value, "jungfrau")
        headings = [m.value for m in app.markdown]
        self.assertIn("**a · Alpes suíços · Jungfrau**", headings)
        self.assertIn("**b · Alpes suíços · Jungfrau**", headings)
        self.assertNotIn("**a · Colmar e Riquewihr**", headings)
        # Both bases deliberately use the same internal corridor URLs.
        self.assertEqual(len(app.get("link_button")), 4)
        app.selectbox(key="rec03a_rec12c_group").set_value("colmar_villages").run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        headings = [m.value for m in app.markdown]
        self.assertIn("**a · Colmar e Riquewihr**", headings)
        self.assertIn("**b · Colmar e Riquewihr**", headings)
        self.assertNotIn("**a · Alpes suíços · Jungfrau**", headings)
        self.assertEqual(app.session_state["fixture"], original)


class DirectedRecoveryTests(unittest.TestCase):
    def test_recovery_only_outside_matrix_and_no_reverse(self):
        result = evaluate_matrix(fixture({"a":{"interlaken":134,"lauterbrunnen":200},
                                          "interlaken":{"interlaken":"local","lauterbrunnen":None}}))
        before = deepcopy(result)
        requested = []
        def lookup(pairs):
            requested.extend(pairs)
            return {("lauterbrunnen","a"): {"status":"recovered_reference","minutes":201,
                "source_url":"https://example.test/return","valid_for_2027":False,"return_verified":False}}
        view = project_grouped_outings(result,["a"],recover=True,lookup=lookup,group_id="jungfrau")
        self.assertNotIn(("a","interlaken"),requested)
        self.assertNotIn(("interlaken","lauterbrunnen"),requested)
        self.assertEqual(len(requested),len(set(requested)))
        self.assertEqual(view["rows"][0]["legs"][-1]["minutes"],201)
        self.assertEqual(view["rows"][0]["independent_return_references"][0]["reference"]["status"],"unknown")
        self.assertEqual(result,before)

    def test_recovery_rejects_mismatched_direction_or_station_identity(self):
        from unittest.mock import patch
        from rec12c_grouped_outings_model import recover_directed_references, _directed_reference
        for origin, destination, returned_origin, returned_destination in (
            ("luxemburgo","vianden","vianden","luxembourg_city"),
            ("interlaken_ost","wengen","interlaken_west","wengen"),
            ("saint_louis","colmar","saint_louis_la_chaussee","colmar"),
            ("colmar_gare_sncf","riquewihr","colmar_place_scheurer_kestner","riquewihr"),
            ("riquewihr_poste","colmar","riquewihr_jacques_preiss","colmar"),
        ):
            with self.subTest(origin=origin,destination=destination):
                with patch("evidence_query_model.get_rail_evidence",return_value={
                    "origin_id":returned_origin,"destination_id":returned_destination,"observations":[],
                }):
                    with self.assertRaises(ValueError):
                        recover_directed_references([(origin,destination)],rail={},exploration={})
        for origin, destination in (("interlaken_west","lauterbrunnen"),
                                    ("riquewihr_jacques_preiss","colmar"),
                                    ("obernai","saint_louis_la_chaussee")):
            self.assertEqual(_directed_reference(origin,destination,{}, {},
                allow_corridor=True)["status"],"unknown")

    def test_recovery_checks_observation_direction_not_just_envelope(self):
        from unittest.mock import patch
        from rec12c_grouped_outings_model import recover_directed_references
        evidence = {"origin_id":"luxembourg_city","destination_id":"vianden",
                    "observations":[{"origin_id":"vianden","destination_id":"luxembourg_city"}]}
        with patch("evidence_query_model.get_rail_evidence",return_value=evidence):
            with self.assertRaisesRegex(ValueError,"Evidência direcional incompatível"):
                recover_directed_references([("luxemburgo","vianden")],rail={},exploration={})

    def test_recovery_aliases_preserve_canonical_pair(self):
        from rec12c_grouped_outings_model import recover_directed_references
        refs = recover_directed_references([("luxemburgo","vianden"),
                                            ("luxembourg_city","vianden")])
        self.assertEqual(set(refs),{("luxembourg","vianden")})
        self.assertFalse(refs["luxembourg","vianden"]["return_verified"])

    def test_real_projection_accepts_pairs_outside_recommendation(self):
        from rec12c_grouped_outings_model import recover_directed_references
        result = recover_directed_references([("strasbourg","colmar"),("colmar","strasbourg"),
                                               ("strasbourg","colmar"),("a_missing","b_missing")])
        self.assertEqual(len(result),3)
        self.assertEqual(result["strasbourg","colmar"]["status"],"recovered_reference")
        self.assertTrue(result["strasbourg","colmar"]["projection_qualified"])
        self.assertFalse(result["strasbourg","colmar"]["rec11_assessed"])
        self.assertEqual(result["a_missing","b_missing"]["status"],"unknown")
        self.assertTrue(all(not v["valid_for_2027"] for v in result.values()))


    def test_rejected_reference_keeps_context_without_promoting_it(self):
        from rec12c_grouped_outings_model import _directed_reference, directed_strategy_legs
        rejected = {"status":"unusable_reference","minutes":None,"source_url":None,
                    "valid_for_2027":False,"return_verified":False}
        result = _directed_reference("interlaken","lauterbrunnen",{}, {},
                                     allow_corridor=True,recovered={("interlaken","lauterbrunnen"):rejected})
        self.assertEqual(result["status"],"unusable_reference")
        self.assertIsNone(result["minutes"])
        self.assertEqual(result["corridor_context"]["origin_station"],"Interlaken Ost")
        self.assertEqual(directed_strategy_legs("a",["a","b"],strategy="individual"),
                         [("a","a","entry"),("a","a","return"),("a","b","entry"),("b","a","return")])
        self.assertEqual(directed_strategy_legs("a",["b","c"],strategy="reverse"),
                         [("a","c","entry"),("c","b","internal"),("b","a","return")])

    def test_real_panel_recovers_direction_without_mutating_result(self):
        discovery=build_exploration_discovery()
        interests,scope=example_scope(discovery)
        result=recommend_bases(interests,scope,discovery=discovery,
            research=load_research(include_candidates=True),projection_options=current_projection_options())
        before=deepcopy(result)
        app=AppTest.from_string("""
import streamlit as st
from rec12c_grouped_outings_ui import render_grouped_outing_preview
r=st.session_state["fixture"]
render_grouped_outing_preview(r,{d["id"]:d["name"] for d in r["destinations"]},
                             ["mulhouse","colmar","strasbourg"])
""", default_timeout=45)
        app.session_state["fixture"]=result
        app.run()
        app.checkbox(key="rec03a_rec12c_preview").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Retornos individuais" in c.value for c in app.caption))
        app.selectbox(key="rec03a_rec12c_group").set_value("colmar_villages").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["fixture"],before)


    def test_dated_corridor_samples_are_exact_and_context_only(self):
        from datetime import time
        from rec12c_grouped_outings_model import _directed_reference, CORRIDOR_SAMPLES
        self.assertEqual(len(CORRIDOR_SAMPLES),11)
        self.assertEqual(_directed_reference("obernai","strasbourg",{}, {},allow_corridor=True,
                                            include_dated_context=False)["status"],"unknown")
        for (a,b),sample in CORRIDOR_SAMPLES.items():
            with self.subTest(pair=(a,b)):
                ref=_directed_reference(a,b,{}, {},allow_corridor=False,recovered={})
                self.assertEqual(ref["status"],"corridor_context")
                start=time.fromisoformat(ref["departure_local"])
                end=time.fromisoformat(ref["arrival_local"])
                self.assertEqual(ref["minutes"],(end.hour*60+end.minute-start.hour*60-start.minute)%1440)
                self.assertFalse(ref["valid_for_2027"])
                self.assertFalse(ref["return_verified"])
                self.assertEqual(ref["duration_kind"],"dated_service")
        self.assertEqual(_directed_reference("riquewihr","colmar",{}, {},
            allow_corridor=True)["destination_station"],"COLMAR - Gare SNCF")
        self.assertEqual(_directed_reference("lauterbrunnen","interlaken",{}, {},
            allow_corridor=True)["destination_station"],"Interlaken Ost")
        selestat = _directed_reference("riquewihr","selestat",{}, {},allow_corridor=True)
        self.assertEqual(selestat["minutes"],40)
        self.assertEqual(selestat["source_kind"],"operator_timetable")
        self.assertEqual(_directed_reference("selestat","riquewihr",{}, {},
            allow_corridor=True)["status"],"unknown")
        swiss = _directed_reference("lauterbrunnen","interlaken",{}, {},allow_corridor=True)
        self.assertEqual(swiss["minutes"],23)
        self.assertEqual(swiss["source_kind"],"operator_timetable")
        for dest, duration, arrival in (("selestat",33,"20:04"), ("colmar",50,"20:21"),
                                        ("mulhouse",73,"20:44")):
            with self.subTest(return_destination=dest):
                ref = _directed_reference("obernai",dest,{}, {},allow_corridor=False)
                self.assertEqual(ref["status"],"corridor_context")
                self.assertEqual(ref["minutes"],duration)
                self.assertEqual(ref["arrival_local"],arrival)
                self.assertEqual(ref["service_date"],"2026-12-06")
                self.assertFalse(ref["return_verified"])
                self.assertEqual(_directed_reference(dest,"obernai",{}, {},
                    allow_corridor=True)["status"],"unknown")
        for origin, dest, duration, source_kind in (
            ("obernai","saverne",74,"operator_timetable"),
            ("obernai","saint_louis",94,"operator_timetable"),
            ("interlaken","mulhouse",159,"secondary_timetable"),
            ("lauterbrunnen","mulhouse",188,"secondary_timetable"),
        ):
            with self.subTest(origin=origin,dest=dest):
                ref = _directed_reference(origin,dest,{}, {},allow_corridor=False)
                self.assertEqual(ref["status"],"corridor_context")
                self.assertEqual(ref["minutes"],duration)
                self.assertEqual(ref["source_kind"],source_kind)
                self.assertFalse(ref["return_verified"])
                self.assertFalse(ref["valid_for_2027"])
                self.assertEqual(_directed_reference(dest,origin,{}, {},
                    allow_corridor=True)["status"],"unknown")
        self.assertEqual(_directed_reference("obernai","nancy",{}, {},
            allow_corridor=True)["status"],"unknown")
