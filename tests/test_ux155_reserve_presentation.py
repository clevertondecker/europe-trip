"""UX155: compact presentation must preserve the single financial envelope."""
from copy import deepcopy
from decimal import Decimal
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from data_model import load_data, money_brl
from trip_plan_model import new_plan
from route_budget_model import grounded_itinerary_projection
from financial_dashboard_model import planning_reserve_summary
from financial_dashboard_ui import _reserve_rows


class ReservePresentationTests(unittest.TestCase):
    def test_rows_keep_precision_escape_and_distinguish_unknown_from_zero(self):
        result = _reserve_rows([("<label>", None), ("Zero", Decimal("0")),
                                ("Exato", Decimal("115041.02"))])
        self.assertIn("&lt;label&gt;", result)
        self.assertNotIn("<label>", result)
        self.assertIn("A pesquisar", result)
        self.assertIn(money_brl(Decimal("0")).replace(" ", "\u00a0"), result)
        self.assertIn(money_brl(Decimal("115041.02")).replace(" ", "\u00a0"), result)

    def test_both_consumers_keep_all_sections_and_one_producer(self):
        plan = new_plan()
        report = grounded_itinerary_projection(load_data(), False, plan)
        envelope = planning_reserve_summary(report, plan)
        self.assertIsNotNone(envelope)
        for promoted in (False, True):
            with self.subTest(promoted=promoted):
                case = deepcopy(envelope)
                case["deposit_brl"] = None
                case["cash_with_known_deposit_brl"] = None
                case["explicit_outing_alternative"] = {
                    "recommended_brl": (Decimal("100000"), Decimal("110000")),
                    "below_historical_provision": True,
                    "cash_with_known_deposit_brl": None,
                }
                original = deepcopy(case)
                source = """
import streamlit as st
from financial_dashboard_ui import render_planning_reserve
from trip_plan_model import new_plan
report = {"projection_mode": "grounded", "deposit_brl": None}
"""
                if promoted:
                    source += """
summary = st.container()
cash = st.container()
render_planning_reserve(report, new_plan(), summary_slot=summary, cash_slot=cash)
"""
                else:
                    source += "render_planning_reserve(report, new_plan())"
                app = AppTest.from_string(source, default_timeout=120)
                with patch("financial_dashboard_model.planning_reserve_summary",
                           return_value=case) as producer:
                    app.run()
                    self.assertEqual(producer.call_count, 1)
                self.assertFalse(app.exception, [e.message for e in app.exception])
                markup = "\n".join(m.value for m in app.markdown).replace("\u00a0", " ")
                captions = "\n".join(c.value for c in app.caption)
                for key in ("economy_brl", "likely_brl", "conservative_brl",
                            "ledger_total_brl", "expenses_before_margins_brl",
                            "pending_outings_provision_brl", "housing_upside_brl",
                            "italy_upside_brl", "outing_hotel_upside_brl",
                            "tax_allocation_risk_brl", "general_reserve_brl",
                            "italy_margin_remaining_brl"):
                    self.assertIn(money_brl(case[key]), markup, key)
                self.assertIn("A pesquisar", markup)
                self.assertIn("não probabilidades", captions)
                self.assertIn("Substitui o complemento provisório", captions)
                self.assertIn("Margem italiana original no ledger", captions)
                self.assertTrue(any("Não interprete" in w.value for w in app.warning))
                labels = [e.label for e in app.expander]
                self.assertIn("Memória do envelope", labels)
                self.assertIn("Sensibilidade cambial parcial (não somada ao caixa)", labels)
                for issue in case["issues"]:
                    self.assertIn(issue, captions)
                self.assertEqual([m.value for m in app.metric],
                                 [money_brl(case["recommended_brl"])] if promoted else [])
                if not promoted:
                    self.assertIn(money_brl(case["recommended_brl"]), markup)
                self.assertEqual(case, original)


if __name__ == "__main__":
    unittest.main()
