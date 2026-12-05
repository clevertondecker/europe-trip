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
        self.assertEqual(legs[-1]["status"],"unknown")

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
render_grouped_outing_preview(result, names, ["a", "b"])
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
