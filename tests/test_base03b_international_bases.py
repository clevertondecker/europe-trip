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
        self.assertEqual(BASES,{x["id"] for x in base_options() if x["official_supported"]})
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
                self.assertEqual(base_place(base,catalog=catalog)["country"],city["country"])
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
