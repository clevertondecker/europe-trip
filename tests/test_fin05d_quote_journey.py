"""FIN05D first slice: no new adoption engine; public reference handoff."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from rec06_base_research_model import load_rec06
from housing_finance_model import housing_finance_options
from rec08_economic_comparison_model import housing_window
from financial_quote_handoff import (PUBLIC_KINDS, ACTIVE, PENDING, ERROR, request_reference,
    apply_reference_request, active_reference, matching_reference, editor_namespace)
from rec03a_session import sync_identity, clear_recommendation_context
from trip_plan_model import new_plan
from streamlit.testing.v1 import AppTest


def fixture_rows(plan):
    research = load_research(include_candidates=True)
    window = housing_window(plan)
    rows = housing_finance_options(window, research, project_housing_evidence(research=research),
                                   load_rec06(), plan_id=plan["plan_id"])
    return window, rows


def eligible(rows):
    return next(r for r in rows if r["kind"] in PUBLIC_KINDS and r["applicable"]
                and r["amount"] is not None and r["base_id"] == "nancy")


class QuoteHandoffTests(unittest.TestCase):
    def test_valid_reference_preserves_plan_and_clears_old_confirmation(self):
        plan = new_plan(base="strasbourg")
        plan.update(total_days=75, italy_days=15)
        before = deepcopy(plan)
        window, rows = fixture_rows(plan)
        row = eligible(rows)
        state = {"rec03a_identity":"a", "advisor_plan":plan, "unified_flight_extra":500}
        ns = editor_namespace(plan,"a",row["base_id"],window)
        state[ns+"old_apply"] = True
        request_reference(state,plan,row,window)
        self.assertTrue(apply_reference_request(state,plan))
        self.assertNotIn(PENDING,state)
        self.assertNotIn(ns+"old_apply",state)
        self.assertEqual(state["scenario_base_selected"],row["base_id"])
        self.assertEqual(state["ux_days_value"],60)
        self.assertEqual(state["ux64_public_task"],"Simulações")
        self.assertEqual(state["unified_flight_extra"],500)
        ctx = active_reference(state,plan,row["base_id"],window)
        self.assertEqual(matching_reference(ctx,rows,window),row)
        changed = {**row,"amount":row["amount"]+1}
        self.assertIsNone(matching_reference(ctx,[changed],window))
        self.assertIsNone(matching_reference(ctx,[],window))
        self.assertEqual(plan,before)

    def test_window_identity_and_restore_invalidate(self):
        plan = new_plan()
        window, rows = fixture_rows(plan)
        row = eligible(rows)
        state = {"rec03a_identity":"a","advisor_plan":plan}
        request_reference(state,plan,row,window)
        state["rec03a_identity"]="b"
        self.assertFalse(apply_reference_request(state,plan))
        self.assertIn(ERROR,state)
        self.assertNotIn(ACTIVE,state)
        request_reference(state,plan,row,window)
        self.assertTrue(apply_reference_request(state,plan))
        self.assertIsNone(active_reference(state,plan,row["base_id"],{**window,"nights":58}))
        request_reference(state,plan,row,window)
        clear_recommendation_context(state,clear_finance=True)
        self.assertNotIn(PENDING,state)
        request_reference(state,plan,row,window)
        sync_identity(state,"c")
        self.assertNotIn(PENDING,state)

    def test_no_private_or_unpriced_handoff(self):
        plan = new_plan()
        window, rows = fixture_rows(plan)
        row = eligible(rows)
        for changed in ({**row,"kind":"simple"},{**row,"applicable":False},{**row,"amount":None}):
            with self.assertRaises(ValueError):
                request_reference({},plan,changed,window)


class QuoteJourneyAppTest(unittest.TestCase):
    def test_public_navigation_to_editor_and_back(self):
        root = Path(__file__).resolve().parents[1]
        with patch("quote_research_ui._store",return_value=None):
            app = AppTest.from_file(str(root/"app.py"),default_timeout=120).run()
            before = deepcopy(app.session_state["advisor_plan"])
            app.button(key="ux64_sidebar_nav_2").click().run()
            app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
            app.button(key="fin05d_open_quotes").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["ux_section"],"Cotações")
            app.selectbox(key="fin05d_city").set_value("nancy").run()
            window, rows = fixture_rows(before)
            row = eligible(rows)
            app.selectbox(key="fin05d_selected").set_value(row["id"]).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            app.button(key="fin05d_send_reference").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state["ux_section"],"Simulações")
            self.assertEqual(app.selectbox(key="ux94_simulation_city").value,"nancy")
            ns = editor_namespace(before,app.session_state["rec03a_identity"],"nancy",window)
            self.assertEqual(app.selectbox(key=ns+"selected").value,row["id"])
            self.assertFalse(any(c.value for c in app.checkbox if c.key and c.key.startswith(ns)
                                 and c.key.endswith("_apply")))
            app.button(key=ns+"return_quotes").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.selectbox(key="fin05d_selected").value,row["id"])
            self.assertEqual(app.session_state["advisor_plan"],before)


if __name__ == "__main__":
    unittest.main()
