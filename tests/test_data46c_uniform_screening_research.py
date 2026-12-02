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
            self.assertEqual(row["advertised_capacity"], 2)
            terms = rec06_monthly_terms(row, housing_window())
            self.assertTrue(terms["applicable"])
            self.assertEqual(terms["monthly"], 1350)
            self.assertEqual(item["maximum_months"], 3)
            self.assertEqual(row["advertised_internet"], "included")
            self.assertIsNone(row["internet_speed_mbps"])
