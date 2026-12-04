"""BASE01: boundary experiments against actual catalogue; never enable a new base."""
import unittest
from copy import deepcopy
from attractions_model import load_attractions, load_base_routes, places_for_base
from base_scenario_impact import scenario_impact
from base_change_model import known_route
from calendar_model import calendar_plan
from continuity_archive_model import make_archive, export_archive, import_archive
from data_model import load_data
from planning_store import change_plan, set_package, add_assignment
from planning_workflow_model import compare_alternative
from rec04_candidate_capabilities import candidate_capabilities
from official_budget_model import official_budget_for_plan
from trip_plan_model import BASES, new_plan
from datetime import date


class BaseEligibilityAuditTests(unittest.TestCase):
    def test_catalogue_capabilities(self):
        caps = candidate_capabilities()
        self.assertEqual(len(caps), 34)
        self.assertEqual({k for k, v in caps.items() if v["official_plan_supported"]}, BASES)
        self.assertNotIn("basel", caps)
        for city, row in sorted(caps.items()):
            print("BASE01_CAPABILITY", city, row["country"],
                  row["researchable"], row["comparable"], row["scenario_selectable"],
                  row["detailed_budget_supported"], row["official_plan_supported"])
            self.assertTrue(row["researchable"])
            self.assertTrue(row["comparable"])
            self.assertTrue(row["scenario_selectable"])

    def test_representative_candidate_boundaries(self):
        catalog, routes = load_attractions(), load_base_routes()
        plan = new_plan()
        before = deepcopy(plan)
        for city in ("colmar", "freiburg", "basel"):
            with self.subTest(city=city):
                ref = known_route(city, "strasbourg")
                self.assertIn("minutes", ref)
                hypothetical = compare_alternative(plan, {"base_city": city})
                self.assertFalse(hypothetical["can_apply_official"])
                self.assertEqual(hypothetical["alternative"]["base_city"], city)
                with self.assertRaises(ValueError):
                    new_plan(base=city)
                with self.assertRaises(ValueError):
                    change_plan(plan, {"base_city": city})
                with self.assertRaises(ValueError):
                    places_for_base(catalog, routes, city)
                invalid = {**plan, "base_city": city}
                with self.assertRaises(ValueError):
                    make_archive(invalid, catalog)
                if city == "basel":
                    with self.assertRaises(ValueError):
                        scenario_impact(plan, load_data(), False, city)
                else:
                    result = scenario_impact(plan, load_data(), False, city)
                    self.assertIsNone(result["total_brl"])
                    self.assertFalse(result["ready"])
                print("BASE01_EXPERIMENT", city, ref["minutes"], "official_blocked")
        self.assertEqual(plan, before)

    def test_supported_base_control_full_local_roundtrip(self):
        catalog, routes = load_attractions(), load_base_routes()
        for base in sorted(BASES):
            with self.subTest(base=base):
                plan = new_plan(base=base)
                attraction = next(a for a in catalog["attractions"] if a["destination_id"] == "colmar")
                plan = set_package(plan, "colmar", [attraction["id"]])
                days = calendar_plan(date.fromisoformat(plan["departure_date"]), plan["total_days"],
                                     plan["italy_days"], plan["vacation_days"], plan["setup_days"])
                day = next(d["date"] for d in days if d["stage"] == "França"
                           and d["activity"] != "Instalação" and "Trabalho remoto" not in d["activity"])
                plan = add_assignment(plan, day, "colmar")
                result = official_budget_for_plan(load_data(), False, plan, catalog, routes)
                self.assertTrue(result["outings_available"])
                self.assertEqual(import_archive(export_archive(make_archive(plan, catalog), catalog), catalog)["plan"], plan)
