"""FIN05A: presentation-only grouping and real consumer contracts."""
from copy import deepcopy
from decimal import Decimal
import unittest
from unittest.mock import patch

from data_model import load_data, money_brl
from financial_dashboard_model import dashboard_projection
from route_budget_model import current_itinerary_projection
from trip_plan_model import new_plan
from streamlit.testing.v1 import AppTest


class FinancialDashboardModelTests(unittest.TestCase):
    def test_real_plans_reconcile_and_preserve_sources(self):
        data = load_data()
        for base in ("strasbourg", "mulhouse", "colmar", "freiburg"):
            for scenario in ("60k", "70k"):
                with self.subTest(base=base, scenario=scenario):
                    plan = new_plan(base=base)
                    plan.update(total_days=75, italy_days=15, budget_scenario=scenario,
                                packages={"interlaken": []})
                    before = deepcopy((data, plan))
                    report = current_itinerary_projection(data, False, plan)
                    report_before = deepcopy(report)
                    view = dashboard_projection(report)
                    self.assertEqual(view["total_brl"], report["partial_total_brl"])
                    self.assertEqual(sum(g["amount_brl"] for g in view["groups"]), view["total_brl"])
                    self.assertEqual(view["expenses_brl"] + view["reserve_brl"], view["total_brl"])
                    self.assertEqual(view["reserve_brl"], report["reserve_brl"])
                    grouped = [r["key"] for g in view["groups"] for r in g["rows"]]
                    self.assertCountEqual(grouped, [r["key"] for r in report["rows"]])
                    self.assertEqual(view["by_key"]["italy"]["states"], ("Provisão",))
                    self.assertTrue(any("15 dias" in fact and "10 dias" in fact
                                        for _, fact, _ in view["insights"]))
                    self.assertEqual(report, report_before)
                    self.assertEqual((data, plan), before)

    def test_empty_unknown_and_partial_outings(self):
        data = load_data()
        plan = new_plan()
        report = current_itinerary_projection(data, False, plan)
        view = dashboard_projection(report)
        self.assertTrue(view["by_key"]["outings"]["no_selection"])
        self.assertFalse(any(title == "Completar custos dos passeios" for title, _, _ in view["insights"]))
        # Explicitly exercise each state independent of catalogue changes.
        report = deepcopy(report)
        report["destination_ids"] = ("interlaken",)
        report["price_state"] = "unknown"
        view = dashboard_projection(report)
        self.assertTrue(view["by_key"]["outings"]["missing"])
        self.assertEqual(view["by_key"]["outings"]["states"], ("A pesquisar",))
        self.assertTrue(any(title == "Completar custos dos passeios" for title, _, _ in view["insights"]))
        report["price_state"] = "partial"
        view = dashboard_projection(report)
        self.assertFalse(view["by_key"]["outings"]["missing"])
        self.assertEqual(view["by_key"]["outings"]["states"], ("Pesquisado parcialmente",))

    def test_signed_reconciliation_and_mixed_sources(self):
        report = current_itinerary_projection(load_data(), False, new_plan())
        report = deepcopy(report)
        report["rows"].append({"key":"covered_fees", "label":"Dedução de taxas já provisionadas",
                               "amount_brl":Decimal("-100.00"), "origin":"Conciliação explícita"})
        report["partial_total_brl"] -= Decimal("100.00")
        report["deposit_brl"] = Decimal("2000.00")
        next(r for r in report["rows"] if r["key"]=="dining")["origin"] = "Hipótese manual"
        view = dashboard_projection(report)
        self.assertFalse(view["proportional"])
        self.assertIn("Provisão", view["by_key"]["food"]["states"])
        self.assertIn("Hipótese utilizada", view["by_key"]["food"]["states"])
        self.assertTrue(any(r["amount_brl"] == Decimal("-100.00")
                            for r in view["by_key"]["reconciliation"]["rows"]))
        self.assertEqual(sum(g["amount_brl"] for g in view["groups"]), report["partial_total_brl"])
        self.assertEqual(view["expenses_brl"], report["partial_total_brl"] - report["reserve_brl"])

    def test_invalid_and_missing_composition(self):
        report = current_itinerary_projection(load_data(), False, new_plan())
        self.assertIsNone(dashboard_projection({**report, "available":False}))
        self.assertIsNone(dashboard_projection({**report, "rows":None}))
        with self.assertRaisesRegex(ValueError, "não reconciliada"):
            dashboard_projection({**report, "partial_total_brl":report["partial_total_brl"]+Decimal(".01")})


class FinancialDashboardUITests(unittest.TestCase):
    def test_real_summary_and_range(self):
        source = """
import streamlit as st
from data_model import load_data
from trip_plan_model import new_plan
from budget_sections_ui import render_budget_summary
if "test_plan" not in st.session_state:
    plan = new_plan(base="strasbourg")
    plan.update(total_days=75, italy_days=15, packages={"interlaken":[]})
    st.session_state["test_plan"] = plan
render_budget_summary(load_data(), st.session_state["test_plan"], False)
"""
        # Keep private quotes opt-in; no external store in this test.
        with patch("budget_sections_ui.render_quotes_summary"):
            app = AppTest.from_string(source, default_timeout=120).run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            plan = deepcopy(app.session_state["test_plan"])
            expected = current_itinerary_projection(load_data(), False, plan)
            self.assertEqual(next(m.value for m in app.metric
                                  if m.label=="Subtotal das despesas consideradas"),
                             money_brl(expected["partial_total_brl"]))
            markup = "\n".join(m.value for m in app.markdown)
            self.assertIn("Para onde vai o dinheiro?", markup)
            self.assertIn("O que merece nossa atenção?", markup)
            self.assertIn("Despesas sem reserva", markup)
            self.assertIn(money_brl(expected["partial_total_brl"] - expected["reserve_brl"]), markup)
            self.assertIn("Caução reembolsável", markup)
            self.assertIn("59 noites", markup)
            self.assertTrue(any("não foi recalculado" in w.value for w in app.warning))
            scope = app.session_state["fin04a_scope"]
            self.assertEqual(sum(c.key=="fin04a_range_"+scope for c in app.checkbox),1)
            app.checkbox(key="fin04a_range_"+scope).check().run()
            app.number_input(key="fin04a_low_"+scope).set_value(1000.).run()
            app.number_input(key="fin04a_high_"+scope).set_value(2000.).run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            ranges = [m.value for m in app.markdown if "Com adicionais hipotéticos:" in m.value]
            self.assertEqual(len(ranges),1)
            self.assertIn(money_brl(expected["partial_total_brl"]+1000), ranges[0])
            app.number_input(key="fin04a_high_"+scope).set_value(500.).run()
            self.assertFalse(any("Com adicionais hipotéticos:" in m.value for m in app.markdown))
            self.assertEqual(app.session_state["test_plan"], plan)
            app.button(key="ux84_go_simulations").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual((app.session_state["ux_area"],app.session_state["ux_section"]),
                             ("Orçamento","Simulações"))
            self.assertEqual(app.session_state["test_plan"], plan)


if __name__ == "__main__":
    unittest.main()
