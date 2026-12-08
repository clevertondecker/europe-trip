"""FIN06A: diagnostic replay stays read-only, reproducible and reconciled."""
import unittest
from decimal import Decimal

from tools.audit_fin06a_financial_traceability import audit


class FinancialTraceabilityAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = audit()
        cls.scenarios = cls.report["scenarios"]

    def test_replay_and_reconciliation(self):
        self.assertEqual(audit(), self.report)
        self.assertEqual(self.report["source"]["kind"], "snapshot_2026")
        self.assertIsNone(self.report["source"]["price_research_date"])
        self.assertIsNone(self.report["source"]["sync_date"])
        self.assertEqual(self.report["fixture"]["housing"]["nights"], 59)
        for row in self.scenarios.values():
            self.assertTrue(row["reconciled"])
            self.assertEqual(sum(g["amount_brl"] for g in row["groups"].values()),
                             row["subtotal_brl"])
            self.assertEqual(row["groups"]["reserve"]["amount_brl"], row["reserve_brl"])

    def test_route_costs_and_unknowns(self):
        s = self.scenarios
        self.assertGreater(s["known_destination"]["subtotal_brl"], s["empty"]["subtotal_brl"])
        self.assertEqual(s["removed_destination"], s["empty"])
        self.assertEqual(s["unknown_destination"]["subtotal_brl"], s["known_destination"]["subtotal_brl"])
        self.assertTrue(any("interlaken" in item.lower() for item in s["unknown_destination"]["pending"]))
        self.assertEqual(s["free_attraction"]["subtotal_brl"], s["known_destination"]["subtotal_brl"])
        self.assertTrue(s["free_attraction"]["free_visits"])
        self.assertTrue(any("ingresso" in p.lower() for p in s["unknown_attraction"]["pending"]))
        self.assertEqual(s["paid_attraction"]["subtotal_brl"] -
                         s["removed_paid_attraction"]["subtotal_brl"], Decimal("201.60"))
        self.assertEqual(s["target_60k"]["subtotal_brl"], s["target_70k"]["subtotal_brl"])
        self.assertEqual(s["dated_visit"]["subtotal_brl"], s["known_destination"]["subtotal_brl"])
        self.assertEqual(s["wishlist_only"]["subtotal_brl"], s["empty"]["subtotal_brl"])

    def test_housing_durations_and_consumer_scope(self):
        s = self.scenarios
        self.assertEqual(s["housing_two_months"]["groups"]["housing"]["amount_brl"], Decimal("8190.00"))
        self.assertEqual(s["housing_prorata"]["groups"]["housing"]["amount_brl"], Decimal("8053.50"))
        self.assertEqual(s["housing_with_deposit"]["deposit_brl"], Decimal("2000.00"))
        self.assertEqual(s["housing_with_deposit"]["groups"]["housing"]["amount_brl"], Decimal("10300.00"))
        self.assertEqual(s["housing_with_deposit"]["subtotal_brl"] - s["empty"]["subtotal_brl"],
                         Decimal("10300.00") - s["empty"]["groups"]["housing"]["amount_brl"])
        self.assertEqual(s["base_change"]["groups"]["housing"]["amount_brl"],
                         s["known_destination"]["groups"]["housing"]["amount_brl"])
        self.assertGreater(s["europe_longer"]["subtotal_brl"], s["empty"]["subtotal_brl"])
        self.assertEqual(s["italy_15_without_hypothesis"]["groups"]["italy"]["amount_brl"],
                         s["empty"]["groups"]["italy"]["amount_brl"])
        self.assertTrue(s["italy_15_with_hypothesis"]["italy_hypothesis_adopted"])
        self.assertGreater(s["higher_outing_fx"]["subtotal_brl"], s["known_destination"]["subtotal_brl"])
        self.assertEqual(s["higher_outing_fx"]["groups"]["food"]["amount_brl"],
                         s["known_destination"]["groups"]["food"]["amount_brl"])
        self.assertNotEqual(s["reprice_inherited_euro"]["groups"]["food"]["amount_brl"],
                            s["known_destination"]["groups"]["food"]["amount_brl"])
        self.assertEqual(self.report["consumer_comparison"]["same_scope_comparison_delta_brl"], 0)

    def test_italy_fixture_uses_actual_selection(self):
        cases = self.report["italy_cases"]
        self.assertTrue(all(p["eligible"] for p in cases.values()))
        self.assertEqual(cases["fifteen_days"]["window"]["nights"], 14)
        self.assertNotEqual(cases["redistributed_nights"]["replacement_brl"],
                            cases["fifteen_days"]["replacement_brl"])
        self.assertEqual(cases["paid_italy_attraction"]["components_eur"]["known_tickets"] -
                         cases["fifteen_days"]["components_eur"]["known_tickets"], 36)


if __name__ == "__main__":
    unittest.main()
