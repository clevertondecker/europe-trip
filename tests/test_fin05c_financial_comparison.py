"""FIN05C: compare real ledgers, preserve missing data and avoid UI state mutation."""
from copy import deepcopy
from decimal import Decimal
import unittest

from data_model import load_data
from trip_plan_model import new_plan
from route_budget_model import current_itinerary_projection
from financial_comparison_model import compare_route_estimates


class FinancialComparisonTests(unittest.TestCase):
    def setUp(self):
        self.data = load_data()
        self.plan = new_plan(base="strasbourg")
        self.plan.update(total_days=75, italy_days=15)
        self.current = current_itinerary_projection(self.data, False, self.plan)

    def test_identical_reports(self):
        before = deepcopy(self.current)
        view = compare_route_estimates(self.current, self.current)
        self.assertEqual(view["partial_delta_brl"], Decimal("0.00"))
        self.assertEqual(view["unallocated_delta_brl"], Decimal("0.00"))
        self.assertFalse(view["coverage_differs"])
        self.assertEqual(self.current, before)

    def test_real_alternatives_reconcile(self):
        before = deepcopy(self.plan)
        for city in ("mulhouse", "colmar"):
            alternative = current_itinerary_projection(
                self.data, False, {**self.plan, "base_city": city, "total_days": 70})
            view = compare_route_estimates(self.current, alternative)
            self.assertTrue(view["coverage_differs"])
            self.assertEqual(view["partial_delta_brl"],
                             alternative["partial_total_brl"] - self.current["partial_total_brl"])
            self.assertEqual(sum((row["delta_brl"] for row in view["rows"]
                                  if row["delta_brl"] is not None), Decimal("0"))
                             + view["unallocated_delta_brl"], view["partial_delta_brl"])
            housing = next(row for row in view["rows"] if row["key"] == "housing")
            self.assertIn("não equivalentes", housing["status"])
        self.assertEqual(self.plan, before)

    def test_unknown_outings_not_zero_or_savings(self):
        alternative = deepcopy(self.current)
        alternative["price_state"] = "unknown"
        alternative["destination_ids"] = ("interlaken",)
        view = compare_route_estimates(self.current, alternative)
        row = next(row for row in view["rows"] if row["key"] == "outings")
        self.assertIsNone(row["alternative_brl"])
        self.assertIsNone(row["delta_brl"])
        self.assertTrue(view["coverage_differs"])

    def test_unavailable_and_inconsistent(self):
        self.assertIsNone(compare_route_estimates(self.current, None))
        self.assertIsNone(compare_route_estimates(self.current, {**self.current, "available": False}))
        with self.assertRaises(ValueError):
            compare_route_estimates(self.current, {**self.current,
                "partial_total_brl": self.current["partial_total_brl"] + Decimal(".01")})

    def test_signed_adjustment_and_deposit_not_added(self):
        alternative = deepcopy(self.current)
        alternative["rows"].append({"key": "covered_fees", "label": "Dedução",
                                    "amount_brl": Decimal("-100.00"), "origin": "Conciliação explícita"})
        alternative["partial_total_brl"] -= Decimal("100.00")
        alternative["deposit_brl"] = Decimal("2000.00")
        view = compare_route_estimates(self.current, alternative)
        self.assertEqual(view["partial_delta_brl"], Decimal("-100.00"))
        row = next(row for row in view["rows"] if row["key"] == "reconciliation")
        self.assertEqual(row["delta_brl"], Decimal("-100.00"))

    def test_italy_window_and_draft_roundtrip(self):
        from financial_quote_handoff import (window_for_days, remember_simulation,
            restore_simulation, simulation_draft)
        state = {"ux_mode_value": "Simulação", "fin05c_italy_days": 10,
                 "scenario_base_selected": "strasbourg", "ux_days_value": 60,
                 "unified_override_rent": True}
        remember_simulation(state, self.plan, "strasbourg", 60, True)
        self.assertEqual(simulation_draft(state, self.plan)["italy_days"], 10)
        state.pop("fin05c_italy_days")
        self.assertFalse(restore_simulation(state, self.plan))
        self.assertEqual(state["fin05c_italy_days"], 10)
        state["fin05c_italy_days"] = 12
        self.assertTrue(restore_simulation(state, self.plan))
        self.assertFalse(state["unified_override_rent"])
        self.assertNotEqual(window_for_days(self.plan, 60, 10),
                            window_for_days(self.plan, 60, 12))
        self.assertEqual(self.plan["italy_days"], 15)

    def test_reserve_only_change_and_assumptions(self):
        alternative = deepcopy(self.current)
        reserve = next(r for r in alternative["rows"] if r["key"] == "reserve")
        reserve["amount_brl"] += Decimal("500")
        alternative["reserve_brl"] += Decimal("500")
        alternative["partial_total_brl"] += Decimal("500")
        view = compare_route_estimates(self.current, alternative)
        self.assertEqual(view["reserve_delta_brl"], Decimal("500"))
        self.assertEqual(view["expense_delta_brl"], Decimal("0"))
        self.assertTrue(view["assumptions_differ"])
        self.assertFalse(view["coverage_differs"])

    def test_alternative_italy_calculator_uses_selected_days(self):
        from italy_budget_ui import exploratory_italy_plan
        from italy_honeymoon_model import load_honeymoon, italy_budget_preview, ticket_sample, AIRPORT_TICKET_IDS
        data = load_honeymoon()
        before = deepcopy(self.plan)
        for days in (8, 10, 15):
            plan = exploratory_italy_plan(self.plan, data, days, "balanced", 3, 0, "maiori")
            snapshot = plan["italy_proposal"]
            sample = ticket_sample(data, "balanced", snapshot=snapshot, visits=[])
            allocations = {r["id"]:"italy" for r in sample["items"] if r["id"] in AIRPORT_TICKET_IDS}
            preview = italy_budget_preview(data, "balanced", dict(rome_hotel_night=100,
                coast_hotel_night=100, food_couple_per_day=50, extra_local_transport=100,
                additional_admissions=0), 6.3, italy_days=days, remaining_allowance_eur=100,
                airport_allocations=allocations, snapshot=snapshot, visits=[])
            self.assertTrue(preview["eligible"])
            self.assertEqual(preview["components_eur"]["food_couple_per_day"], days*50)
            self.assertEqual(preview["window"]["nights"], days-1)
        self.assertEqual(self.plan, before)

    def test_italy_state_cleared_on_plan_change(self):
        from financial_quote_handoff import remember_simulation, restore_simulation
        state = {"ux_mode_value":"Simulação", "fin05c_italy_days":8,
                 "fin03b_apply_stale":True}
        remember_simulation(state, self.plan, "strasbourg", 60, True)
        restore_simulation(state, {**self.plan, "plan_id":"new"})
        self.assertNotIn("fin05c_italy_days", state)
        self.assertNotIn("fin03b_apply_stale", state)

    def test_real_ui_read_only(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
import streamlit as st
from data_model import load_data
from trip_plan_model import new_plan
from route_budget_model import current_itinerary_projection
from financial_comparison_ui import render_financial_comparison
p = new_plan(base="strasbourg")
p.update(total_days=75, italy_days=15)
r = current_itinerary_projection(load_data(), False, p)
st.session_state["fin04a_scope"] = "existing-scope"
render_financial_comparison(r, r)
""", default_timeout=120).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertEqual(len(app.metric), 2)
        self.assertEqual(app.session_state["fin04a_scope"], "existing-scope")
        self.assertEqual(app.button(key="fin05c_open_quotes").label, "Consultar cotações")


if __name__ == "__main__":
    unittest.main()
