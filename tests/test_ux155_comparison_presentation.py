"""UX155 comparison UI: preserve canonical deltas and distinct resources."""
import unittest
from decimal import Decimal

from streamlit.testing.v1 import AppTest


class ComparisonPresentationTests(unittest.TestCase):
    def test_numeric_zero_and_unavailable_delta(self):
        from data_model import money_brl
        source = """
import streamlit as st
from copy import deepcopy
from decimal import Decimal
from data_model import load_data
from trip_plan_model import new_plan
from route_budget_model import current_itinerary_projection
from financial_comparison_model import compare_route_estimates
from financial_comparison_ui import render_financial_comparison
plan = new_plan(base="strasbourg")
plan.update(total_days=75, italy_days=15)
current = current_itinerary_projection(load_data(), False, plan)
alternative = deepcopy(current)
mode = st.radio("Caso", ["positive", "negative", "zero", "unavailable"])
delta = {"positive": Decimal("500"), "negative": Decimal("-100"),
         "zero": Decimal("0"), "unavailable": Decimal("0")}[mode]
reserve = next(row for row in alternative["rows"] if row["key"] == "reserve")
reserve["amount_brl"] += delta
alternative["reserve_brl"] += delta
alternative["partial_total_brl"] += delta
alternative["deposit_brl"] = None
if mode == "unavailable":
    alternative["italy_comparable_to_history"] = False
before = deepcopy((current, alternative))
view = compare_route_estimates(current, alternative)
render_financial_comparison(current, alternative, primary_summary=True)
assert (current, alternative) == before
st.session_state["expected"] = view
"""
        app = AppTest.from_string(source, default_timeout=120).run()
        for mode, expected in (("positive", Decimal("500")), ("negative", Decimal("-100")),
                               ("zero", Decimal("0")), ("unavailable", None)):
            with self.subTest(mode=mode):
                app.radio[0].set_value(mode).run()
                self.assertFalse(app.exception, [e.message for e in app.exception])
                view = app.session_state["expected"]
                self.assertEqual(view["partial_delta_brl"], expected)
                markup = "\n".join(m.value for m in app.markdown).replace("\u00a0", " ")
                captions = "\n".join(c.value for c in app.caption)
                from financial_comparison_ui import _delta
                self.assertIn("Diferença aritmética dos subtotais parciais: " + _delta(expected), markup)
                self.assertEqual(len(app.metric), 2)
                self.assertEqual([m.value for m in app.metric],
                                 [money_brl(view[k]["total_brl"]) for k in ("current", "alternative")])
                self.assertEqual(markup.count("class=\"ux155-comparison-resources\""), 2)
                self.assertIn("Despesas sem reserva geral", markup)
                self.assertIn("Caução fora do subtotal", markup)
                self.assertIn("A pesquisar", markup)
                self.assertIn("Não é economia confirmada", captions)
                self.assertEqual("não há diferença total calculada" in captions, expected is None)
                self.assertEqual(app.button(key="fin05c_open_quotes").label, "Consultar cotações")


if __name__ == "__main__":
    unittest.main()
