"""FIN06B2 regression: one row per canonical group and live native actions."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from attractions_model import load_attractions
from tools.audit_fin06a_financial_traceability import consumer_fixture
from data_model import load_data, money_brl
from rec08_economic_comparison_model import housing_window
from financial_adoption_model import adopt_food, decisions
from financial_dashboard_model import dashboard_projection
from route_budget_model import grounded_itinerary_projection

SOURCE = """
import streamlit as st
from budget_sections_ui import render_budget_summary
from data_model import load_data
render_budget_summary(load_data(), st.session_state["test_plan"], False)
"""


class VisualDashboardTests(unittest.TestCase):
    def test_recovery_controls_survive_projection_and_distribution_errors(self):
        plan = consumer_fixture(load_attractions())
        state = {"rec03a_identity":"owner-fixture"}
        adopt_food(state,plan,base_id=plan["base_city"],window=housing_window(plan),
                   scenario_id=plan["budget_scenario"],fx=6.7,groceries_eur_day=20)
        for target in ("route_budget_ui.route_budget_projection",
                       "financial_dashboard_model.dashboard_projection"):
            with self.subTest(target=target), patch(target,side_effect=ValueError("fixture")):
                app = AppTest.from_string(SOURCE,default_timeout=120)
                app.session_state["test_plan"]=deepcopy(plan)
                for key,value in state.items():
                    app.session_state[key]=deepcopy(value)
                app.run()
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertFalse(any(m.label=="Subtotal das despesas consideradas" for m in app.metric))
                self.assertEqual(sum(b.key=="fin06b_remove_dashboard_food" for b in app.button),1)
                self.assertFalse(any(b.key=="fin06b1_remove_food" for b in app.button))
                app.button(key="fin06b_remove_dashboard_food").click().run()
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertEqual(decisions(app.session_state,plan),{})
                self.assertEqual(app.session_state["test_plan"],plan)

    def test_adopted_food_removal_and_revision_are_native_and_exact(self):
        plan = consumer_fixture(load_attractions())
        state = {"rec03a_identity":"owner-fixture"}
        adopt_food(state,plan,base_id=plan["base_city"],window=housing_window(plan),
                   scenario_id=plan["budget_scenario"],fx=6.7,groceries_eur_day=20)
        expected = grounded_itinerary_projection(load_data(),False,plan,adoptions=decisions(state,plan))
        app = AppTest.from_string(SOURCE,default_timeout=120)
        app.session_state["test_plan"] = deepcopy(plan)
        for k,v in state.items():
            app.session_state[k] = deepcopy(v)
        with patch("continuity_ui._private_store",return_value=None):
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(next(m.value for m in app.metric if m.label=="Subtotal das despesas consideradas"),
                             money_brl(expected["partial_total_brl"]))
            rows = [m.value for m in app.markdown if 'class="fin06b2-expense"' in m.value]
            self.assertEqual(len(rows),len(dashboard_projection(expected)["groups"]))
            food = next(row for row in rows if 'aria-label="Alimentação:' in row)
            self.assertIn("Hipótese adotada",food)
            self.assertNotIn("Hipótese adotada · Hipótese utilizada",food)
            self.assertEqual(sum(b.key=="fin06b1_remove_food" for b in app.button),1)
            self.assertFalse(any(b.key=="fin06b_remove_dashboard_food" for b in app.button))
            self.assertIn("Referência histórica",food)
            self.assertIn("escopos não comparáveis",food)
            self.assertEqual(app.button(key="fin06b1_card_food").label,"Revisar hipótese")
            app.button(key="fin06b1_card_food").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["fin06b1_review_request"]["kind"],"food")
            self.assertEqual(decisions(app.session_state,plan),decisions(state,plan))
            app.button(key="fin06b1_remove_food").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(decisions(app.session_state,plan),{})
            baseline = grounded_itinerary_projection(load_data(),False,plan)
            self.assertEqual(next(m.value for m in app.metric if m.label=="Subtotal das despesas consideradas"),
                             money_brl(baseline["partial_total_brl"]))
            self.assertEqual(app.session_state["test_plan"],plan)


if __name__ == "__main__":
    unittest.main()
