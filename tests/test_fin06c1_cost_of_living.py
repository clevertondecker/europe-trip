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
        table=app.dataframe[0].value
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
