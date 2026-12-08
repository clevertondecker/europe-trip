"""FIN06C1 round 1: re-use published inputs, not a new cost engine."""
import unittest
from city_market import grocery_price_examples, urban_pass_references, routine_cost_examples
from base_research_expanded_model import load_research
from rec08_economic_comparison_model import project_economics, scenario_urban_reference


class CostOfLivingEvidenceTests(unittest.TestCase):
    def test_partial_retail_examples_preserve_dates_and_scope(self):
        rows = {row["item"]: row for row in grocery_price_examples()}
        for name, price in (("Filets de poulet, barquette", 8.29),
                            ("Bananes Cavendish vrac", 1.99), ("Carottes, sachet", 1.19)):
            row = rows[name]
            self.assertEqual((row["quantity"],row["amount_eur"],row["checked_at"]),("1 kg",price,"2026-12-08"))
            self.assertFalse(row["city_specific"])
        self.assertEqual(rows["Leite semidesnatado Carrefour Classic"]["checked_at"],"2026-11-15")

    def test_examples_are_read_only_and_show_original_dates(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from rec08_economic_comparison_ui import render_grocery_price_examples
render_grocery_price_examples()
""").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(len(app.dataframe),4)
        table=next(t.value for t in app.dataframe if "Consulta" in t.value.columns and "Evidência" in t.value.columns)
        self.assertIn("2026-12-08",list(table["Consulta"]))
        self.assertIn("2026-11-15",list(table["Consulta"]))
        self.assertTrue(any("não formam uma cesta semanal" in c.value for c in app.caption))
        self.assertEqual(len(app.button),0)

    def test_metz_civil_month_reference_is_not_a_quote(self):
        ref = urban_pass_references()["metz"]
        self.assertEqual(ref["fare_eur_month_person"],45.9)
        self.assertFalse(ref["validity_2027_confirmed"])
        self.assertFalse(ref["traveler_eligibility_confirmed"])
        projection=project_economics(["metz","colmar"],["paris"],research=load_research(include_candidates=True))
        urban=scenario_urban_reference(projection["cities"]["metz"],projection["basket"])
        self.assertEqual(urban["hypothetical_couple_eur"],round(2*45.9*projection["basket"]["calendar_months"],2))
        self.assertIsNone(projection["cities"]["metz"]["documented_ranges_brl"]["urban_transport"])


    def test_round_two_observations_preserve_package_and_source(self):
        rows = {row["item"]: row for row in grocery_price_examples()}
        expected = {
            "Pain de mie Extra Moelleux nature Carrefour Classic": ("500 g", 0.89),
            "Café Moulu Classique Carrefour Classic": ("250 g", 2.55),
            "Yaourts Nature Carrefour Classic": ("4 x 125 g", 0.65),
            "Lentilles Vertes Carrefour Classic": ("500 g", 1.55),
            "Huile d'olive SIMPL": ("1 L", 6.69),
            "Pommes Golden Delicious vrac": ("1 kg", 2.69),
            "Thon Entier au Naturel Carrefour Classic": ("140 g drenados", 1.75),
            "Pommes de terre spécial frites FILIERE QUALITE CARREFOUR": ("2,5 kg", 3.69),
            "Beurre extra fin doux Carrefour Classic": ("250 g", 2.99),
        }
        for name, (quantity, price) in expected.items():
            with self.subTest(item=name):
                row = rows[name]
                self.assertEqual((row["quantity"], row["amount_eur"]), (quantity, price))
                self.assertEqual(row["checked_at"], "2026-12-08")
                self.assertFalse(row["city_specific"])
                self.assertTrue(row["source_url"].startswith("https://www.carrefour.fr/"))

    def test_round_two_restaurant_days_and_scope(self):
        import json
        from pathlib import Path
        path = Path(__file__).resolve().parents[1] / "data" / "grocery_weekend_evidence_2026_11.json"
        rows = {row["venue"]: row for row in json.loads(path.read_text(encoding="utf-8"))["routine_restaurants"]}
        expected = {
            "56 Maison Chapelle": ("metz", 18, ["sat", "sun"]),
            "Auberge du Zoo": ("mulhouse", 19.5, ["sun"]),
            "Restaurant Tonneau": ("strasbourg", 19.9, ["sat"]),
            "Meistermann": ("colmar", 20.5, ["sat", "sun"]),
        }
        for venue, (city, price, days) in expected.items():
            with self.subTest(venue=venue):
                row = rows[venue]
                self.assertEqual((row["city"], row["price_per_person"], row["days"]), (city, price, days))
                self.assertEqual(row["checked_at"], "2026-12-08")
        self.assertIn("não pressupor almoço", rows["Auberge du Zoo"]["notes"])
        self.assertIn("domingo fechado fora de dezembro", rows["Restaurant Tonneau"]["notes"])

    def test_weekly_reference_and_separate_outing_scope(self):
        from reconciled_trip_research import load_extended_research, grocery_reference
        payload = load_extended_research()
        self.assertEqual(len(grocery_reference(payload)["rows"]), 4)
        self.assertEqual(len(payload["weekend_restaurants"]), 6)
        routine = routine_cost_examples()
        self.assertEqual(len(routine["rows"]), 27)
        self.assertAlmostEqual(routine["consumed_eur"], 103.1)
        self.assertAlmostEqual(routine["purchase_eur"], 111.83)
        self.assertGreater(routine["purchase_eur"], routine["consumed_eur"])
        self.assertEqual({row["city"] for row in routine["recurring"] if row["category"] == "Lavanderia"},
                         {"metz", "strasbourg", "mulhouse", "colmar"})
        sunday = next(row for row in routine["menus"] if row["venue"] == "Le 34")
        self.assertEqual((sunday["days"], sunday["price_per_person"]), (["sun"], 32))


    def test_research_selection_converts_period_and_preserves_documentary_totals(self):
        from city_market import routine_grocery_reference, routine_grocery_period_amount
        from rec08_economic_comparison_model import compare_stay_scenarios
        projection = project_economics(["metz", "colmar", "mulhouse", "strasbourg"], ["paris"],
                                       research=load_research(include_candidates=True))
        default = compare_stay_scenarios(projection)
        selected = compare_stay_scenarios(projection, researched_groceries=True)
        amount = routine_grocery_period_amount(projection["basket"]["nights"])
        self.assertEqual(routine_grocery_period_amount(60), 883.71)
        for base in projection["base_ids"]:
            old = default["scenarios"]["balanced"]["comparison"]["cities"][base]["categories"]
            new = selected["scenarios"]["balanced"]["comparison"]["cities"][base]["categories"]
            self.assertEqual(new["groceries"]["amount_eur"], amount)
            self.assertEqual({k:v for k,v in old.items() if k!="groceries"},
                             {k:v for k,v in new.items() if k!="groceries"})
            self.assertIsNone(projection["cities"][base]["documented_ranges_brl"]["groceries"])
        self.assertEqual(routine_grocery_reference()["weekly_eur_couple"], 103.1)
        with self.assertRaises(ValueError):
            compare_stay_scenarios(projection, researched_groceries=True, groceries_eur=20)

    def test_explicit_historical_identity_and_invalid_contract(self):
        from copy import deepcopy
        from reconciled_trip_research import load_extended_research, grocery_reference
        payload = load_extended_research()
        original = grocery_reference(payload)
        payload["groceries"][0]["checked_at"] = "2026-12-09"
        self.assertEqual(len(grocery_reference(payload)["rows"]), len(original["rows"]))
        for change in ("duplicate", "city", "quantity", "evidence", "missing"):
            bad = deepcopy(payload)
            bad["groceries"][0]["checked_at"] = bad["checked_at"]
            if change == "duplicate":
                bad["recurring_examples"].append(deepcopy(bad["recurring_examples"][0]))
            elif change == "city":
                bad["routine_restaurants"][0]["city"] = "invalid"
            elif change == "quantity":
                bad["weekly_basket"]["items"][0]["packages"] = -1
            elif change == "evidence":
                bad["groceries"][0]["price_evidence"]["status"] = "unknown"
            else:
                del bad["recurring_examples"][0]["unit"]
            with self.subTest(change=change), self.assertRaises((ValueError, KeyError)):
                routine_cost_examples(bad)

    def test_housing_caveat_reaches_financial_options(self):
        from rec08_economic_comparison_model import scenario_housing_options
        projection = project_economics(["mulhouse", "colmar"], ["paris"], research=load_research(include_candidates=True))
        options = scenario_housing_options(projection)
        aube = next(x for x in options["mulhouse"] if "45041" in x["finance_id"])
        for caveat in ("Seguro residencial obrigatório", "500 kWh", "€80", "seis meses"):
            self.assertIn(caveat, aube["limitations"])
        self.assertFalse(aube["utilities_fully_included"])
        self.assertEqual(aube["scenario_price_basis"], "rec06_precedence")
        self.assertEqual(aube["monthly_eur"], 1240)
        self.assertNotIn("electricity", aube["utilities_included"])
        self.assertNotIn("electricity", aube["utilities_excluded"])
        self.assertEqual(sum("45041" in x["finance_id"] for x in options["mulhouse"]), 1)
        self.assertFalse(any("21368" in x["finance_id"] for x in options["colmar"]))
        from data26a_housing_evidence_model import project_housing_evidence
        from housing_finance_model import housing_finance_options, missing_supplement_fields
        from rec06_base_research_model import load_rec06
        from rec08_economic_comparison_model import housing_window
        research = load_research(include_candidates=True)
        rows = housing_finance_options(housing_window(), research, project_housing_evidence(research=research), load_rec06())
        matches = [row for row in rows if "45041" in row["id"]]
        self.assertEqual(len(matches), 1)
        row = matches[0]
        self.assertEqual(row["kind"], "historical_rec06")
        self.assertEqual(row["amount"], 1240)
        self.assertIn("Seguro residencial obrigatório", " ".join(row["limitations"]))
        self.assertNotIn("electricity", row["utilities_included"])
        self.assertIn("utilities_total", missing_supplement_fields(row))
        self.assertFalse(row["complete_expense"])


    def test_adoption_archive_roundtrip_and_digest_revalidation(self):
        from unittest.mock import patch
        from trip_plan_model import new_plan
        from city_market import routine_grocery_reference
        from rec08_economic_comparison_model import housing_window
        from financial_adoption_model import adopt_food, decisions, resolve_adoptions, grocery_origin
        from financial_adoption_archive import export_financial_decisions, restore_financial_records
        from financial_dashboard_model import _state
        plan = new_plan()
        state = {"rec03a_identity": "fin06c1-fixture"}
        kwargs = dict(base_id=plan["base_city"], window=housing_window(plan),
                      scenario_id=plan["budget_scenario"], fx=6.3)
        self.assertEqual(decisions(state, plan), {})
        adopt_food(state, plan, researched_basket=True, **kwargs)
        record = decisions(state, plan)["food"]
        reference = routine_grocery_reference()
        self.assertEqual(record["value"]["reference"], reference)
        self.assertEqual(record["value"]["groceries_eur_day"], reference["weekly_eur_couple"]/7)
        restored = restore_financial_records(export_financial_decisions(state, plan), plan)
        active, status = resolve_adoptions(plan, restored, 0)
        self.assertIn("food", active)
        self.assertEqual(status["food"]["state"], "adopted")
        label, _ = grocery_origin(("manual", "fixture"), reference)
        self.assertEqual(label, "Cesta ilustrativa FIN06C1")
        self.assertEqual(_state({"key":"groceries","origin":label,"amount_brl":1}, "empty"), "Hipótese utilizada")
        with patch("city_market.routine_grocery_reference", return_value={**reference, "basket_digest":"0"*64}):
            active, status = resolve_adoptions(plan, restored, 0)
            self.assertNotIn("food", active)
            self.assertEqual(status["food"]["state"], "review")
        with self.assertRaises(ValueError):
            adopt_food(state, plan, researched_basket=True, common_basket=True, **kwargs)

    def test_live_data_changes_are_scoped_to_target_cities_and_components(self):
        import json
        from copy import deepcopy
        from pathlib import Path
        from data26a_housing_evidence_model import project_housing_evidence
        from rec08_economic_comparison_model import load_economic_sources, scenario_housing_options
        research = load_research(include_candidates=True)
        actual_sources = load_economic_sources(research)
        baseline = deepcopy(actual_sources)
        path = Path(__file__).resolve().parents[1] / "data" / "housing_quote_observations_2027.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["monthly_offers"] = [row for row in payload["monthly_offers"]
                                     if row["listing_id"] not in ("21368", "45041")]
        baseline["monthly_housing"] = project_housing_evidence(payload, research=research)["monthly_offers"]
        baseline["market"]["urban_references"]["metz"]["eligibility"] = "Período de cobrança não confirmado"
        bases = ["metz", "colmar", "mulhouse", "strasbourg", "lille"]
        old = project_economics(bases, ["paris"], research=research, sources=baseline)
        new = project_economics(bases, ["paris"], research=research, sources=actual_sources)
        for base in bases:
            a, b = old["cities"][base], new["cities"][base]
            self.assertEqual(a["documented_ranges_brl"], b["documented_ranges_brl"])
            self.assertEqual(a["intercity"], b["intercity"])
            self.assertEqual(a["groceries_hypothesis"], b["groceries_hypothesis"])
            self.assertEqual(a["dining_reference"], b["dining_reference"])
            if base not in ("metz", "colmar", "mulhouse"):
                self.assertEqual(a, b)
        self.assertIsNone(scenario_urban_reference(old["cities"]["metz"], old["basket"]))
        self.assertIsNotNone(scenario_urban_reference(new["cities"]["metz"], new["basket"]))
        old_options, new_options = scenario_housing_options(old), scenario_housing_options(new)
        self.assertEqual(old_options["colmar"], new_options["colmar"])
        self.assertEqual(len(new_options["mulhouse"]), len(old_options["mulhouse"])+1)
        self.assertTrue(any("45041" in row["finance_id"] for row in new_options["mulhouse"]))
