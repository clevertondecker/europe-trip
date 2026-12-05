"""UX135A: actual public comparison sections and ephemeral financial parity."""
import unittest
from copy import deepcopy
from streamlit.testing.v1 import AppTest

APP="""
import streamlit as st
from trip_plan_model import new_plan
from trip01_supplemental_discovery import build_exploration_discovery
from base_research_expanded_model import load_research
from ux502_destination_interests_model import empty_interests,set_interest
from comparison_destinations_model import from_state
from recommendation_scope_model import confirm_scope
from rec03a_session import sync_identity
from base_recommendation_model import recommend_bases
from rec06_base_research_model import current_projection_options
from ux87_inline_base_comparison_ui import render_inline_comparison
s=st.session_state
discovery=build_exploration_discovery()
research=load_research(include_candidates=True)
if "advisor_plan" not in s:
    s["advisor_plan"]=new_plan()
    s["rec03a_identity"]="test"
    s["ux502_interests"]=empty_interests()
    for d in ("paris","colmar","basel"):
        s["ux502_interests"]=set_interest(s["ux502_interests"],d,"interested",discovery)
    s["rec03a_scope"]=confirm_scope(from_state(s,discovery),["paris","colmar","basel"],discovery)
    s["ux36_cloud_dirty"]=False
if st.button("Trocar conta",key="test_account"):
    sync_identity(s,"other")
    st.stop()
interests=from_state(s,discovery)
scope=s["rec03a_scope"]
rec=recommend_bases(interests,scope,discovery=discovery,research=research,projection_options=current_projection_options())
render_inline_comparison(interests,scope,["colmar","strasbourg"],discovery=discovery,research=research,recommendation=rec)
"""

class UX135Tests(unittest.TestCase):
    def test_sections_preserve_manual_inputs_and_plan(self):
        app=AppTest.from_string(APP,default_timeout=120).run()
        def check():
            self.assertFalse(app.exception,[x.message for x in app.exception])
        def view(name):
            app.segmented_control(key="ux135_area").set_value(name).run()
            check()
        def text(part):
            return any(part in m.value for m in app.markdown)
        check()
        self.assertEqual(app.segmented_control(key="ux135_area").value,"Resumo")
        self.assertTrue(text("O que pesa na decisão"))
        self.assertFalse(text("ux97-table"))
        original={k:deepcopy(app.session_state[k]) for k in ("advisor_plan","ux502_interests","rec03a_scope","ux36_cloud_dirty")}
        view("Custos")
        self.assertTrue(text("Comparar o custo da estadia"))
        self.assertFalse(text("Deslocamentos interurbanos · referências"))
        for base,amount in (("colmar","1080"),("strasbourg","1250")):
            next(w for w in app.selectbox if w.key.endswith("_"+base)).set_value("__manual__").run()
            check()
            next(w for w in app.text_input if w.key.endswith("_"+base+"_manual")).set_value(amount).run()
            check()
            next(w for w in app.selectbox if w.key.endswith("_"+base+"_utility_scope")).set_value("excluded").run()
            check()
        next(w for w in app.text_input if w.key.endswith("_colmar_fees")).set_value("75").run()
        check()
        raw=deepcopy(app.session_state["data47e_inputs"])
        view("Resumo")
        self.assertTrue(text("O que pesa na decisão"))
        self.assertFalse(any(w.key and w.key.endswith("_colmar_manual") for w in app.text_input))
        self.assertEqual(app.session_state["data47e_inputs"],raw)
        view("Logística")
        self.assertTrue(text("ux97-table"))
        self.assertTrue(text("Deslocamentos interurbanos"))
        view("Rotina")
        self.assertTrue(text("Trabalho remoto e rotina"))
        self.assertFalse(text("ux97-table"))
        view("Custos")
        self.assertEqual(next(w for w in app.text_input if w.key.endswith("_colmar_manual")).value,"1080")
        self.assertEqual(next(w for w in app.text_input if w.key.endswith("_colmar_fees")).value,"75")
        next(w for w in app.text_input if w.key.endswith("_colmar_manual")).set_value("1100").run()
        check()
        self.assertEqual(next(w for w in app.text_input if w.key.endswith("_colmar_fees")).value,"")
        for k,v in original.items():
            self.assertEqual(app.session_state[k],v)
        app.button(key="test_account").click().run()
        check()
        self.assertNotIn("data47e_inputs",app.session_state)

    def test_default_preview_matches_existing_model(self):
        from base_research_expanded_model import load_research
        from rec08_economic_comparison_model import project_economics,compare_stay_scenarios,stay_scenario_summary
        from rec08_economic_comparison_ui import _scenario_saved_inputs,_calculate_stay_report
        p=project_economics(["colmar","strasbourg"],["paris"],research=load_research(include_candidates=True))
        state={}
        key,raw=_scenario_saved_inputs(p,None,state)
        report,style=_calculate_stay_report(p,key,raw)
        self.assertEqual(stay_scenario_summary(report,style),stay_scenario_summary(compare_stay_scenarios(p,dinner_eur=60),"balanced"))
        raw[key+"_colmar"]="__manual__"
        raw[key+"_colmar_manual"]="1080"
        raw[key+"_colmar_utility_scope"]="excluded"
        report,style=_calculate_stay_report(p,key,raw)
        expected=compare_stay_scenarios(p,dinner_eur=60,housing_monthly={"colmar":"1080"},housing_utility_scopes={"colmar":"excluded"})
        self.assertEqual(stay_scenario_summary(report,style),stay_scenario_summary(expected,"balanced"))


    def test_context_change_discards_inputs_even_without_editor(self):
        from trip_plan_model import new_plan
        from rec08_economic_comparison_model import comparison_basket
        from rec08_economic_comparison_ui import reconcile_scenario_context
        plan=new_plan()
        p={"base_ids":["colmar","strasbourg"],"basket":comparison_basket(["paris"],plan)}
        state={"rec03a_identity":"one"}
        key=reconcile_scenario_context(p,plan,state)
        state["data47e_inputs"]={key+"_colmar_manual":"1080"}
        self.assertEqual(reconcile_scenario_context(p,plan,state),key)
        self.assertIn("data47e_inputs",state)
        changed={**p,"base_ids":["colmar","strasbourg","lille"]}
        self.assertNotEqual(reconcile_scenario_context(changed,plan,state),key)
        self.assertNotIn("data47e_inputs",state)
        self.assertEqual(reconcile_scenario_context(p,plan,state),key)
        self.assertNotIn("data47e_inputs",state)

    def test_invalid_input_does_not_produce_stale_preview(self):
        from base_research_expanded_model import load_research
        from rec08_economic_comparison_model import project_economics
        from rec08_economic_comparison_ui import _scenario_saved_inputs,_calculate_stay_report
        p=project_economics(["colmar","strasbourg"],["paris"],research=load_research(include_candidates=True))
        key,raw=_scenario_saved_inputs(p,None,{})
        raw[key+"_colmar"]="__manual__"
        raw[key+"_colmar_manual"]="invalid"
        with self.assertRaises(ValueError):
            _calculate_stay_report(p,key,raw)
