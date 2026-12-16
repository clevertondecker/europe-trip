"""BASE03A: official French origins are independent of destination inventory."""
import unittest
from copy import deepcopy
from unittest.mock import patch, Mock
from base_scenario_model import base_place, base_options
from base_research_expanded_model import load_research
from trip_plan_model import BASES, new_plan
from attractions_model import load_attractions, load_base_routes, places_for_base, route_for, VALID_BASES
from outing_guide_model import build_outing_guide
from official_budget_model import official_budget_for_plan
from data_model import load_data
from planning_store import set_package
from rec04_candidate_capabilities import candidate_capabilities

class FrenchBaseExpansionTests(unittest.TestCase):
    def test_exact_french_scope_and_identity(self):
        cities=load_research(include_candidates=True)["cities"]
        french={x["id"] for x in cities if x["country"]=="França"}
        self.assertTrue(french<=BASES)
        self.assertEqual(len(french),20)
        self.assertTrue(french<={x["id"] for x in base_options(include_candidates=True) if x["official_supported"]})
        self.assertTrue(french<={k for k,v in candidate_capabilities().items() if v["official_plan_supported"]})
        catalog=load_attractions()
        before=deepcopy(catalog)
        for base in sorted(french):
            identity=base_place(base,catalog=catalog)
            self.assertEqual(identity["country"],"França")
            self.assertIsNotNone(identity["lat"])
            self.assertIsNotNone(identity["lon"])
            self.assertTrue(identity["name"])
        self.assertEqual(catalog,before)

    def test_data23_bases_can_be_compared_applied_and_restored_as_studies(self):
        from city_decision_model import compare_city_decisions, review_base_application
        from city_decision_store import make_city_draft, export_city_draft, import_city_draft
        from planning_workflow_model import approve_settings
        from data23_france_candidates_model import REQUIRED_IDS
        data = load_data()
        for candidate in sorted(REQUIRED_IDS):
            with self.subTest(candidate=candidate):
                plan = new_plan()
                before = deepcopy(plan)
                result = compare_city_decisions(plan, [candidate], ["strasbourg"],
                                                {}, data, False, 60, 6.3)
                self.assertTrue(result["candidates"][0]["official_supported"])
                draft = make_city_draft("Teste BASE03A", result, "")
                self.assertEqual(import_city_draft(export_city_draft(draft)), draft)
                review = review_base_application(plan, result, candidate)
                self.assertEqual(plan, before)
                applied = approve_settings(plan, review, confirmed=True)
                self.assertEqual(applied["base_city"], candidate)
                reverse = compare_city_decisions(applied, ["mulhouse"], ["strasbourg"],
                                                 {}, data, False, 60, 6.3)
                self.assertEqual(reverse["official_base"], candidate)
                self.assertEqual(plan, before)

    def test_all_new_origins_guide_and_budget_without_synthetic_routes(self):
        catalog,routes=load_attractions(),load_base_routes()
        before=deepcopy((catalog,routes))
        aid=next(a["id"] for a in catalog["attractions"] if a["destination_id"]=="strasbourg")
        for base in sorted(BASES-VALID_BASES):
            with self.subTest(base=base):
                plan=set_package(new_plan(base=base),"strasbourg",[aid])
                places=places_for_base(catalog,routes,base)
                self.assertEqual(len(places),len(catalog["destinations"]))
                guide=build_outing_guide(plan,catalog,routes,"strasbourg",[aid])
                self.assertEqual(guide["base_id"],base)
                self.assertIsNone(guide["train_minutes_one_way"])
                self.assertIsNone(guide["route"]["fare_eur_person_oneway"])
                self.assertFalse(guide["route"]["weekend_return_verified"])
                official=official_budget_for_plan(load_data(),False,plan,catalog,routes)
                self.assertTrue(official["outings_available"])
                self.assertTrue(official["has_unknown_costs"])
        self.assertEqual((catalog,routes),before)

    def test_missing_coordinates_never_become_zero_distance(self):
        catalog,routes=load_attractions(),load_base_routes()
        with patch("base_scenario_model._base_coordinate_rows",return_value=[]):
            origin=base_place("belfort",catalog=catalog)
            self.assertIsNone(origin["lat"])
            self.assertIsNone(origin["lon"])
            self.assertTrue(all(row["distance_straight_km"] is None for row in places_for_base(catalog,routes,"belfort")))
        self.assertIsNotNone(base_place("angers",catalog=catalog)["lat"])
        self.assertEqual(len(routes["routes"]),72)
        with self.assertRaises(ValueError):
            route_for(routes,"basel","strasbourg")


    def test_unknown_origin_map_and_guide_render(self):
        from streamlit.testing.v1 import AppTest
        script="""from trip_plan_model import new_plan
from attractions_model import load_attractions,load_base_routes
from outing_guide_model import build_outing_guide
from outing_guide_ui import render_outing_guide
catalog=load_attractions()
aid=next(a["id"] for a in catalog["attractions"] if a["destination_id"]=="strasbourg")
render_outing_guide(build_outing_guide(new_plan(base="belfort"),catalog,load_base_routes(),"strasbourg",[aid]),key_prefix="base03a")
"""
        with patch("base_scenario_model._base_coordinate_rows",return_value=[]):
            app=AppTest.from_string(script,default_timeout=90).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            app.checkbox(key="base03a_show_map").check().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Coordenadas da cidade-base não catalogadas" in x.value for x in app.caption))

    def test_foreign_hypothetical_origin_preserves_official_plan(self):
        from pathlib import Path
        from streamlit.testing.v1 import AppTest
        from tests.nav_helpers import open_public
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120).run()
        original=deepcopy(app.session_state["advisor_plan"])
        open_public(app,"Planejar","Visão geral")
        app.button(key="ux125b_home_base_outings").click().run()
        app.selectbox(key="attractions_scenario_base").set_value("freiburg").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.selectbox(key="attractions_scenario_base").value,"freiburg")
        self.assertTrue(any("Simulação independente" in x.value for x in app.info))
        self.assertFalse(any(x.key=="explore_readonly_rail_group" for x in app.selectbox))
        self.assertEqual(app.session_state["advisor_plan"],original)

    def test_source_backed_city_centers_and_finance_scope(self):
        from base_scenario_model import _base_coordinate_rows
        from base_scenario_impact import scenario_impact
        rows=[row for row in _base_coordinate_rows() if row["country"]=="França"]
        self.assertEqual(len({x["id"] for x in rows}),len(rows))
        for row in rows:
            self.assertIn(row["id"],BASES)
            self.assertEqual(row["country"],"França")
            self.assertTrue(row["source_url"].startswith("https://www.geonames.org/"))
            self.assertTrue(row["checked_at"])
            self.assertEqual(row["scope"],"approximate_city_center")
        for city in ("lille","belfort","angers"):
            result=scenario_impact(new_plan(),load_data(),False,city)
            self.assertEqual(result["city_rent_mode"],"budget_baseline")
            self.assertIsNone(result["rent_eur_month_reference_2026"])
            self.assertFalse(result["ready"])

    def test_representative_new_bases_full_planning(self):
        from pathlib import Path
        from streamlit.testing.v1 import AppTest
        from tests.nav_helpers import open_public
        from continuity_archive_model import import_archive
        from data_model import money_brl
        root=Path(__file__).resolve().parents[1]
        for city in ("lille","belfort","angers"):
            with self.subTest(city=city):
                store=Mock()
                store.load.return_value=None
                store.save.return_value=10
                with patch("continuity_ui._private_store",return_value=store), patch("private_city_studies_ui._study_store",return_value=None), patch("quote_research_ui._store",return_value=None), patch("housing_assisted_ui._store",return_value=None):
                    app=AppTest.from_file(str(root/"app.py"),default_timeout=120).run()
                    original=deepcopy(app.session_state["advisor_plan"])
                    open_public(app,"Explorar","Comparar bases")
                    app.button(key="ux125b_open_base_studies").click().run()
                    app.segmented_control(key="ux_compare_mode").set_value("Estudos de troca").run()
                    app.multiselect(key="ux34_candidates").set_value([city]).run()
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    app.button(key="ux34_open_review").click().run()
                    self.assertTrue(app.button(key="ux34_confirm_apply").disabled)
                    self.assertEqual(app.session_state["advisor_plan"],original)
                    app.checkbox(key="ux34_apply_ack").check().run()
                    app.button(key="ux34_confirm_apply").click().run()
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    self.assertEqual(app.session_state["advisor_plan"]["base_city"],city)
                    open_public(app,"Planejar","Visão geral")
                    app.button(key="ux125b_home_base_outings").click().run()
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    if app.selectbox(key="attractions_scenario_base").value!=city:
                        app.selectbox(key="attractions_scenario_base").set_value(city).run()
                        self.assertFalse(app.exception,[e.message for e in app.exception])
                    if app.session_state["ux_mode_value"]=="Simulação":
                        open_public(app,"Planejar","Visão geral")
                        app.button(key="ux_return_official").click().run()
                        app.button(key="ux125b_home_base_outings").click().run()
                        self.assertFalse(app.exception,[e.message for e in app.exception])
                    self.assertEqual(app.selectbox(key="attractions_scenario_base").value,city)
                    self.assertEqual(app.session_state["ux_mode_value"],"Oficial")
                    app.button(key="explore_open_strasbourg").click().run()
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    before_review=deepcopy(app.session_state["advisor_plan"])
                    app.button(key="explore_save_strasbourg").click().run()
                    self.assertEqual(app.session_state["advisor_plan"],before_review)
                    app.button(key="fin12b_confirm_"+("explore_save_strasbourg")).click().run()
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    self.assertIn("strasbourg",app.session_state["advisor_plan"]["packages"])
                    before_review=deepcopy(app.session_state["advisor_plan"])
                    app.button(key="explore_schedule_add").click().run()
                    self.assertEqual(app.session_state["advisor_plan"],before_review)
                    app.button(key="fin12b_confirm_"+("explore_schedule_add")).click().run()
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    self.assertIn("strasbourg",app.session_state["advisor_plan"]["assignments"].values())
                    open_public(app,"Planejar","Meus destinos")
                    open_public(app,"Planejar","Organizar")
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    plan=deepcopy(app.session_state["advisor_plan"])
                    official=official_budget_for_plan(load_data(),False,plan)
                    self.assertTrue(official["has_unknown_costs"])
                    open_public(app,"Orçamento","Visão financeira")
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    self.assertTrue(any("Referência histórica de orçamento" in x.value and money_brl(official["total"]) in x.value for x in app.markdown))
                    open_public(app,"Orçamento","Simulações")
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    self.assertEqual(app.selectbox(key="ux94_simulation_city").value,city)
                    self.assertEqual(app.session_state["advisor_plan"],plan)
                    open_public(app,"Planejar","Visão geral")
                    app.button(key="ux75_private_save_now").click().run()
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    self.assertEqual(store.save.call_count,1)
                    raw,_=store.save.call_args.args
                    self.assertEqual(import_archive(raw,load_attractions())["plan"],plan)
                    store.load.return_value=(raw,10)
                    restored=AppTest.from_file(str(root/"app.py"),default_timeout=120).run()
                    self.assertFalse(restored.exception,[e.message for e in restored.exception])
                    self.assertEqual(restored.session_state["advisor_plan"],plan)
                    self.assertEqual(store.save.call_count,1)
