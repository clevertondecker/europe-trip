"""BASE01: boundary experiments against actual catalogue; never enable a new base."""
import unittest
import re
from pathlib import Path
from unittest.mock import Mock, patch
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
        from base_research_expanded_model import load_research
        from base_scenario_model import base_options
        researched = {x['id'] for x in load_research(include_candidates=True)['cities']}
        catalogued = {x['id'] for x in base_options(include_candidates=True)}
        self.assertEqual(set(caps), catalogued)
        self.assertTrue(researched <= catalogued)
        print('BASE01_CATALOGUE_SIZE', len(caps))
        self.assertEqual({k for k, v in caps.items() if v["official_plan_supported"]}, BASES)
        # Basel is currently a destination, not a base; the test should not
        # freeze a historical catalogue size or forbid intentional expansion.
        self.assertTrue(BASES <= set(caps))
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


    def test_static_consumer_inventory(self):
        # Diagnostic inventory, not a second capability policy. Scan real source
        # on each run so reviewers can identify direct and likely indirect users.
        root = Path(__file__).resolve().parents[1]
        pattern = re.compile(r"\b(BASES|VALID_BASES|SUPPORTED_ROUTE_BASES|official_supported|official_plan_supported|detailed_budget_supported|route_for|places_for_base|scenario_impact|review_base_application|candidate_capabilities|capability_for)\b")
        files = sorted(root.glob("*.py"))
        matches = 0
        for path in files:
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if pattern.search(line):
                    print("BASE01_CONSUMER", f"{path.name}:{n}", line.strip())
                    matches += 1
        self.assertGreater(matches, 0)

    def test_pilot_after_only_plan_gate_is_relaxed(self):
        # Replace only the schema's set, never mutate the shared production set.
        # Other modules importing the original set remain intentionally unchanged.
        import trip_plan_model
        import attractions_model
        from private_continuity_store import PrivateArchiveStore
        from advisor_finance import advisor_projection
        from attractions_model import package_cost
        catalog, routes = load_attractions(), load_base_routes()
        original = set(trip_plan_model.BASES)
        city = "colmar"
        self.assertNotIn(city, original)
        with patch.object(trip_plan_model, "BASES", original | {city}):
            plan = new_plan(base=city)
            attraction = next(a for a in catalog["attractions"] if a["destination_id"] == "strasbourg")
            plan = set_package(plan, "strasbourg", [attraction["id"]])
            days = calendar_plan(date.fromisoformat(plan["departure_date"]), plan["total_days"],
                                 plan["italy_days"], plan["vacation_days"], plan["setup_days"])
            day = next(d["date"] for d in days if d["stage"] == "França"
                       and d["activity"] != "Instalação" and "Trabalho remoto" not in d["activity"])
            plan = add_assignment(plan, day, "strasbourg")
            self.assertEqual(plan["assignments"][day], "strasbourg")
            costs = package_cost(catalog, routes, city, [attraction["id"]])
            self.assertIn("Transporte entre colmar e strasbourg", costs["missing"])
            self.assertFalse(costs["complete"])
            budget = official_budget_for_plan(load_data(), False, plan, catalog, routes)
            self.assertTrue(budget["outings_available"])
            self.assertTrue(budget["has_unknown_costs"])
            self.assertTrue(known_route(city, "strasbourg")["minutes"] is not None)
            simulation = advisor_projection(load_data(), False, plan, costs, 6.3, 7.1)
            self.assertTrue(simulation["has_unknown_costs"])
            self.assertEqual(simulation["city_rent_mode"], "budget_baseline")
            # Legacy facade still blocks a detailed projection.
            self.assertIsNone(scenario_impact(plan, load_data(), False, city)["total_brl"])
            with self.assertRaisesRegex(ValueError, "Cidade-base inválida"):
                places_for_base(catalog, routes, city)
            with patch.object(attractions_model, "VALID_BASES", original | {city}):
                with self.assertRaisesRegex(ValueError, "Rota ausente"):
                    places_for_base(catalog, routes, city)
                with self.assertRaisesRegex(ValueError, "Matriz base"):
                    attractions_model.validate_routes(routes)
            raw = export_archive(make_archive(plan, catalog), catalog)
            self.assertEqual(import_archive(raw, catalog)["plan"], plan)
            with patch("private_continuity_store.Credentials.from_service_account_info"), patch("private_continuity_store.AuthorizedSession") as session:
                http = session.return_value
                http.post.return_value = Mock(status_code=200, json=lambda: {"generation": "7"})
                http.get.side_effect = [Mock(status_code=200, json=lambda: {"generation": "7"}),
                                        Mock(status_code=200, content=raw)]
                store = PrivateArchiveStore("base01-test-bucket", {"client_email": "test@example.org", "private_key": "fixture"}, "owner@example.org")
                self.assertEqual(store.save(raw, None), 7)
                self.assertEqual(http.post.call_args.kwargs["params"]["ifGenerationMatch"], "0")
                loaded, generation = store.load()
                self.assertEqual(generation, 7)
                self.assertEqual(import_archive(loaded, catalog)["plan"], plan)
            print("BASE01_PILOT", city, "plan/calendar/partial_budget/archive/mock_gcs ok; legacy matrix blocked")
        self.assertEqual(trip_plan_model.BASES, original)
        with self.assertRaises(ValueError):
            new_plan(base=city)
