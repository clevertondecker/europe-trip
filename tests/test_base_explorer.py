"""Exploratory French bases never silently change the approved travel plan."""
import unittest
from copy import deepcopy
from pathlib import Path

from streamlit.testing.v1 import AppTest

from base_explorer_model import (
    load_exploration,route_detail,compare_bases,
    base_opportunities,stay_projection)
from trip_plan_model import new_plan,BASES
from data_model import load_data


ROOT=Path(__file__).resolve().parents[1]


class BaseExplorerModelTests(unittest.TestCase):
    def setUp(self):
        self.catalog=load_exploration()
        self.plan=new_plan()
        self.trip_data=load_data()

    def test_eight_historical_bases_and_current_official_scope(self):
        bases={x["id"] for x in self.catalog["bases"]}
        self.assertEqual(len(bases),8)
        self.assertTrue({"lille","arras","dijon","reims"}<=bases)
        self.assertTrue(bases <= BASES)
        from base_scenario_model import base_options
        current = base_options(include_candidates=True)
        self.assertEqual(BASES, {x["id"] for x in current if x["official_supported"]})
        self.assertTrue({x["id"] for x in base_options()} <= {x["id"] for x in current})
        self.assertIn("lille",BASES)
        self.assertTrue(all(not x["return_verified_2027"] for x in
                            self.catalog["routes"]))

    def test_lille_amsterdam_is_only_a_conditional_reference(self):
        route=route_detail(self.catalog,"lille","amsterdam")
        self.assertEqual(route["minutes"],169)
        self.assertEqual(route["roundtrip_train_minimum_minutes"],338)
        self.assertEqual(route["fare_from"],69)
        self.assertEqual(route["all_legs_at_from_fare_eur"],276)
        self.assertFalse(route["return_verified_2027"])
        self.assertIn("sncf-connect.com",route["source_url"])
        self.assertIn("fim de semana",route["classification"])
        unknown=route_detail(self.catalog,"arras","amsterdam")
        self.assertIsNone(unknown["minutes"])
        self.assertIsNone(unknown["all_legs_at_from_fare_eur"])
        self.assertEqual(unknown["classification"],"Sem dados suficientes")

    def test_base_comparisons_disclose_missing_time_and_fares(self):
        catalog_before=deepcopy(self.catalog)
        compared=compare_bases(self.catalog,
            ["lille","strasbourg","metz"],
            ["amsterdam","brussels","colmar","basel"])
        self.assertEqual(len(compared),3)
        by={x["base_id"]:x for x in compared}
        self.assertEqual(by["lille"]["time_coverage"],2)
        self.assertEqual(by["lille"]["fare_coverage"],2)
        self.assertFalse(by["lille"]["fully_priced"])
        self.assertEqual(by["metz"]["fare_coverage"],0)
        self.assertIsNone(by["metz"]["illustrative_fare_if_all_min_eur"])
        self.assertFalse(by["metz"]["verified_2027"])
        self.assertEqual(catalog_before,self.catalog)
        with self.assertRaises(ValueError):
            compare_bases(self.catalog,["lille"],[])
        with self.assertRaises(ValueError):
            compare_bases(self.catalog,["lille","lille"],["amsterdam"])

    def test_split_stay_replaces_rent_and_ignores_deposit_as_expense(self):
        initial=deepcopy(self.plan)
        result=stay_projection(self.plan,self.trip_data,False,6.3,
            "lille","strasbourg",20,1600,1400,220,900,800)
        self.assertEqual(result["days_france"],60)
        self.assertEqual(result["days_first"],20)
        self.assertEqual(result["days_second"],40)
        self.assertAlmostEqual(result["housing_single_a_eur"],3200)
        self.assertAlmostEqual(result["housing_single_b_eur"],2800)
        self.assertAlmostEqual(result["housing_split_eur"],2933.33,places=2)
        self.assertEqual(result["cash_deposit_split_eur"],1700)
        self.assertFalse(result["deposits_are_expense"])
        self.assertEqual(result["split_delta_vs_a_brl"],
                         round(result["split_total_brl"]-
                               result["single_a_total_brl"],2))
        self.assertEqual(self.plan,initial)
        self.assertFalse(result["intercity_trains_included"])
        self.assertFalse(result["quoted_for_2027"])
        with self.assertRaises(ValueError):
            stay_projection(self.plan,self.trip_data,False,6.3,
                            "lille","lille",20,1600,1600,200)
        with self.assertRaises(ValueError):
            stay_projection(self.plan,self.trip_data,False,6.3,
                            "lille","strasbourg",20,1600,1400,-20)
        with self.assertRaises(ValueError):
            stay_projection(self.plan,self.trip_data,False,0,
                            "lille","strasbourg",20,1600,1400,200)

    def test_local_destinations_remain_unpriced_unless_documented(self):
        seen=base_opportunities(self.catalog,"dijon")
        ids={r["destination_id"] for r in seen}
        self.assertTrue({"beaune","lausanne","lyon"}<=ids)
        self.assertEqual(route_detail(self.catalog,"dijon","lausanne")["fare_from"],29)
        self.assertIsNone(route_detail(self.catalog,"dijon","beaune")["fare_from"])
        with self.assertRaises(ValueError):
            route_detail(self.catalog,"not_a_base","amsterdam")


class BaseExplorerUITests(unittest.TestCase):
    def open_explorer(self):
        app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=100).run()
        app.button(key="ux_sidebar_nav_"+str(("Minha viagem", "Explorar", "Meu roteiro", "Orçamento").index("Explorar"))).click().run()
        app.segmented_control(key="ux_section").set_value("Cidades-base").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        return app

    def test_exploring_new_city_does_not_modify_official_plan(self):
        app=self.open_explorer()
        original=deepcopy(app.session_state["advisor_plan"])
        self.assertNotIn("scenario_sidebar",{x.key for x in app.selectbox})
        app.segmented_control(key="ux42_city_activity").set_value("Passeios e conexões").run()
        app.selectbox(key="base_explorer_city").set_value("lille").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"],original)
        app.checkbox(key="ux42_show_advanced").check().run()
        self.assertTrue(app.button(key="base_explore_apply").disabled)
        app.button(key="base_explore_favorite").click().run()
        self.assertEqual(app.session_state["advisor_plan"],original)
        self.assertEqual(app.session_state["base_explorer_favorite"]["base"],"lille")
        self.assertEqual(app.session_state["base_explorer_favorite"]["status"],"research_only")

    def test_existing_base_must_be_explicitly_approved(self):
        app=self.open_explorer()
        original=deepcopy(app.session_state["advisor_plan"])
        app.segmented_control(key="ux42_city_activity").set_value("Passeios e conexões").run()
        app.selectbox(key="base_explorer_city").set_value("strasbourg").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.checkbox(key="ux42_show_advanced").check().run()
        self.assertTrue(app.button(key="base_explore_apply").disabled)
        self.assertEqual(app.session_state["advisor_plan"],original)
        app.checkbox(key="base_explore_apply_confirmation_strasbourg").check().run()
        self.assertFalse(app.button(key="base_explore_apply").disabled)
        before_review=deepcopy(app.session_state["advisor_plan"])
        app.button(key="base_explore_apply").click().run()
        self.assertEqual(app.session_state["advisor_plan"],before_review)
        app.button(key="fin12b_confirm_"+("base_explore_apply")).click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"]["base_city"],"strasbourg")
        self.assertEqual(app.session_state["advisor_plan"]["revision"],
                         original["revision"]+1)

    def test_comparison_remains_but_split_stay_is_not_available(self):
        app=self.open_explorer()
        old=deepcopy(app.session_state["advisor_plan"])
        from ux502_destination_interests_model import empty_interests,set_interest
        wishes=set_interest(empty_interests(),"colmar","must_visit")
        wishes=set_interest(wishes,"basel","interested")
        app.session_state["ux502_interests"]=wishes
        app.segmented_control(key="ux_section").set_value("Comparar").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.multiselect(key="rec03a_scope_widget").set_value(["colmar","basel"]).run()
        app.button(key="rec03a_confirm_subset").click().run()
        app.segmented_control(key="ux112_active_view").set_value("Explorar alternativas").run()
        app.segmented_control(key="rec03a_catalog_mode").set_value("Todas as cidades").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        for base in ("lille","metz"):
            app.selectbox(key="rec03a_city").select(base).run()
            app.checkbox(key="rec03a_pick_"+base).check().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
        app.button(key="ux112_open_comparison").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        if app.segmented_control(key="ux135_area").value!="Logística":
            app.segmented_control(key="ux135_area").set_value("Logística").run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
        matrix=next(m.value for m in app.markdown if 'class="ux97-table"' in m.value)
        self.assertEqual(matrix.count('<tr><th scope="row"'),2)
        self.assertIn(">Lille</th>",matrix)
        self.assertIn(">Metz</th>",matrix)
        self.assertIn("Colmar",matrix)
        self.assertIn("Basel",matrix)
        self.assertEqual(app.session_state["rec03a_handoff_base_selection"],["lille","metz"])
        self.assertNotIn("ux125_open_manual_comparison",{b.key for b in app.button})
        self.assertEqual(app.session_state["ux502_interests"],wishes)
        self.assertEqual(app.session_state["advisor_plan"],old)
        self.assertNotIn("base_compare_destinations",{x.key for x in app.multiselect})
        self.assertNotIn("ux_compare_mode",{w.key for w in app.segmented_control})
        app.button(key="ux125b_open_base_studies").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        modes=app.segmented_control(key="ux_compare_mode").options
        self.assertNotIn("Uma ou duas bases",modes)
        self.assertNotIn("Comparar mesmas viagens",modes)
        app.button(key="ux125b_return_comparison").click().run()
        app.segmented_control(key="ux_section").set_value("Cidades-base").run()
        app.segmented_control(key="ux42_city_activity").set_value("Passeios e conexões").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(any(x.key=="ux42_show_split" for x in app.checkbox))
        self.assertFalse(any(x.key and x.key.startswith("base_stay_")
                             for x in app.number_input))
        self.assertEqual(app.session_state["advisor_plan"],old)


if __name__=="__main__":
    unittest.main()
