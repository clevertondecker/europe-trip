"""BASE02: supported planning is independent of evidence completeness."""
import unittest
from copy import deepcopy
from attractions_model import load_attractions, load_base_routes, route_for, validate_routes, places_for_base, VALID_BASES
from trip_plan_model import new_plan, BASES
from base_scenario_model import base_options
from rec04_candidate_capabilities import capability_for
from planning_workflow_model import preview_settings, approve_settings
from city_decision_model import compare_city_decisions, review_base_application
from data_model import load_data
from outing_guide_model import build_outing_guide
from unittest.mock import patch

class Base02Tests(unittest.TestCase):
    def test_explicit_adoption_and_capabilities(self):
        plan=new_plan()
        before=deepcopy(plan)
        options={x["id"]:x for x in base_options()}
        self.assertTrue(options["colmar"]["official_supported"])
        self.assertEqual(BASES-VALID_BASES,{"colmar"})
        self.assertTrue(capability_for("colmar")["official_plan_supported"])
        self.assertFalse(capability_for("colmar")["rental_quote_2027_available"])
        result=compare_city_decisions(plan,["colmar"],["strasbourg"],
            {"mulhouse":None,"colmar":None},load_data(),False,60,6.3)
        review=review_base_application(plan,result,"colmar")
        self.assertEqual(approve_settings(plan,review),before)
        changed=approve_settings(plan,review,confirmed=True)
        self.assertEqual(changed["base_city"],"colmar")
        self.assertEqual(changed["revision"],plan["revision"]+1)
        self.assertEqual(plan,before)
        with self.assertRaises(ValueError):
            preview_settings(plan,{"base_city":"freiburg"})

    def test_runtime_projection_does_not_modify_historical_data(self):
        routes=load_base_routes()
        catalog=load_attractions()
        before=deepcopy(routes)
        self.assertEqual(len(routes["routes"]),72)
        self.assertEqual(len(places_for_base(catalog,routes,"colmar")),18)
        local=route_for(routes,"colmar","colmar")
        self.assertIsNone(local["train_minutes_one_way"])
        self.assertIsNone(local["fare_eur_person_oneway"])
        for row in places_for_base(catalog,routes,"colmar"):
            self.assertFalse(row["route"]["eligible_2027"])
            self.assertFalse(row["route"]["weekend_return_verified"])
            self.assertIsNone(row["route"]["fare_eur_person_oneway"])
        self.assertEqual(routes,before)
        validate_routes(routes)
        with self.assertRaises(ValueError):
            route_for(routes,"freiburg","colmar")
        with self.assertRaises(ValueError):
            route_for(routes,"colmar","invalid")
        broken=deepcopy(routes)
        broken["routes"]=[r for r in broken["routes"] if r["id"]!="mulhouse__colmar"]
        with self.assertRaises(ValueError):
            route_for(broken,"mulhouse","colmar")

    def test_indicative_reference_is_not_promoted_to_station_time(self):
        routes=load_base_routes()
        ref={"category":"reference_only","minutes":27,"source":"https://example.org/reference",
             "basis":"2026-12-04","origin_station":"Colmar","destination_station":"Strasbourg",
             "transfers":0,"fare":10}
        with patch("base_change_model.known_route",return_value=ref):
            route=route_for(routes,"colmar","strasbourg")
            self.assertIsNone(route["train_minutes_one_way"])
            self.assertIsNone(route["fare_eur_person_oneway"])
            self.assertEqual(route["planning_reference"],ref)
            catalog=load_attractions()
            aid=next(a["id"] for a in catalog["attractions"] if a["destination_id"]=="strasbourg")
            guide=build_outing_guide(new_plan(base="colmar"),catalog,routes,"strasbourg",[aid])
            self.assertIsNone(guide["train_minutes_one_way"])
            self.assertIn("Transporte entre colmar e strasbourg",guide["cost_missing"])
            self.assertFalse(guide["route"]["weekend_return_verified"])


    def test_guide_with_unknown_route_renders(self):
        from streamlit.testing.v1 import AppTest
        script="""from trip_plan_model import new_plan
from attractions_model import load_attractions, load_base_routes
from outing_guide_model import build_outing_guide
from outing_guide_ui import render_outing_guide
catalog=load_attractions()
aid=next(a["id"] for a in catalog["attractions"] if a["destination_id"]=="strasbourg")
guide=build_outing_guide(new_plan(base="colmar"),catalog,load_base_routes(),"strasbourg",[aid])
render_outing_guide(guide,key_prefix="base02_test")
"""
        app=AppTest.from_string(script,default_timeout=90).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])

    def test_colmar_selection_requires_confirmation(self):
        from streamlit.testing.v1 import AppTest
        script="""import streamlit as st
from planning_session import active_plan
from base_explorer_model import load_exploration
from base_explorer_ui import _choose_base
plan=active_plan()
_choose_base(load_exploration(),plan,"colmar")
"""
        app=AppTest.from_string(script,default_timeout=90).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        original=deepcopy(app.session_state["advisor_plan"])
        self.assertTrue(app.button(key="base_explore_apply").disabled)
        app.checkbox(key="base_explore_apply_confirmation_colmar").check().run()
        app.button(key="base_explore_apply").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"]["base_city"],"colmar")
        self.assertEqual(app.session_state["advisor_plan"]["revision"],original["revision"]+1)
