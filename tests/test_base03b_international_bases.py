"""BASE03B: country-aware planning, unchanged v1 archives and explicit local alias."""
import unittest
from copy import deepcopy
from datetime import date
from attractions_model import load_attractions, load_base_routes, route_for, places_for_base
from base_research_expanded_model import load_research
from base_scenario_model import base_place, base_country, base_options
from base_scenario_impact import scenario_impact
from calendar_model import calendar_plan
from continuity_archive_model import make_archive, export_archive, import_archive
from data_model import load_data
from official_budget_model import official_budget_for_plan, official_simulation_result
from outing_guide_model import build_outing_guide
from planning_store import set_package, add_assignment
from planning_workflow_model import preview_settings, approve_settings
from trip_plan_model import BASES, new_plan
from rec04_candidate_capabilities import candidate_capabilities

class InternationalBasesTests(unittest.TestCase):
    def test_catalog_and_foreign_plan_roundtrips(self):
        cities=load_research(include_candidates=True)["cities"]
        self.assertEqual(BASES,{x["id"] for x in cities})
        self.assertEqual(len(BASES),34)
        self.assertEqual(BASES,{x["id"] for x in base_options(include_candidates=True) if x["official_supported"]})
        self.assertEqual(BASES,{k for k,v in candidate_capabilities().items() if v["official_plan_supported"]})
        catalog,routes=load_attractions(),load_base_routes()
        original=deepcopy((catalog,routes))
        aid=next(a["id"] for a in catalog["attractions"] if a["destination_id"]=="strasbourg")
        for city in (x for x in cities if x["country"]!="França"):
            base=city["id"]
            with self.subTest(base=base):
                start=new_plan()
                review=preview_settings(start,{"base_city":base})
                self.assertEqual(approve_settings(start,review),start)
                plan=approve_settings(start,review,confirmed=True)
                self.assertEqual(base_country(base),city["country"])
                origin=base_place(base,catalog=catalog)
                self.assertEqual(origin["country"],city["country"])
                self.assertIsNotNone(origin["lat"])
                self.assertIsNotNone(origin["lon"])
                self.assertEqual(len(places_for_base(catalog,routes,base)),len(catalog["destinations"]))
                plan=set_package(plan,"strasbourg",[aid])
                days=calendar_plan(date.fromisoformat(plan["departure_date"]),plan["total_days"],plan["italy_days"],plan["vacation_days"],plan["setup_days"])
                day=next(d["date"] for d in days if d["stage"]=="França" and d["activity"]!="Instalação" and "Trabalho remoto" not in d["activity"])
                plan=add_assignment(plan,day,"strasbourg")
                official=official_budget_for_plan(load_data(),False,plan,catalog,routes)
                self.assertEqual(official["base_country"],city["country"])
                self.assertEqual(official["budget_reference_country"],"França")
                self.assertTrue(official["country_budget_gap"])
                self.assertFalse(official["local_budget_confirmed"])
                self.assertTrue(official["has_unknown_costs"])
                self.assertEqual(official_simulation_result(official)["total"],official["total"])
                impact=scenario_impact(plan,load_data(),False,base)
                self.assertTrue(impact["country_budget_gap"])
                self.assertFalse(impact["ready"])
                self.assertEqual(impact["city_rent_mode"],"budget_baseline")
                self.assertEqual(import_archive(export_archive(make_archive(plan,catalog),catalog),catalog)["plan"],plan)
        self.assertEqual((catalog,routes),original)
        self.assertEqual(len(routes["routes"]),72)
        with self.assertRaises(ValueError):
            new_plan(base="basel")

    def test_luxembourg_alias_is_local_without_free_transport(self):
        catalog,routes=load_attractions(),load_base_routes()
        plan=new_plan(base="luxembourg_city")
        origin=base_place(plan["base_city"],catalog=catalog)
        destination=next(d for d in catalog["destinations"] if d["id"]=="luxembourg")
        self.assertEqual((origin["lat"],origin["lon"]),(destination["lat"],destination["lon"]))
        route=route_for(routes,plan["base_city"],"luxembourg")
        self.assertEqual(route["mode"],"local")
        self.assertIsNone(route["fare_eur_person_oneway"])
        self.assertIsNone(route["train_minutes_one_way"])
        aid=next(a["id"] for a in catalog["attractions"] if a["destination_id"]=="luxembourg")
        guide=build_outing_guide(plan,catalog,routes,"luxembourg",[aid])
        self.assertTrue(guide["local"])
        self.assertIn("Transporte urbano em luxembourg",guide["cost_missing"])
        self.assertNotIn("Transporte entre luxembourg_city e luxembourg",guide["cost_missing"])
        self.assertEqual(guide["distance_straight_km"],0)
        self.assertFalse(route["weekend_return_verified"])

    def test_french_budget_reference_preserved(self):
        snapshot=official_budget_for_plan(load_data(),False,new_plan())
        self.assertEqual(snapshot["base_country"],"França")
        self.assertFalse(snapshot["country_budget_gap"])
        self.assertEqual(snapshot["budget_reference_country"],"França")


    def test_empty_foreign_budget_still_has_local_gaps(self):
        from official_budget_model import country_budget_notice
        data=load_data()
        french=official_budget_for_plan(data,False,new_plan())
        for base in ("freiburg","liege","luxembourg_city"):
            plan=new_plan(base=base)
            snapshot=official_budget_for_plan(data,False,plan)
            self.assertEqual(snapshot["total"],french["total"])
            self.assertEqual(snapshot["margin"],french["margin"])
            self.assertFalse(snapshot["has_unknown_outing_costs"])
            self.assertEqual(snapshot["missing"],())
            self.assertTrue(snapshot["has_unknown_costs"])
            self.assertIn("Moradia local",snapshot["local_budget_pending"])
            self.assertIn("Transporte entre etapas",snapshot["local_budget_pending"])
            self.assertEqual(snapshot["country_budget_notice"],country_budget_notice(base_country(base)))
            simulation=official_simulation_result(snapshot)
            self.assertTrue(simulation["has_unknown_costs"])
            self.assertEqual(simulation["local_budget_pending"],snapshot["local_budget_pending"])
            self.assertEqual(simulation["country_budget_notice"],snapshot["country_budget_notice"])
        self.assertFalse(french["local_budget_pending"])
        self.assertIsNone(french["country_budget_notice"])

    def test_international_coordinate_provenance(self):
        from base_scenario_model import _base_coordinate_rows
        rows=[r for r in _base_coordinate_rows() if r["country"]!="França"]
        self.assertEqual({r["id"] for r in rows},{"offenburg","kehl","karlsruhe",
            "saarbrucken","trier","lorrach","aachen","arlon","liege","namur","esch"})
        self.assertEqual(len(rows),11)
        for row in rows:
            self.assertEqual(row["country"],base_country(row["id"]))
            self.assertTrue(row["source_url"].startswith("https://www.geonames.org/"))
            self.assertEqual(row["scope"],"approximate_city_center")
            self.assertEqual(row["checked_at"],"2026-12-04")

    def test_luxembourg_local_identity_in_recommendations_and_calendar(self):
        from destination_recommender import recommend_destinations
        from travel_optimizer import propose_schedule
        from smart_calendar_model import suggest_calendar
        from travel_advisor import assess_plan
        catalog,routes=load_attractions(),load_base_routes()
        plan=new_plan(base="luxembourg_city")
        suggestions=recommend_destinations(plan,catalog,routes,limit=100,
                                          include_unverified_routes=False)
        local=next(row for row in suggestions if row["destination_id"]=="luxembourg")
        self.assertEqual(local["trip_type"],"Passeio local")
        self.assertIsNone(local["train_minutes_one_way"])
        self.assertIsNone(local["fare_eur_person_oneway"])
        self.assertIn("Transporte urbano em luxembourg",local["missing"])
        self.assertFalse(local["complete"])
        aid=next(a["id"] for a in catalog["attractions"] if a["destination_id"]=="luxembourg")
        plan=set_package(plan,"luxembourg",[aid])
        before=deepcopy(plan)
        proposals=propose_schedule(plan,catalog,routes)
        self.assertTrue(proposals)
        self.assertIn("luxembourg",proposals[0]["placed"])
        smart=suggest_calendar(plan,catalog,routes,stage="França")
        self.assertTrue(smart)
        change=next(c for c in smart[0]["changes"] if c["destination_id"]=="luxembourg")
        self.assertTrue(change["conditional"])
        self.assertFalse(change["reservation"])
        self.assertIn("local",change["reason"])
        risks=assess_plan(plan,catalog,routes)
        self.assertFalse(any(r["affected"]=="luxembourg" and r["code"] in
                             ("ROUTE_UNKNOWN","RETURN_UNVERIFIED") for r in risks))
        self.assertTrue(any(r["code"]=="MISSING_PRICES" for r in risks))
        self.assertEqual(plan,before)

    def test_period_display_preserves_legacy_values(self):
        from itinerary_flow_ui import _period_label
        from ux48_weekend_groups_model import PERIODS
        self.assertIn("Instalação na França",PERIODS)
        self.assertEqual(_period_label("Instalação na França"),"Instalação na cidade-base")
        self.assertEqual(_period_label("Primeiro fim de semana na França"),
                         "Primeiro fim de semana da temporada europeia")
        self.assertEqual(_period_label("Durante a estadia na França"),"Durante a temporada europeia")

    def test_foreign_base_full_app_journey(self):
        from pathlib import Path
        from unittest.mock import Mock, patch
        from streamlit.testing.v1 import AppTest
        from tests.nav_helpers import open_public
        from data_model import money_brl
        root=Path(__file__).resolve().parents[1]
        def clean(app):
            self.assertFalse(app.exception,[e.message for e in app.exception])
        for city,destination in (("freiburg","freiburg"),("liege","strasbourg"),
                                 ("luxembourg_city","luxembourg")):
            with self.subTest(city=city):
                store=Mock()
                store.load.return_value=None
                store.save.return_value=10
                with patch("continuity_ui._private_store",return_value=store), patch("private_city_studies_ui._study_store",return_value=None), patch("quote_research_ui._store",return_value=None), patch("housing_assisted_ui._store",return_value=None):
                    app=AppTest.from_file(str(root/"app.py"),default_timeout=120).run()
                    clean(app)
                    original=deepcopy(app.session_state["advisor_plan"])
                    open_public(app,"Explorar","Comparar bases")
                    app.button(key="ux125b_open_base_studies").click().run()
                    app.segmented_control(key="ux_compare_mode").set_value("Estudos de troca").run()
                    app.multiselect(key="ux34_candidates").set_value([city]).run()
                    clean(app)
                    app.button(key="ux34_open_review").click().run()
                    self.assertTrue(app.button(key="ux34_confirm_apply").disabled)
                    self.assertEqual(app.session_state["advisor_plan"],original)
                    app.checkbox(key="ux34_apply_ack").check().run()
                    app.button(key="ux34_confirm_apply").click().run()
                    clean(app)
                    self.assertEqual(app.session_state["advisor_plan"]["base_city"],city)
                    open_public(app,"Planejar","Visão geral")
                    app.button(key="ux125b_home_base_outings").click().run()
                    clean(app)
                    if app.selectbox(key="attractions_scenario_base").value!=city:
                        app.selectbox(key="attractions_scenario_base").set_value(city).run()
                        clean(app)
                    if app.session_state["ux_mode_value"]=="Simulação":
                        open_public(app,"Planejar","Visão geral")
                        app.button(key="ux_return_official").click().run()
                        app.button(key="ux125b_home_base_outings").click().run()
                        clean(app)
                    self.assertEqual(app.selectbox(key="attractions_scenario_base").value,city)
                    self.assertEqual(app.session_state["ux_mode_value"],"Oficial")
                    app.button(key="explore_open_"+destination).click().run()
                    clean(app)
                    before_review=deepcopy(app.session_state["advisor_plan"])
                    app.button(key="explore_save_"+destination).click().run()
                    self.assertEqual(app.session_state["advisor_plan"],before_review)
                    app.button(key="fin12b_confirm_"+("explore_save_"+destination)).click().run()
                    clean(app)
                    self.assertIn(destination,app.session_state["advisor_plan"]["packages"])
                    before_review=deepcopy(app.session_state["advisor_plan"])
                    app.button(key="explore_schedule_add").click().run()
                    self.assertEqual(app.session_state["advisor_plan"],before_review)
                    app.button(key="fin12b_confirm_"+("explore_schedule_add")).click().run()
                    clean(app)
                    self.assertIn(destination,app.session_state["advisor_plan"]["assignments"].values())
                    open_public(app,"Planejar","Meus destinos")
                    open_public(app,"Planejar","Organizar")
                    clean(app)
                    plan=deepcopy(app.session_state["advisor_plan"])
                    official=official_budget_for_plan(load_data(),False,plan)
                    self.assertTrue(official["has_unknown_costs"])
                    open_public(app,"Orçamento","Visão financeira")
                    clean(app)
                    self.assertTrue(any(official["country_budget_notice"] in w.value for w in app.warning))
                    self.assertTrue(any("Referência histórica de orçamento" in m.value and money_brl(official["total"]) in m.value for m in app.markdown))
                    open_public(app,"Orçamento","Simulações")
                    clean(app)
                    self.assertEqual(app.selectbox(key="ux94_simulation_city").value,city)
                    app.checkbox(key="ux127_custom_simulation").check().run()
                    clean(app)
                    next(x for x in app.checkbox if x.label=="Consultar evidências de moradia").check().run()
                    clean(app)
                    # Missing evidence is allowed, but must be explicit.
                    self.assertTrue(any(x.label=="Referência para a cidade simulada" for x in app.selectbox)
                        or any("Nenhuma referência documental" in x.value for x in app.info))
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
