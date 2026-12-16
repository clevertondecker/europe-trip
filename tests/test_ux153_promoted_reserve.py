"""UX153 presentation contracts: use the same envelope for cash and deposit."""
from copy import deepcopy
from decimal import Decimal
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from data_model import load_data, money_brl
from trip_plan_model import new_plan
from route_budget_model import grounded_itinerary_projection
from financial_dashboard_model import planning_reserve_summary


class PromotedReserveTests(unittest.TestCase):
    def test_deposit_scopes_zero_unknown_and_unavailable(self):
        plan=new_plan()
        report=grounded_itinerary_projection(load_data(),False,plan)
        envelope=planning_reserve_summary(report,plan)
        self.assertIsNotNone(envelope)
        source="""
import streamlit as st
from decimal import Decimal
from financial_dashboard_ui import render_planning_reserve
from trip_plan_model import new_plan
summary=st.container()
cash=st.container()
render_planning_reserve({"projection_mode":"grounded","deposit_brl":Decimal("2000")},
                        new_plan(),summary_slot=summary,cash_slot=cash)
"""
        app=AppTest.from_string(source,default_timeout=120)
        for deposit in (Decimal("5000"),Decimal("2000"),Decimal("0"),None):
            with self.subTest(deposit=deposit):
                case=deepcopy(envelope)
                case["deposit_brl"]=deposit
                case["cash_with_known_deposit_brl"]=None if deposit is None else case["recommended_brl"]+deposit
                with patch("financial_dashboard_model.planning_reserve_summary",return_value=case) as producer:
                    app.run()
                    self.assertEqual(producer.call_count,1)
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertEqual([m.value for m in app.metric],[money_brl(case["recommended_brl"])])
                markup = "\n".join(m.value for m in app.markdown).replace("\u00a0"," ")
                self.assertIn("**Caução reembolsável para planejamento:** "+("A pesquisar" if deposit is None else money_brl(deposit)),markup)
                cash=case["cash_with_known_deposit_brl"]
                self.assertIn("**Caixa com caução conhecida:** "+("A pesquisar" if cash is None else money_brl(cash)),markup)
                self.assertEqual(sum("Caução da referência do roteiro:" in c.value for c in app.caption),int(deposit!=Decimal("2000")))
                self.assertEqual(sum("Caixa com caução conhecida:" in m.value for m in app.markdown),1)
        with patch("financial_dashboard_model.planning_reserve_summary",return_value=None) as producer:
            app.run()
            self.assertEqual(producer.call_count,1)
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(app.metric)
        self.assertTrue(any("recomendação indisponível" in c.value for c in app.caption))
        self.assertTrue(any("Caixa de planejamento indisponível" in c.value for c in app.caption))
        self.assertTrue(any("Caução reembolsável da referência do roteiro" in m.value for m in app.markdown))
        self.assertFalse(any("Caixa com caução conhecida" in m.value for m in app.markdown))


if __name__=="__main__":
    unittest.main()
