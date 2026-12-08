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

def card_nodes(app,key):
    # Streamlit's keyed containers have a stable AppTest block key. Inspect
    # exact card subtree rather than matching a price elsewhere in details.
    def walk(node):
        yield node
        for child in getattr(node,"children",{}).values():
            yield from walk(child)
    matches=[node for node in walk(app._tree) if getattr(node,"key",None)==key]
    if len(matches)==1:
        return list(walk(matches[0]))
    # AppTest versions do not all expose Block.key. The cards have unique
    # markdown prefixes, so the fallback is still presentation specific.
    return list(app.markdown)


def cost_card_values(app):
    return [m.value[4:] for m in card_nodes(app,"ux136bc_cost_cards")
            if getattr(m,"type",None)=="markdown" and m.value.startswith("### €")]


def summary_fields(app):
    from tools.benchmark_ux135_comparison import ux136d_cards
    return {base:card["fields"] for base,card in ux136d_cards([m.value for m in app.markdown]).items()}


def summary_card_values(app):
    return [fields["subtotal"] for fields in summary_fields(app).values()
            if fields["subtotal"].startswith("€")]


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
        # Exercise common controls as well as individual housing inputs.
        next(w for w in app.radio if w.key.endswith("_style")).set_value("comfortable").run()
        check()
        next(w for w in app.number_input if w.key.endswith("_dinner")).set_value(72.0).run()
        check()
        next(w for w in app.text_input if w.key.endswith("_grocery_override")).set_value("325").run()
        check()
        from formatting import eur
        # Compare actual rendered cost cards to the canonical DATA47E result,
        # not a removed presentation-only dataframe.
        expected=cost_card_values(app)
        self.assertEqual(len(expected),2)
        raw=deepcopy(app.session_state["data47e_inputs"])
        view("Resumo")
        self.assertTrue(text("O que pesa na decisão"))
        self.assertFalse(any(w.key and w.key.endswith("_colmar_manual") for w in app.text_input))
        self.assertEqual(app.session_state["data47e_inputs"],raw)
        self.assertEqual(summary_card_values(app),expected)
        self.assertTrue(any("Confortável · " in m.value and 'data-field="financial_scope"' in m.value for m in app.markdown))
        view("Logística")
        self.assertTrue(text("ux97-table"))
        self.assertTrue(text("Deslocamentos interurbanos"))
        self.assertTrue(text("Chegada e retorno da Europa"))
        access=next(t.value for t in app.dataframe if "Aeroportos desde Roma" in t.value.columns)
        self.assertEqual(set(access["Cidade-base"]),{"Colmar","Strasbourg"})
        view("Rotina")
        self.assertFalse(text("Chegada e retorno da Europa"))
        self.assertTrue(text("Trabalho remoto e rotina"))
        self.assertFalse(text("ux97-table"))
        view("Custos")
        self.assertEqual(next(w for w in app.text_input if w.key.endswith("_colmar_manual")).value,"1080")
        self.assertEqual(next(w for w in app.text_input if w.key.endswith("_colmar_fees")).value,"75")
        self.assertEqual(next(w for w in app.radio if w.key.endswith("_style")).value,"comfortable")
        self.assertEqual(next(w for w in app.number_input if w.key.endswith("_dinner")).value,72.0)
        self.assertEqual(next(w for w in app.text_input if w.key.endswith("_grocery_override")).value,"325")
        next(w for w in app.text_input if w.key.endswith("_colmar_manual")).set_value("1100").run()
        check()
        self.assertEqual(next(w for w in app.text_input if w.key.endswith("_colmar_fees")).value,"")
        for k,v in original.items():
            self.assertEqual(app.session_state[k],v)
        app.button(key="test_account").click().run()
        check()
        self.assertNotIn("data47e_inputs",app.session_state)

    def test_fin06b_state_and_official_budget_are_not_changed_by_comparison(self):
        from financial_adoption_model import KEY,decisions
        from data_model import load_data
        from route_budget_model import current_itinerary_projection
        from attractions_model import load_attractions
        script=APP.replace('    s["ux36_cloud_dirty"]=False',
            '    s["ux36_cloud_dirty"]=False\n'
            '    from financial_adoption_model import adopt_food\n'
            '    from rec08_economic_comparison_model import housing_window\n'
            '    p=s["advisor_plan"]\n'
            '    adopt_food(s,p,base_id=p["base_city"],window=housing_window(p),scenario_id=p["budget_scenario"],fx=6.3,groceries_eur_day=20,use_budget_dining=True)')
        app=AppTest.from_string(script,default_timeout=120).run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        plan=deepcopy(app.session_state["advisor_plan"])
        saved=deepcopy(app.session_state[KEY])
        state={"rec03a_identity":app.session_state["rec03a_identity"],KEY:saved}
        data=load_data()
        catalog=load_attractions()
        def official(p,records):
            return current_itinerary_projection(data,False,p,catalog=catalog,adoptions=decisions(records,p))
        before=official(plan,state)
        self.assertEqual(before["adoption_status"]["food"]["state"],"adopted")
        app.segmented_control(key="ux135_area").set_value("Custos").run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        next(w for w in app.number_input if w.key.endswith("_dinner")).set_value(75.0).run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        for area in ("Logística","Resumo","Custos"):
            app.segmented_control(key="ux135_area").set_value(area).run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            self.assertEqual(app.session_state[KEY],saved)
            self.assertEqual(app.session_state["advisor_plan"],plan)
        after=official(plan,{"rec03a_identity":app.session_state["rec03a_identity"],KEY:app.session_state[KEY]})
        self.assertEqual(before,after)
        # The same records become incompatible when official scenario changes.
        # Merely viewing a comparison must not mutate or adopt them.
        different=next(b for b in ("colmar","strasbourg","metz") if b!=plan["base_city"])
        changed={**plan,"base_city":different}
        app.session_state["advisor_plan"]=changed
        app.segmented_control(key="ux135_area").set_value("Resumo").run()
        self.assertFalse(app.exception,[x.message for x in app.exception])
        self.assertEqual(app.session_state[KEY],saved)
        self.assertEqual(official(changed,state)["adoption_status"]["food"]["state"],"review")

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


    def test_selection_changes_clear_preview_even_with_one_or_zero_cities(self):
        from rec03b_handoffs import CHOICE,set_comparison_selection,reconcile_comparison_selection
        state={CHOICE:["colmar","strasbourg"],"advisor_plan":{"base_city":"mulhouse"},
               "rec08_hypotheses":{"colmar":{"housing":{"amount":"100"}}}}
        reconcile_comparison_selection(state,state[CHOICE])
        state["data47e_inputs"]={"old":"1080"}
        state["data47e_context"]="old"
        set_comparison_selection(state,["colmar","strasbourg"])
        self.assertIn("data47e_inputs",state)
        set_comparison_selection(state,["colmar"])
        self.assertNotIn("data47e_inputs",state)
        set_comparison_selection(state,[])
        set_comparison_selection(state,["colmar","strasbourg"])
        self.assertNotIn("data47e_context",state)
        self.assertEqual(state["rec08_hypotheses"]["colmar"]["housing"]["amount"],"100")
        self.assertEqual(state["advisor_plan"],{"base_city":"mulhouse"})
        state["data47e_inputs"]={"old":"1080"}
        state[CHOICE]=["colmar"] # restored/external writer
        reconcile_comparison_selection(state,state[CHOICE])
        self.assertNotIn("data47e_inputs",state)

    def test_period_change_invalidates_preview(self):
        from trip_plan_model import new_plan
        from rec08_economic_comparison_model import comparison_basket
        from rec08_economic_comparison_ui import reconcile_scenario_context
        plan=new_plan()
        state={}
        def project(p):
            return {"base_ids":["colmar","strasbourg"],"basket":comparison_basket(["paris"],p)}
        old=reconcile_scenario_context(project(plan),plan,state)
        state["data47e_inputs"]={"old":"1080"}
        changed={**plan,"total_days":plan["total_days"]+1}
        self.assertNotEqual(old,reconcile_scenario_context(project(changed),changed,state))
        self.assertNotIn("data47e_inputs",state)

    def test_economic_failure_keeps_logistics_summary_and_matrix(self):
        from unittest.mock import patch
        with patch("rec08_economic_comparison_ui.project_comparison_economics",side_effect=ValueError("test")):
            app=AppTest.from_string(APP,default_timeout=120).run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            self.assertTrue(any("Comparação econômica indisponível" in m.value for m in app.info))
            self.assertEqual(sum("near" in fields for fields in summary_fields(app).values()),2)
            self.assertFalse(cost_card_values(app))
            self.assertTrue(any("Estimativas indisponíveis. Não há conclusão sobre custos." in m.value for m in app.markdown))
            app.segmented_control(key="ux135_area").set_value("Logística").run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            self.assertTrue(any("ux97-table" in m.value for m in app.markdown))
            self.assertTrue(any("Chegada e retorno da Europa" in m.value for m in app.markdown))
            app.segmented_control(key="ux135_area").set_value("Rotina").run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            self.assertTrue(any("Trabalho remoto e rotina" in m.value for m in app.markdown))

    def test_logistics_failure_preserves_financial_summary(self):
        from unittest.mock import patch
        with patch("practical_trip_comparison_model.project_selected_logistics",side_effect=ValueError("test")):
            app=AppTest.from_string(APP,default_timeout=120).run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            self.assertEqual(len(summary_card_values(app)),2)
            self.assertEqual(sum(fields.get("logistics_state")=="Indicadores logísticos indisponíveis" for fields in summary_fields(app).values()),2)

    def test_invalid_cost_input_preserves_qualified_housing_ranges(self):
        app=AppTest.from_string(APP,default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.segmented_control(key="ux135_area").set_value("Custos").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        before=next(m.value for m in app.markdown if 'class="ux136bc-housing-ranges"' in m.value)
        next(w for w in app.selectbox if w.key.endswith("_colmar")).set_value("__manual__").run()
        next(w for w in app.text_input if w.key.endswith("_colmar_manual")).set_value("invalid").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Resultado indisponível" in w.value for w in app.warning))
        self.assertFalse(cost_card_values(app))
        self.assertEqual(next(m.value for m in app.markdown if 'class="ux136bc-housing-ranges"' in m.value),before)
        app.segmented_control(key="ux135_area").set_value("Resumo").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Prévia financeira inválida" in w.value for w in app.warning))
        self.assertFalse(summary_card_values(app))
        self.assertEqual(sum("sample_count" in fields for fields in summary_fields(app).values()),2)
        self.assertEqual(sum("near" in fields for fields in summary_fields(app).values()),2)
        app.segmented_control(key="ux135_area").set_value("Custos").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(next(w for w in app.text_input if w.key.endswith("_colmar_manual")).value,"invalid")
        next(w for w in app.text_input if w.key.endswith("_colmar_manual")).set_value("1000").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(len(cost_card_values(app)),2)

    def test_logistics_summary_matches_canonical_rows(self):
        from unittest.mock import patch
        from practical_trip_comparison_model import project_selected_logistics
        from practical_trip_comparison_ui import distribution,mandatory_pending
        captured=[]
        def project(*args,**kwargs):
            result=project_selected_logistics(*args,**kwargs)
            captured.append(result)
            return result
        for n in (2,3,5):
            bases=["colmar","strasbourg","mulhouse","lille","metz"][:n]
            script=APP.replace('render_inline_comparison(interests,scope,["colmar","strasbourg"],',
                               'render_inline_comparison(interests,scope,'+repr(bases)+',')
            with patch("practical_trip_comparison_model.project_selected_logistics",side_effect=project):
                app=AppTest.from_string(script,default_timeout=120).run()
                self.assertFalse(app.exception,[x.message for x in app.exception])
                summary=captured[-1]
                for row in summary["rows"]:
                    d=distribution(row)
                    fields=summary_fields(app)[row["base_id"]]
                    self.assertEqual(fields["near"],f'{d["near"]}/{row["coverage"]["nonlocal"]}')
                    self.assertEqual(fields["mandatory"].split(" · retorno ")[-1],str(len(mandatory_pending(row))))
                self.assertEqual(len(summary_card_values(app)),n)
                app.segmented_control(key="ux135_area").set_value("Logística").run()
                self.assertFalse(app.exception,[x.message for x in app.exception])
                self.assertEqual(summary,captured[-1])

    def test_selected_offer_and_summary_for_three_four_five_cities(self):
        from base_research_expanded_model import load_research
        from rec08_economic_comparison_model import project_economics,scenario_housing_options,stay_scenario_summary,compare_stay_scenarios
        from rec08_economic_comparison_ui import _scenario_saved_inputs,_calculate_stay_report
        research=load_research(include_candidates=True)
        for count in (3,4,5):
            with self.subTest(count=count):
                bases=["colmar","strasbourg","mulhouse","lille","metz"][:count]
                projection=project_economics(bases,["paris"],research=research)
                state={}
                key,raw=_scenario_saved_inputs(projection,None,state)
                offer=scenario_housing_options(projection)["colmar"][0]["finance_id"]
                raw[key+"_colmar"]=offer
                key,raw=_scenario_saved_inputs(projection,None,state)
                self.assertEqual(raw[key+"_colmar"],offer)
                result,style=_calculate_stay_report(projection,key,raw)
                expected=compare_stay_scenarios(projection,dinner_eur=60,housing_ids={"colmar":offer})
                self.assertEqual(stay_scenario_summary(result,style),stay_scenario_summary(expected,"balanced"))


    def test_ux135c_reuses_qualified_options_per_rerun(self):
        from unittest.mock import patch
        from rec08_economic_comparison_model import scenario_housing_options,stay_scenario_summary
        with patch("rec08_economic_comparison_model.scenario_housing_options",wraps=scenario_housing_options) as options, \
             patch("rec08_economic_comparison_model.stay_scenario_summary",wraps=stay_scenario_summary) as summaries:
            app=AppTest.from_string(APP,default_timeout=120).run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            self.assertEqual(options.call_count,1)
            self.assertEqual(summaries.call_count,1)
            options.reset_mock()
            summaries.reset_mock()
            app.segmented_control(key="ux135_area").set_value("Custos").run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            self.assertEqual(options.call_count,1)
            self.assertEqual(summaries.call_count,3)
            options.reset_mock()
            summaries.reset_mock()
            app.segmented_control(key="ux135_area").set_value("Resumo").run()
            self.assertFalse(app.exception,[x.message for x in app.exception])
            self.assertEqual(options.call_count,1)
            self.assertEqual(summaries.call_count,1)

    def test_ux135c_full_report_parity_for_local_qualified_options(self):
        from copy import deepcopy
        from base_research_expanded_model import load_research
        from rec08_economic_comparison_model import project_economics,scenario_housing_options,compare_stay_scenarios,_compare_stay_scenarios
        from rec08_economic_comparison_ui import _scenario_saved_inputs,_calculate_stay_report
        research=load_research(include_candidates=True)
        for count in (2,3,5):
            with self.subTest(count=count):
                p=project_economics(["colmar","strasbourg","mulhouse","lille","metz"][:count],["paris"],research=research)
                before=deepcopy(p)
                options=scenario_housing_options(p)
                option_copy=deepcopy(options)
                state={}
                key,raw=_scenario_saved_inputs(p,None,state,options=options)
                raw[key+"_colmar"]=options["colmar"][0]["finance_id"]
                raw[key+"_strasbourg"]="__manual__"
                raw[key+"_strasbourg_manual"]="1200"
                raw[key+"_strasbourg_utility_scope"]="excluded"
                raw[key+"_strasbourg_utilities_internet"]="90"
                actual,style=_calculate_stay_report(p,key,raw,options=options)
                expected=compare_stay_scenarios(p,dinner_eur=60,
                    housing_ids={"colmar":options["colmar"][0]["finance_id"]},
                    housing_monthly={"strasbourg":"1200"},housing_utility_scopes={"strasbourg":"excluded"},
                    extra_entries={"strasbourg":{"utilities_internet":{"basis":"manual_hypothesis","amount":"90"}}})
                self.assertEqual(actual,expected)
                self.assertEqual(options,option_copy)
                self.assertEqual(p,before)
                self.assertEqual(style,"balanced")
                with self.assertRaises(ValueError):
                    _compare_stay_scenarios(p,options,housing_ids={"colmar":"invalid"})
