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
        self.assertIn("colmar",BASES-VALID_BASES)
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
            preview_settings(plan,{"base_city":"basel"})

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
            route_for(routes,"basel","colmar")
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
        with patch("base_change_model.planning_route_reference",return_value=ref):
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
        before_review=deepcopy(app.session_state["advisor_plan"])
        app.button(key="base_explore_apply").click().run()
        self.assertEqual(app.session_state["advisor_plan"],before_review)
        app.button(key="fin12b_confirm_"+("base_explore_apply")).click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"]["base_city"],"colmar")
        self.assertEqual(app.session_state["advisor_plan"]["revision"],original["revision"]+1)


    def test_historical_label_is_not_operational_permission(self):
        routes=load_base_routes()
        for category in ("historical","reference_only","no_time"):
            for usable in (False,True):
                reference={"category":category,"minutes":27,"source":"https://example.org/rail",
                           "basis":"2026-12-04","label":"27 min","planning_usable":usable,
                           "origin_station":"Colmar","destination_station":"Strasbourg",
                           "comparability":"indicative_only_not_station_comparable"}
                resolver=lambda base,dest: reference
                with self.subTest(category=category,usable=usable):
                    route=route_for(routes,"colmar","strasbourg",reference_resolver=resolver)
                    self.assertIsNone(route["train_minutes_one_way"])
                    self.assertIsNone(route["fare_eur_person_oneway"])
                    self.assertFalse(route["weekend_return_verified"])
                    self.assertEqual(route["planning_reference"],reference)
        # No resolver call for a local or a legacy route.
        def forbidden(*args):
            raise AssertionError("legacy or local should not invoke research")
        route_for(routes,"colmar","colmar",reference_resolver=forbidden)
        route_for(routes,"mulhouse","colmar",reference_resolver=forbidden)

    def test_shared_financial_scope_includes_undated_destinations(self):
        from official_budget_model import planned_outing_costs, official_budget_for_plan
        from itinerary_flow_model import upsert_choice
        from base_scenario_impact import scenario_impact
        catalog=load_attractions()
        plan=upsert_choice(new_plan(),catalog,"strasbourg",[])
        original=deepcopy(plan)
        for base in sorted(BASES):
            draft={**plan,"base_city":base}
            costs=planned_outing_costs(draft)
            official=official_budget_for_plan(load_data(),False,draft)
            impact=scenario_impact(plan,load_data(),False,base)
            self.assertEqual(impact["destination_ids"],official["destination_ids"])
            self.assertIn("strasbourg",impact["destination_ids"])
            self.assertIn("Atividades a definir em strasbourg",costs["missing"])
            self.assertTrue(set(costs["missing"])<=set(impact["missing"]))
            self.assertFalse(impact["ready"])
        self.assertEqual(plan,original)
        invalid={**plan,"packages":{"removed-city":[]}}
        for base in sorted(BASES):
            impact=scenario_impact(invalid,load_data(),False,base)
            self.assertFalse(impact["outings_available"])
            self.assertIsNone(impact["known_tickets_brl"])
            self.assertIn("Passeios do plano não validados no catálogo atual",impact["missing"])

    def test_reference_projection_benchmark(self):
        from time import perf_counter
        from statistics import median
        catalog,routes=load_attractions(),load_base_routes()
        for base in ("mulhouse","colmar"):
            samples=[]
            for _ in range(3):
                start=perf_counter()
                result=places_for_base(catalog,routes,base)
                samples.append((perf_counter()-start)*1000)
                self.assertEqual(len(result),len(catalog["destinations"]))
            print("BASE02_ROUTE_BENCHMARK",base,
                  "first_ms",round(samples[0],3),"repeat_median_ms",round(median(samples[1:]),3),
                  "pairs",len(result))

    def test_full_app_colmar_adoption_outing_budget_and_private_restore(self):
        from pathlib import Path
        from streamlit.testing.v1 import AppTest
        from tests.nav_helpers import open_public
        from unittest.mock import Mock
        from official_budget_model import official_budget_for_plan
        from continuity_archive_model import import_archive
        from data_model import money_brl
        root=Path(__file__).resolve().parents[1]
        store=Mock()
        store.load.return_value=None
        store.save.return_value=10
        def clean(app):
            self.assertFalse(app.exception,[e.message for e in app.exception])
        # Production constructs a fresh store for each object. The plan mock
        # is intentionally not shared with independently scoped collections.
        # Those optional collections are not part of this journey.
        with patch("continuity_ui._private_store",return_value=store), \
             patch("private_city_studies_ui._study_store",return_value=None), \
             patch("quote_research_ui._store",return_value=None), \
             patch("housing_assisted_ui._store",return_value=None):
            app=AppTest.from_file(str(root/"app.py"),default_timeout=120).run()
            clean(app)
            original=deepcopy(app.session_state["advisor_plan"])
            open_public(app,"Explorar","Comparar bases")
            app.button(key="ux125b_open_base_studies").click().run()
            app.segmented_control(key="ux_compare_mode").set_value("Estudos de troca").run()
            app.multiselect(key="ux34_candidates").set_value(["colmar"]).run()
            clean(app)
            app.button(key="ux34_open_review").click().run()
            self.assertTrue(app.button(key="ux34_confirm_apply").disabled)
            self.assertEqual(app.session_state["advisor_plan"],original)
            app.checkbox(key="ux34_apply_ack").check().run()
            app.button(key="ux34_confirm_apply").click().run()
            clean(app)
            self.assertEqual(app.session_state["advisor_plan"]["base_city"],"colmar")
            open_public(app,"Planejar","Visão geral")
            app.button(key="ux125b_home_base_outings").click().run()
            clean(app)
            # The exploratory candidate can legitimately differ from the official
            # base. Return explicitly to the official context if necessary.
            if app.selectbox(key="attractions_scenario_base").value!="colmar":
                app.selectbox(key="attractions_scenario_base").set_value("colmar").run()
                clean(app)
            if app.session_state["ux_mode_value"]=="Simulação":
                open_public(app,"Planejar","Visão geral")
                app.button(key="ux_return_official").click().run()
                app.button(key="ux125b_home_base_outings").click().run()
                clean(app)
            self.assertEqual(app.selectbox(key="attractions_scenario_base").value,"colmar")
            self.assertEqual(app.session_state["ux_mode_value"],"Oficial")
            app.button(key="explore_open_strasbourg").click().run()
            clean(app)
            before_review=deepcopy(app.session_state["advisor_plan"])
            app.button(key="explore_save_strasbourg").click().run()
            self.assertEqual(app.session_state["advisor_plan"],before_review)
            app.button(key="fin12b_confirm_"+("explore_save_strasbourg")).click().run()
            clean(app)
            self.assertIn("strasbourg",app.session_state["advisor_plan"]["packages"])
            before_review=deepcopy(app.session_state["advisor_plan"])
            app.button(key="explore_schedule_add").click().run()
            self.assertEqual(app.session_state["advisor_plan"],before_review)
            app.button(key="fin12b_confirm_"+("explore_schedule_add")).click().run()
            clean(app)
            self.assertIn("strasbourg",app.session_state["advisor_plan"]["assignments"].values())
            open_public(app,"Planejar","Meus destinos")
            open_public(app,"Planejar","Organizar")
            plan=deepcopy(app.session_state["advisor_plan"])
            official=official_budget_for_plan(load_data(),False,plan)
            self.assertTrue(official["has_unknown_costs"])
            open_public(app,"Orçamento","Visão financeira")
            self.assertTrue(any("Referência histórica de orçamento" in m.value and money_brl(official["total"]) in m.value for m in app.markdown))
            open_public(app,"Orçamento","Simulações")
            self.assertEqual(app.selectbox(key="ux94_simulation_city").value,"colmar")
            app.checkbox(key="ux127_custom_simulation").check().run()
            clean(app)
            next(x for x in app.checkbox if x.label=="Consultar evidências de moradia").check().run()
            clean(app)
            self.assertTrue(any(x.label=="Referência para a cidade simulada" for x in app.selectbox))
            self.assertEqual(app.session_state["advisor_plan"],plan)
            open_public(app,"Planejar","Visão geral")
            app.button(key="ux75_private_save_now").click().run()
            clean(app)
            self.assertEqual(store.save.call_count,1)
            raw,_=store.save.call_args.args
            self.assertEqual(import_archive(raw,load_attractions())["plan"],plan)
            store.load.return_value=(raw,10)
            restored=AppTest.from_file(str(root/"app.py"),default_timeout=120).run()
            clean(restored)
            self.assertEqual(restored.session_state["advisor_plan"],plan)
            self.assertEqual(store.save.call_count,1)
