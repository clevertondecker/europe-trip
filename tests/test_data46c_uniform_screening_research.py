"""DATA46C: source-backed housing increment, not a confirmed quote."""
import unittest
from rec06_base_research_model import load_rec06
from tools.audit_rec11_evidence import read
from rec08_economic_comparison_model import housing_window
from housing_finance_model import rec06_monthly_terms

class Data46cUniformResearchTest(unittest.TestCase):
    def test_reviewed_housing_observation(self):
        audit = read("data46c_uniform_screening_research_2026_12.json")
        live = {(r["base_id"], r["source_url"]): r for r in load_rec06()["housing"]}
        expected = {"lille": (1800, 800, 3), "angers": (900, 500, 12), "dijon": (1300, 1250, 6)}
        self.assertEqual({a["record"]["base_id"] for a in audit["housing_admissions"]}, set(expected))
        for item in audit["housing_admissions"]:
            row = item["record"]
            self.assertEqual(live[row["base_id"], row["source_url"]], row)
            self.assertTrue(item["private_entire_unit_advertised"])
            self.assertTrue(item["furnished_advertised"])
            self.assertFalse(item["independent_verification"])
            self.assertFalse(item["workspaces_verified"])
            self.assertFalse(row["availability_2027_confirmed"])
            self.assertFalse(row["internet_verified"])
            self.assertFalse(row["all_fees_verified"])
            self.assertIsNone(row["quote_total_eur"])
            self.assertGreaterEqual(row["advertised_capacity"], 2)
            terms = rec06_monthly_terms(row, housing_window())
            self.assertTrue(terms["applicable"])
            monthly, deposit, maximum = expected[row["base_id"]]
            self.assertEqual(terms["monthly"], monthly)
            self.assertEqual(row["deposit_eur"], deposit)
            self.assertEqual(item["maximum_months"], maximum)
            self.assertEqual(row["advertised_internet"], "included")
            self.assertIsNone(row["internet_speed_mbps"])

    def test_price_reconciliation_is_not_a_duplicate_active_offer(self):
        audit = read("data46c_uniform_screening_research_2026_12.json")
        reconciliation = audit["price_reconciliations"][0]
        old = reconciliation["previous_observation"]
        selected = reconciliation["selected_observation"]
        self.assertEqual(old["status"], "superseded_not_reproduced")
        self.assertEqual(old["record"]["monthly_eur_incl_charges"], 1350)
        self.assertEqual(old["record"]["deposit_eur"], 500)
        self.assertEqual(selected["base_rent_eur"] + selected["monthly_charges_eur"], 1800)
        rows = [r for r in load_rec06()["housing"] if r["source_url"] == reconciliation["source_url"]]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["monthly_eur_incl_charges"], selected["monthly_eur_incl_charges"])
        self.assertEqual(rows[0]["deposit_eur"], selected["deposit_eur"])
