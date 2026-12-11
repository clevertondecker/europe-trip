"""FIN05B: contextual priorities over the existing FIN04A ledger."""
from copy import deepcopy
from decimal import Decimal
import unittest

from data_model import load_data
from financial_dashboard_model import dashboard_projection
from financial_comparison_model import compare_route_estimates
from route_budget_model import current_itinerary_projection
from trip_plan_model import new_plan


class FinancialPriorityTests(unittest.TestCase):
    def setUp(self):
        self.data = load_data()
        self.plan = new_plan(base="strasbourg")
        self.plan.update(total_days=75, italy_days=15, packages={"interlaken":[]})
        self.report = current_itinerary_projection(self.data, False, self.plan)

    def items(self, report):
        return {item["key"]:item for item in dashboard_projection(report)["priorities"]}

    def test_actual_reference_and_alternatives_use_own_duration(self):
        original = deepcopy(self.report)
        for city in ("mulhouse", "colmar"):
            plan = {**self.plan, "base_city":city, "italy_days":10, "total_days":65}
            alternative = current_itinerary_projection(self.data, False, plan)
            view = compare_route_estimates(self.report, alternative)
            left = self.items(self.report)["italy"]
            right = self.items(alternative)["italy"]
            self.assertEqual(left["level"],0)
            self.assertEqual(right["level"],2)
            self.assertIn("15 dias",left["fact"])
            self.assertIn("10 dias",right["fact"])
            self.assertEqual(view["alternative"]["priorities"],dashboard_projection(alternative)["priorities"])
            self.assertEqual(view["current"]["total_brl"],self.report["partial_total_brl"])
        self.assertEqual(self.report,original)

    def test_unknown_outings_and_empty_are_not_zero(self):
        report = deepcopy(self.report)
        report["price_state"] = "unknown"
        self.assertIsNone(self.items(report)["outings"]["amount_brl"])
        self.assertEqual(self.items(report)["outings"]["level"],1)
        order = [p["key"] for p in dashboard_projection(report)["priorities"]]
        self.assertEqual(order[:2],["italy","outings"])
        empty = current_itinerary_projection(self.data, False, new_plan())
        self.assertNotIn("outings",self.items(empty))

    def test_reviewed_housing_and_italy_do_not_reopen_initial_hypotheses(self):
        # Synthetic provenance exercise, amounts remain unchanged.
        report = deepcopy(self.report)
        next(r for r in report["rows"] if r["key"] == "rent")["origin"] = "Hipótese manual"
        report.update(italy_hypothesis_adopted=True, italy_hypothesis_applied=True,
                      italy_decision_origin="adopted")
        report["other_pending"] = ("Moradia adotada: conferir taxas.", "Itália: hipótese adotada.")
        priorities = self.items(report)
        self.assertEqual(priorities["housing"]["title"],"Revisar condições da moradia")
        self.assertEqual(priorities["italy"]["title"],"Validar preços da hipótese italiana")
        self.assertEqual(priorities["italy"]["level"],3)
        self.assertEqual(priorities["housing"]["level"],3)

    def test_amounts_are_considered_not_savings_and_reserve_does_not_rank(self):
        report = deepcopy(self.report)
        report["rows"].append({"key":"covered_fees","label":"Dedução",
            "amount_brl":Decimal("-100"),"origin":"Conciliação explícita"})
        report["partial_total_brl"] -= Decimal("100")
        report["deposit_brl"] = Decimal("9000")
        view = dashboard_projection(report)
        self.assertEqual(view["total_brl"],report["partial_total_brl"])
        items = self.items(report)
        self.assertNotIn("reserve",items)
        self.assertNotIn("reconciliation",items)
        self.assertIsNone(items["housing"]["amount_brl"])  # covered_fees is a separate credit
        self.assertLessEqual(len(items),4)
        self.assertIsNone(dashboard_projection({**report,"available":False}))

    def test_manual_rent_with_additional_adjustment_retains_provenance(self):
        report = deepcopy(self.report)
        rent = next(r for r in report["rows"] if r["key"]=="rent")
        rent["origin"] = "Hipótese manual + ajuste manual"
        self.assertIn("Hipótese utilizada",dashboard_projection(report)["by_key"]["housing"]["states"])
        self.assertEqual(self.items(report)["housing"]["title"],"Revisar condições da moradia")

    def test_deposit_unknown_vs_explicit_zero_with_no_other_housing_gaps(self):
        report = deepcopy(self.report)
        for row in report["rows"]:
            if row["key"] in ("rent","housing_fees","utilities"):
                row["origin"] = "Hipótese manual"
        report["housing_conditions_pending"] = False
        # Text changes must not affect the structured condition.
        report["other_pending"] = ("Moradia: texto legado.",)
        report["deposit_brl"] = None
        item = self.items(report)["housing"]
        self.assertIn("Caução ainda não informada",item["fact"])
        self.assertIn("fora das despesas",item["fact"])
        self.assertEqual(dashboard_projection(report)["total_brl"],self.report["partial_total_brl"])
        report["deposit_brl"] = Decimal("0")
        self.assertNotIn("housing",self.items(report))
        report["housing_conditions_pending"] = True
        report["other_pending"] = ("Redação alterada sem prefixo.",)
        self.assertEqual(self.items(report)["housing"]["title"],"Revisar condições da moradia")
        self.assertNotIn("Caução ainda não informada",self.items(report)["housing"]["fact"])

    def test_adopted_italy_warning_does_not_depend_on_message_prefix(self):
        report = deepcopy(self.report)
        report.update(italy_hypothesis_adopted=True, italy_hypothesis_applied=True,
                      italy_decision_origin="adopted")
        report["other_pending"] = ()
        self.assertEqual(self.items(report)["italy"]["title"],"Validar preços da hipótese italiana")

    def test_explicit_zero_rent_keeps_provenance(self):
        report = deepcopy(self.report)
        rent = next(r for r in report["rows"] if r["key"]=="rent")
        report["partial_total_brl"] -= rent["amount_brl"]
        rent.update(amount_brl=Decimal("0"),origin="Hipótese manual")
        report["other_pending"] = ("Moradia: verificar condições.",)
        self.assertEqual(self.items(report)["housing"]["title"],"Revisar condições da moradia")


if __name__ == "__main__":
    unittest.main()
