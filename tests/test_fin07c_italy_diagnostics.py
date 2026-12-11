"""Regression of missing Italian proposal, cross-screen diagnosis and safe recovery."""
import unittest
from copy import deepcopy
from decimal import Decimal
from unittest.mock import patch

from data_model import load_data
from trip_plan_model import new_plan
from italy_financial_projection import researched_italy_estimate
from italy_financial_status import italy_status,open_italy_plan
from route_budget_model import grounded_itinerary_projection
from financial_dashboard_model import dashboard_projection
from tests.test_fin07a_italy_projection import plan_for
from unified_budget import normalize_italy_estimate


class ItalyDiagnosticsTests(unittest.TestCase):
    def test_missing_proposal_preserves_historical_once_and_explains(self):
        plan=new_plan(base="metz")
        before=deepcopy(plan)
        report=grounded_itinerary_projection(load_data(),False,plan)
        status=italy_status(report)
        self.assertTrue(report["italy_historical_fallback"])
        self.assertEqual(status["code"],"missing_proposal")
        self.assertTrue(status["can_open_plan"])
        self.assertEqual(status["amount_brl"],report["italy_reference_brl"])
        self.assertEqual(report["italy_contingency_brl"],Decimal(0))
        self.assertIn("já está no subtotal",status["detail"])
        self.assertEqual(sum(r["key"]=="italy_historical_fallback" for r in report["rows"]),1)
        self.assertEqual(dashboard_projection(report)["priorities"][0]["title"],status["title"])
        self.assertEqual(plan,before)

    def test_blocked_noncompatible_never_pretends_to_have_amount(self):
        plan=plan_for()
        plan["italy_days"]=12
        report=grounded_itinerary_projection(load_data(),False,plan)
        status=italy_status(report)
        self.assertEqual(status["code"],"distribution_mismatch")
        self.assertFalse(report["italy_historical_fallback"])
        self.assertIsNone(status["amount_brl"])
        self.assertIn("não representa esse custo",status["detail"])
        self.assertEqual(report["italy_contingency_brl"],0)

    def test_calendar_and_catalog_blockers(self):
        plan=plan_for()
        plan["flexible_visits"]=[{"destination_id":"italy_rome","stage":"Itália","attractions":[],
                                 "period":"Durante Roma","exact_date":"2027-09-16"}]
        estimate=researched_italy_estimate(plan,6.3)
        self.assertEqual(estimate["blocker"]["code"],"calendar_conflict")
        self.assertIn("data fora da estadia em Roma",estimate["blocker"]["detail"])
        plan=plan_for()
        with patch("italy_financial_projection.load_italy_housing",side_effect=ValueError("invalid fixture")):
            estimate=researched_italy_estimate(plan,6.3)
        self.assertEqual(estimate["blocker"]["code"],"catalog_unavailable")
        self.assertEqual(normalize_italy_estimate(estimate),estimate)
        bad=deepcopy(estimate)
        bad["blocker"]["detail"]="Unrelated message"
        with self.assertRaises(ValueError):
            normalize_italy_estimate(bad)

    def test_compatible_proposal_uses_fin07b_and_navigation_never_edits(self):
        plan=plan_for()
        before=deepcopy(plan)
        report=grounded_itinerary_projection(load_data(),False,plan)
        status=italy_status(report)
        self.assertFalse(status["blocked"])
        self.assertFalse(report["italy_historical_fallback"])
        self.assertGreater(report["italy_contingency_brl"],0)
        self.assertEqual(status["amount_brl"],report["italy_contingency_base_brl"]+report["italy_contingency_brl"])
        state={"advisor_plan":plan,"fin05c_distribution_draft":{"keep":True},"ux125b_focused_guide":"Explorar atrações"}
        open_italy_plan(state)
        self.assertEqual(state["itinerary_section"],"Itália")
        self.assertEqual(state["advisor_plan"],before)
        self.assertEqual(state["fin05c_distribution_draft"],{"keep":True})

    def test_shared_streamlit_status_blocked_and_ready(self):
        from streamlit.testing.v1 import AppTest
        source="""
import streamlit as st
from italy_financial_status_ui import render_italy_projection_status
for name in ("dashboard","simulation","quotes"):
    render_italy_projection_status(st.session_state["report"],key=name,
        show_amount=name!="dashboard",show_action=name!="dashboard",show_components=name=="quotes")
"""
        plan=new_plan(base="metz")
        report=grounded_itinerary_projection(load_data(),False,plan)
        app=AppTest.from_string(source,default_timeout=120)
        app.session_state["report"]=report
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(sum("Ainda não há proposta italiana adotada" in w.value for w in app.warning),3)
        self.assertEqual(len([b for b in app.button if b.key in ("simulation_plan","quotes_plan")]),2)
        ready=grounded_itinerary_projection(load_data(),False,plan_for())
        app.session_state["report"]=ready
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(any("bloqueado" in w.value for w in app.warning))
        self.assertEqual(sum("Margem de segurança de 20%" in c.value for c in app.caption),2)
        self.assertTrue(any("Valor considerado" in d.value.columns for d in app.dataframe))

    def test_dashboard_and_simulation_actual_consumers(self):
        from streamlit.testing.v1 import AppTest
        source="""
import streamlit as st
from data_model import load_data
from route_budget_ui import render_route_budget
from budget_sections_ui import render_budget_summary
p=st.session_state["plan"]
if st.session_state["mode"]=="dashboard":
    render_budget_summary(load_data(),p,False)
else:
    render_route_budget(load_data(),False,p,context="simulation",grounded=True,summary_in_comparison=True)
"""
        plan=new_plan(base="metz")
        for mode in ("dashboard","simulation"):
            with self.subTest(mode=mode):
                app=AppTest.from_string(source,default_timeout=120)
                app.session_state["plan"]=deepcopy(plan)
                app.session_state["mode"]=mode
                app.run()
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertTrue(any("Ainda não há proposta italiana adotada" in w.value for w in app.warning))
                key="fin06b1_card_italy" if mode=="dashboard" else "fin07c_simulation_plan"
                app.button(key=key).click().run()
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertEqual(app.session_state["itinerary_section"],"Itália")
                self.assertEqual(app.session_state["plan"],plan)

    def test_quotes_actual_consumer(self):
        from streamlit.testing.v1 import AppTest
        source="""
import streamlit as st
from unittest.mock import patch
from data_model import load_data
from financial_quotes_ui import render_financial_quotes
with patch("financial_quotes_ui.private_quote_collection",return_value=(None,[])), patch("financial_quotes_ui.render_quotes_details"), patch("financial_quotes_ui._render_housing"):
    render_financial_quotes(load_data(),st.session_state["plan"],False)
"""
        app=AppTest.from_string(source,default_timeout=120)
        app.session_state["plan"]=new_plan(base="metz")
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any(t.label=="Lua de mel · referências" for t in app.tabs))
        self.assertTrue(any("Ainda não há proposta italiana adotada" in w.value for w in app.warning))
        app.session_state["plan"]=plan_for()
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Margem de segurança de 20%" in c.value for c in app.caption))
