"""BASE03A: official French origins are independent of destination inventory."""
import unittest
from copy import deepcopy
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
        self.assertEqual(BASES,french)
        self.assertEqual(len(french),20)
        self.assertEqual({x["id"] for x in base_options() if x["official_supported"]},french)
        self.assertEqual({k for k,v in candidate_capabilities().items() if v["official_plan_supported"]},french)
        for city in cities:
            if city["country"]!="França":
                with self.assertRaises(ValueError):
                    new_plan(base=city["id"])
        catalog=load_attractions()
        before=deepcopy(catalog)
        for base in sorted(french):
            identity=base_place(base,catalog=catalog)
            self.assertEqual(identity["country"],"França")
            self.assertEqual(identity["lat"] is None,identity["lon"] is None)
            self.assertTrue(identity["name"])
        self.assertEqual(catalog,before)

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
        origin=base_place("belfort",catalog=catalog)
        self.assertIsNone(origin["lat"])
        self.assertIsNone(origin["lon"])
        self.assertTrue(all(row["distance_straight_km"] is None for row in places_for_base(catalog,routes,"belfort")))
        self.assertIsNotNone(base_place("angers",catalog=catalog)["lat"])
        self.assertEqual(len(routes["routes"]),72)
        with self.assertRaises(ValueError):
            route_for(routes,"freiburg","strasbourg")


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
        app=AppTest.from_string(script,default_timeout=90).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Coordenadas da cidade-base não catalogadas" in x.value for x in app.caption))

    def test_data23_base_is_selectable_in_public_settings(self):
        from streamlit.testing.v1 import AppTest
        from pathlib import Path
        from tests.nav_helpers import open_public
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120).run()
        open_public(app,"Planejar","Visão geral")
        app.button(key="workflow_open_settings").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any(any("Angers" in str(option) for option in widget.options)
                            for widget in app.selectbox))
