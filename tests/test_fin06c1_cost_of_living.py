"""FIN06C1 round 1: re-use published inputs, not a new cost engine."""
import unittest
from city_market import grocery_price_examples, urban_pass_references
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
        self.assertEqual(len(app.dataframe),1)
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
