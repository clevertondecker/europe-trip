"""FIN05D first slice: no new adoption engine; public reference handoff."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import unittest
from unittest.mock import patch

from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from rec06_base_research_model import load_rec06
from housing_finance_model import housing_finance_options
from rec08_economic_comparison_model import housing_window
from financial_quote_handoff import (PUBLIC_KINDS, ACTIVE, PENDING, ERROR, request_reference,
    apply_reference_request, active_reference, matching_reference, editor_namespace,
    remember_simulation, restore_simulation, window_for_days, load_housing_references, SIM_DRAFT,
    switch_editor_reference, private_allowed)
from rec03a_session import sync_identity, clear_recommendation_context
from trip_plan_model import new_plan
from quote_research_model import new_quote, empty_collection, upsert_quote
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
        from financial_review_handoff import STAGE_WIDGET, remember_review_stage, restore_review_stage
        self.assertEqual(state[STAGE_WIDGET],"Temporada europeia")
        state[STAGE_WIDGET]="Itália"
        remember_review_stage(state)
        self.assertFalse(apply_reference_request(state,plan))
        self.assertEqual(restore_review_stage(state),"Itália")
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

    def test_preserve_general_and_reset_incompatible_local_inputs(self):
        plan = new_plan()
        state = {"rec03a_identity":"a","advisor_plan":plan,"ux_mode_value":"Simulação",
                 "scenario_base_selected":"colmar","ux_days_value":50,
                 "unified_rent_extra":500,"unified_transit_extra":300,
                 "unified_tour_extra":250,"rec04_deposit_colmar":1200,
                 "fin01_reserve_override":True,"fin01_reserve":6500,
                 "fin01_fx_override":True,"unified_fx":6.8}
        remember_simulation(state,plan,"colmar",50,True)
        window = window_for_days(plan,55)
        _,rows = load_housing_references(window,plan["plan_id"])
        row = eligible(rows)
        request_reference(state,plan,row,window)
        self.assertTrue(apply_reference_request(state,plan))
        self.assertEqual(state["ux_days_value"],55)
        for key in ("unified_rent_extra","unified_transit_extra","unified_tour_extra","rec04_deposit_colmar"):
            self.assertNotIn(key,state)
        self.assertEqual(state["fin01_reserve"],6500)
        self.assertEqual(state["unified_fx"],6.8)
        state.pop("unified_fx")
        restore_simulation(state,plan)
        self.assertEqual(state["unified_fx"],6.8)
        self.assertEqual(state[SIM_DRAFT]["days"],55)
        ctx=state[ACTIVE]
        ctx["draft"]={"confirmed":True}
        request_reference(state,plan,row,window)
        self.assertTrue(apply_reference_request(state,plan))
        self.assertEqual(state[ACTIVE]["draft"],{"confirmed":True})
        changed={**row,"amount":row["amount"]+1}
        request_reference(state,plan,changed,window)
        self.assertTrue(apply_reference_request(state,plan))
        self.assertEqual(state[ACTIVE]["draft"],{})
        self.assertIsNone(active_reference(state,{**plan,"plan_id":"other"},row["base_id"],window))

    def test_direct_city_and_duration_changes_revoke_old_approval(self):
        plan=new_plan()
        state={"rec03a_identity":"a","ux_mode_value":"Simulação",
               "scenario_base_selected":"nancy","ux_days_value":60,
               "unified_rent_extra":2000,"unified_transit_extra":250,
               "fin01_months_enabled_nancy_60":True,"fin01_months_nancy_60":3,
               "rec04_deposit_nancy":1200,"unified_fx":7.0}
        window=window_for_days(plan,60)
        _,rows=load_housing_references(window,plan["plan_id"])
        row=eligible(rows)
        request_reference(state,plan,row,window)
        apply_reference_request(state,plan)
        ns=editor_namespace(plan,"a","nancy",window)
        state[ns+"old_apply"]=True
        remember_simulation(state,plan,"nancy",60,True)
        state["scenario_base_selected"]="colmar"
        self.assertTrue(restore_simulation(state,plan))
        for k in ("unified_rent_extra","unified_transit_extra","rec04_deposit_nancy",
                  "fin01_months_nancy_60",ns+"old_apply",ACTIVE):
            self.assertNotIn(k,state)
        self.assertEqual(state["unified_fx"],7.0)
        state["scenario_base_selected"]="nancy"
        self.assertTrue(restore_simulation(state,plan))
        self.assertNotIn(ns+"old_apply",state)
        state["unified_rent_extra"]=500
        remember_simulation(state,plan,"nancy",60,True)
        state["ux_days_value"]=55
        self.assertTrue(restore_simulation(state,plan))
        self.assertNotIn("unified_rent_extra",state)

    def test_switch_editor_keeps_context_but_not_confirmation(self):
        plan=new_plan()
        window,rows=fixture_rows(plan)
        row=eligible(rows)
        state={"rec03a_identity":"a"}
        request_reference(state,plan,row,window)
        apply_reference_request(state,plan)
        ctx=state[ACTIVE]
        ctx["draft"]={"previous_apply":True}
        other={**row,"id":"another-reference"}
        result=switch_editor_reference(state,ctx,other,window,{"selector":other["id"]})
        self.assertEqual(result["id"],other["id"])
        self.assertEqual(result["draft"],{"selector":other["id"]})
        self.assertEqual(matching_reference(result,[other],window),other)
        result=switch_editor_reference(state,result,None,window,{"selector":None})
        self.assertIsNone(result["id"])
        self.assertIsNotNone(active_reference(state,plan,row["base_id"],window))
        self.assertIsNone(matching_reference(result,rows,window))

    def test_private_reference_scoped_to_loaded_collection_and_plan(self):
        plan = new_plan()
        window = housing_window(plan)
        quote = new_quote(plan["plan_id"],"Apto privado","housing","2800","EUR","stay",
                          city_id=plan["base_city"],travelers=2,
                          start_date=window["checkin"],end_date=window["checkout"],
                          researched_at="2026-11-16")
        collection=upsert_quote(empty_collection(),quote)
        _,rows=load_housing_references(window,plan["plan_id"],simple=collection["quotes"])
        row=next(r for r in rows if r["kind"]=="simple")
        state={"rec03a_identity":"a","advisor_plan":plan}
        with self.assertRaises(ValueError):
            request_reference(state,plan,row,window)
        state.update(ux38_context=("a","private-key"),ux38_quotes=collection)
        request_reference(state,plan,row,window)
        self.assertTrue(apply_reference_request(state,plan))
        ctx=active_reference(state,plan,row["base_id"],window)
        self.assertEqual(matching_reference(ctx,rows,window),row)
        state["ux38_refresh_failed"]=True
        self.assertFalse(private_allowed(state,plan,"simple"))
        self.assertIsNone(active_reference(state,plan,row["base_id"],window))
        with self.assertRaises(ValueError):
            request_reference(state,plan,row,window)
        state.pop("ux38_refresh_failed")
        self.assertTrue(private_allowed(state,plan,"simple"))
        request_reference(state,plan,row,window)
        self.assertTrue(apply_reference_request(state,plan))
        state["ux38_context"]=("b","private-key")
        self.assertIsNone(active_reference(state,plan,row["base_id"],window))
        _,other=load_housing_references(window,"another-plan",simple=collection["quotes"])
        self.assertFalse(any(r["kind"]=="simple" for r in other))

    def test_no_private_or_unpriced_handoff(self):
        plan = new_plan()
        window, rows = fixture_rows(plan)
        row = eligible(rows)
        for changed in ({**row,"kind":"simple"},{**row,"applicable":False},{**row,"amount":None}):
            with self.assertRaises(ValueError):
                request_reference({},plan,changed,window)


class QuoteJourneyAppTest(unittest.TestCase):
    def test_duplicate_quote_names_keep_distinct_reference_labels_across_filters(self):
        source = """
import streamlit as st
from data_model import load_data
from trip_plan_model import new_plan
from financial_quotes_ui import _render_housing
plan = new_plan(base="nancy")
_render_housing(load_data(),plan,False,None)
"""
        plan = new_plan(base="nancy")
        _, rows = fixture_rows(plan)
        row = eligible(rows)
        # Synthetic observations of one property: same name and kind, distinct records.
        first = {**row,"id":"test:a","name":"Mesmo imóvel","property_key":"same-property",
                 "source_url":"https://example.com/a","amount":None,"applicable":False}
        second = {**row,"id":"test:b","name":"Mesmo imóvel","property_key":"same-property",
                  "source_url":"https://example.com/b"}
        third = {**row,"id":"test:c","name":"Mesmo imóvel","property_key":"same-property",
                 "source_url":"https://example.com/c","amount":row["amount"]+10}
        with patch("financial_quotes_ui.load_housing_references",return_value=(
                {"cities":[{"id":"nancy","name":"Nancy"}]},[third,first,second])):
            app = AppTest.from_string(source,default_timeout=120).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            # Identify the tables by their contracts, not by render order.
            prices = next(frame.value for frame in app.dataframe
                          if {"Referência", "Preço original", "Valor conhecido"} <= set(frame.value.columns))
            sources = next(frame.value for frame in app.dataframe
                           if {"Referência", "Fonte", "Identidade"} <= set(frame.value.columns))
            cards = next(m.value for m in app.markdown if 'class="ux137f-quote-list"' in m.value)
            self.assertEqual(cards.count('class="ux137f-quote-card"'),1)
            self.assertIn("Mesmo imóvel",cards)
            for label in prices["Referência"]:
                self.assertIn(label+" · ",cards)
            self.assertEqual(len(set(prices["Referência"])),3)
            self.assertEqual(list(prices["Referência"]),list(sources["Referência"]))
            refs = dict(zip(sources["Fonte"],sources["Referência"]))
            app.selectbox(key="fin05d_selected").set_value("test:c").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any(m.value=="**"+refs["https://example.com/c"]+" · Mesmo imóvel**" for m in app.markdown))
            self.assertTrue(any(option.startswith(refs["https://example.com/c"]+" · ") for option in app.selectbox(key="fin05d_selected").options))
            selected=prices.loc[prices["Referência"]==refs["https://example.com/c"]].iloc[0]
            self.assertTrue(any(c.value.startswith("Janela: ") and "noites." in c.value for c in app.caption))
            self.assertTrue(any(t.value=="Preço original: "+selected["Preço original"] for t in app.text))
            self.assertTrue(any(c.value==selected["Compatibilidade"]+" · "+selected["Escopo"] for c in app.caption))
            self.assertTrue(any(m.value==selected["Valor conhecido"] for m in app.metric))
            app.radio(key="fin05d_filter").set_value("Com preço").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            # Identify the tables by their contracts, not by render order.
            prices = next(frame.value for frame in app.dataframe
                          if {"Referência", "Preço original", "Valor conhecido"} <= set(frame.value.columns))
            sources = next(frame.value for frame in app.dataframe
                           if {"Referência", "Fonte", "Identidade"} <= set(frame.value.columns))
            cards = next(m.value for m in app.markdown if 'class="ux137f-quote-list"' in m.value)
            self.assertEqual(cards.count('class="ux137f-quote-card"'),1)
            self.assertIn("Mesmo imóvel",cards)
            for label in prices["Referência"]:
                self.assertIn(label+" · ",cards)
            self.assertEqual(dict(zip(sources["Fonte"],sources["Referência"])),
                             {url:ref for url,ref in refs.items() if url!="https://example.com/a"})
            self.assertEqual(list(prices["Referência"]),list(sources["Referência"]))
            self.assertEqual(app.selectbox(key="fin05d_selected").value,"test:c")

    def test_housing_summary_consumes_canonical_net_and_sources_do_not_restore(self):
        from data_model import load_data,money_brl
        from route_budget_model import grounded_itinerary_projection
        from financial_quote_handoff import housing_snapshot
        plan=new_plan(base="colmar")
        expected=housing_snapshot(grounded_itinerary_projection(load_data(),False,plan))
        self.assertIsNotNone(expected)
        source="""
import streamlit as st
from data_model import load_data
from financial_quotes_ui import _render_housing
_render_housing(load_data(),st.session_state["test_plan"],False,None)
"""
        with patch("housing_assisted_ui.recover_session_market") as restore, \
                patch("financial_quotes_ui.load_housing_references",
                      return_value=({"cities":[{"id":"colmar","name":"Colmar"},{"id":"selestat","name":"Sélestat"}]},[])):
            app=AppTest.from_string(source,default_timeout=120)
            app.session_state["test_plan"]=deepcopy(plan)
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(next(m.value for m in app.metric if m.label=="Moradia · valor líquido"),
                             money_brl(expected["net_brl"]))
            self.assertTrue(app.checkbox(key="fin05d_market").value)
            self.assertTrue(app.checkbox(key="fin05d_simple").value)
            app.checkbox(key="fin05d_market").uncheck().run()
            app.checkbox(key="fin05d_market").check().run()
            app.selectbox(key="fin05d_city").set_value("selestat").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Consultar não altera o roteiro" in c.value for c in app.caption))
            self.assertEqual(app.session_state["test_plan"],plan)
            restore.assert_not_called()

    def test_market_recovery_ui_distinguishes_unavailable_unauthorized_and_empty(self):
        from unittest.mock import Mock
        from private_continuity_store import StorageUnavailable
        plan=new_plan(base="colmar")
        source="""
import streamlit as st
from data_model import load_data
from financial_quotes_ui import _render_housing
_render_housing(load_data(),st.session_state["test_plan"],False,None)
"""
        remote=Mock()
        remote.load.side_effect=[StorageUnavailable("offline"),None]
        with patch("housing_assisted_ui._store",side_effect=[None,remote,remote]) as store, \
                patch("housing_assisted_ui._invalidate_adopted") as invalidate, \
                patch("financial_quotes_ui.load_housing_references",return_value=({"cities":[{"id":"colmar","name":"Colmar"}]},[])):
            app=AppTest.from_string(source,default_timeout=120)
            app.session_state["test_plan"]=deepcopy(plan)
            app.session_state["rec03a_identity"]="owner:test"
            app.run()
            store.assert_not_called()
            self.assertEqual(app.button(key="ux150_restore_market").label,"Recuperar minhas pesquisas de hospedagem")
            app.button(key="ux150_restore_market").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Armazenamento privado indisponível" in c.value for c in app.info))
            self.assertEqual(app.button(key="ux150_restore_market").label,"Tentar recuperar novamente")
            app.button(key="ux150_restore_market").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Não foi possível recuperar" in c.value for c in app.warning))
            self.assertFalse(any("nenhuma pesquisa cadastrada" in c.value for c in app.info))
            app.button(key="ux150_restore_market").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("nenhuma pesquisa cadastrada" in c.value for c in app.info))
            self.assertFalse(any(w.key=="ux150_restore_market" for w in app.button))
            self.assertEqual(remote.load.call_count,2)
            self.assertEqual(store.call_count,3)
            invalidate.assert_not_called()
            remote.save.assert_not_called()
            self.assertEqual(app.session_state["test_plan"],plan)

    def test_housing_origin_is_derived_from_ledger_without_changing_value(self):
        from financial_quotes_ui import _housing_rent_origin
        for row,expected in (
            ({"decision_origin":"historical","evidence_kind":"provision"},"Provisão histórica"),
            ({"decision_origin":"automatic","evidence_kind":"estimate"},"referências de mercado"),
            ({"decision_origin":"automatic","evidence_kind":"provision"},"Provisão de planejamento"),
            ({"origin":"Hipótese manual"},"Hipótese manual"),
            ({"origin":"Cotação simples informada adotada"},"adotada"),
            ({}, "não discriminada"),
        ):
            housing={"rent":100,"net_brl":120,"rows":{"rent":row}}
            before=deepcopy(housing)
            self.assertIn(expected,_housing_rent_origin(housing))
            self.assertEqual(housing,before)
        self.assertIn("adotada",_housing_rent_origin({"rent":100},adopted=True))
        self.assertIn("não discriminada",_housing_rent_origin({"rent":100}))

    def test_unresearched_city_remains_explicit_and_no_handoff(self):
        source = """
import streamlit as st
from data_model import load_data
from trip_plan_model import new_plan
from financial_quotes_ui import _render_housing
if "test_plan" not in st.session_state:
    st.session_state["test_plan"] = new_plan(base="strasbourg")
    st.session_state["fin05c_quotes_intent"] = "official"
_render_housing(load_data(), st.session_state["test_plan"], False, None)
"""
        with patch("financial_quotes_ui.load_housing_references",
                   return_value=({"cities":[{"id":"nancy","name":"Nancy"}]},[])):
            app = AppTest.from_string(source,default_timeout=120).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.selectbox(key="fin05d_city").value,"strasbourg")
            self.assertTrue(any("Não há referências cadastradas para esta cidade" in m.value for m in app.info))
            self.assertFalse(any(b.key=="fin05d_send_reference" for b in app.button))
            before = deepcopy(app.session_state["test_plan"])
            app.selectbox(key="fin05d_city").set_value("nancy").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Não há referências para estes filtros" in m.value for m in app.info))
            self.assertEqual(app.session_state["test_plan"],before)

    def test_alternative_housing_metric_survives_official_projection_error(self):
        source = """
import streamlit as st
from data_model import load_data
from trip_plan_model import new_plan
from financial_quote_handoff import remember_simulation
from financial_quotes_ui import _render_housing
plan = new_plan(base="strasbourg")
if "test_init" not in st.session_state:
    st.session_state["test_init"] = True
    st.session_state["ux_mode_value"] = "Simulação"
    st.session_state["fin05c_quotes_intent"] = "alternative"
    remember_simulation(st.session_state,plan,"colmar",55,True,housing={"rent":12345})
_render_housing(load_data(), plan, False, None)
"""
        with patch("financial_quotes_ui.grounded_itinerary_projection",side_effect=ValueError("teste")), \
             patch("financial_quotes_ui.load_housing_references",return_value=({"cities":[]},[])):
            app = AppTest.from_string(source,default_timeout=120).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.radio(key="fin05d_context").value,"Alternativa simulada")
            self.assertTrue(any(m.label=="Aluguel considerado na alternativa" for m in app.metric))
            self.assertTrue(any("Provisão atual indisponível" in m.value for m in app.caption))

    def test_ux140_italy_quote_roundtrip_keeps_compatible_inputs_and_ledger(self):
        from tests.nav_helpers import open_public
        from tests.test_fin07a_consumer_projection import fixture
        from financial_review_handoff import STAGE_WIDGET
        root = Path(__file__).resolve().parents[1]
        plan=fixture()
        with patch("continuity_ui._private_store",return_value=None), patch("quote_research_ui._store",return_value=None):
            app=AppTest.from_file(str(root/"app.py"),default_timeout=120).run()
            app.session_state["advisor_plan"]=deepcopy(plan)
            open_public(app,"Orçamento","Visão financeira")
            def clean():
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertEqual(app.session_state["advisor_plan"],plan)
            def ledger():
                return next(t.value.copy(deep=True) for t in app.dataframe
                            if list(t.value.columns)==["Categoria","Valor considerado","Origem"])
            def food_field():
                return next(w for w in app.number_input if w.key and w.key.startswith("fin03b_")
                            and w.key.endswith("_food_couple_per_day"))
            def stage(label):
                self.assertEqual(app.session_state[STAGE_WIDGET],label)
            app.button(key="fin06b1_card_italy").click().run()
            clean()
            stage("Itália")
            app.slider(key="fin05c_italy_days").set_value(15).run()
            clean()
            stage("Itália")
            food_field().set_value(75.).run()
            clean()
            before=ledger()
            app.session_state[STAGE_WIDGET]="Geral"
            app.run()
            clean()
            stage("Geral")
            self.assertTrue(before.equals(ledger()))
            app.session_state[STAGE_WIDGET]="Itália"
            app.run()
            clean()
            self.assertEqual(food_field().value,75.)
            app.button(key="fin05c_open_quotes").click().run()
            clean()
            self.assertEqual(app.radio(key="fin05d_context").value,"Alternativa simulada")
            app.selectbox(key="fin05d_city_alternative").set_value("nancy").run()
            days=plan["total_days"]-plan["italy_days"]
            window=window_for_days(plan,days,15)
            _,rows=load_housing_references(window,plan["plan_id"])
            row=eligible(rows)
            app.selectbox(key="fin05d_selected_alternative").set_value(row["id"]).run()
            app.button(key="fin05d_send_reference").click().run()
            clean()
            stage("Temporada europeia")
            self.assertEqual(app.slider(key="fin05c_italy_days").value,15)
            self.assertEqual(food_field().value,75.)
            after_handoff=ledger()
            app.session_state[STAGE_WIDGET]="Itália"
            app.run()
            clean()
            stage("Itália")
            self.assertEqual(food_field().value,75.)
            self.assertTrue(after_handoff.equals(ledger()))
            app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
            app.button(key="fin06b1_card_food").click().run()
            clean()
            stage("Itália")
            app.button(key="fin06b1_cancel_review").click().run()
            clean()
            self.assertEqual(food_field().value,75.)
            self.assertTrue(after_handoff.equals(ledger()))
            app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
            app.button(key="fin06b1_card_food").click().run()
            app.button(key="fin06b1_confirm_review").click().run()
            clean()
            stage("Temporada europeia")
            app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
            app.button(key="fin06b1_card_flight").click().run()
            app.button(key="fin06b1_confirm_review").click().run()
            clean()
            stage("Geral")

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
            def subtotal():
                value=next(m.value for m in app.metric if m.label=="Subtotal das despesas consideradas")
                return Decimal(value.replace("R$","").replace(".","").replace(",",".").strip())
            prior=subtotal()
            acknowledgements=[c for c in app.checkbox if c.key and c.key.startswith(ns) and c.key.endswith("_scope_ack")]
            if acknowledgements:
                acknowledgements[0].check().run()
            utilities=[c for c in app.checkbox if c.key and c.key.startswith(ns) and c.key.endswith("utilities_total_enabled")]
            if utilities:
                key=utilities[0].key
                utilities[0].check().run()
                app.number_input(key=key.removesuffix("_enabled")).set_value(100.).run()
            preview=next(m.value for m in app.markdown if m.value.startswith("Diferença das parcelas consideradas:"))
            expected=Decimal(preview.split("R$")[1].replace(".","").replace(",",".").strip())
            apply=next(c for c in app.checkbox if c.key and c.key.startswith(ns) and c.key.endswith("_apply"))
            apply.check().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            adopted=subtotal()
            self.assertEqual(sum(m.label=="Subtotal das despesas consideradas" for m in app.metric),1)
            self.assertEqual(sum(m.label.startswith("Subtotal parcial ·") for m in app.metric),1)
            self.assertLessEqual(abs(adopted-prior-expected),Decimal(".01"))
            self.assertTrue(any("Prioridades da alternativa simulada" in m.value for m in app.markdown))
            self.assertFalse(any(m.value == "**Validar a moradia**" for m in app.markdown))
            app.button(key=ns+"return_quotes").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.selectbox(key="fin05d_selected").value,row["id"])
            app.button(key="fin05d_resume_simulation").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.selectbox(key=ns+"selected").value,row["id"])
            self.assertEqual(subtotal(),adopted)
            confirmed=next(c for c in app.checkbox if c.key and c.key.startswith(ns) and c.key.endswith("_apply"))
            self.assertTrue(confirmed.value)
            confirmed.uncheck().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(subtotal(),prior)
            app.number_input(key="unified_rent_extra").set_value(2000).run()
            app.selectbox(key="ux94_simulation_city").set_value("colmar").run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.number_input(key="unified_rent_extra").value,0)
            app.number_input(key="unified_transit_extra").set_value(250).run()
            app.slider(key="unified_stay").set_value(55).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.number_input(key="unified_transit_extra").value,0)
            self.assertEqual(app.session_state["advisor_plan"],before)
            # Real app: change Italy dates, then round-trip the quote screen.
            days = 12 if before["italy_days"] != 12 else 13
            app.slider(key="fin05c_italy_days").set_value(days).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state[SIM_DRAFT]["italy_days"],days)
            self.assertNotIn(ACTIVE,app.session_state)
            app.button(key="fin05c_open_quotes").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.radio(key="fin05d_context").value,"Alternativa simulada")
            self.assertEqual(app.selectbox(key="fin05d_city_alternative").value,"colmar")
            window = window_for_days(before,55,days)
            self.assertTrue(any(window["checkin"] in c.value and window["checkout"] in c.value
                                for c in app.caption))
            app.button(key="fin05d_resume_simulation").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.slider(key="fin05c_italy_days").value,days)
            # Fill the actual FIN03B editor for the alternative, explicitly adopt,
            # then change dates and make sure old approval cannot return.
            def italy_approvals():
                return [c for c in app.checkbox if c.key and c.key.startswith("fin03b_apply_")]
            for widget in app.number_input:
                if widget.key and widget.key.startswith("fin03b_") and widget.key.endswith(
                        ("_rome_hotel_night", "_coast_hotel_night", "_naples_hotel_night",
                         "_food_couple_per_day", "_extra_local_transport", "_additional_admissions",
                         "_remaining_allowance")):
                    widget.set_value(100.)
            for widget in app.radio:
                if widget.key and widget.key.startswith("fin03b_") and "_airport_" in widget.key:
                    widget.set_value("italy")
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(len(italy_approvals()),1)
            italy_approvals()[0].check().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Hipótese italiana adotada" in x.value for x in app.info))
            self.assertTrue(any(m.value.startswith("**Validar preços da hipótese italiana** · ") for m in app.markdown))
            self.assertFalse(any(m.value.startswith("**Revisar custos da Itália**") for m in app.markdown))
            self.assertTrue(any(b.key=="ux145_priority_alternative_italy" for b in app.button))
            app.button(key="fin05c_open_quotes").click().run()
            app.button(key="fin05d_resume_simulation").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(len(italy_approvals()),1)
            self.assertTrue(italy_approvals()[0].value)
            app.slider(key="fin05c_italy_days").set_value(days+1).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertFalse(any(c.value for c in italy_approvals()))
            app.slider(key="fin05c_italy_days").set_value(days).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertFalse(any(c.value for c in italy_approvals()))
            # The official CTA must override an earlier alternative research context.
            app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
            app.button(key="fin05d_open_quotes").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.radio(key="fin05d_context").value,"Roteiro atual")
            self.assertEqual(app.selectbox(key="fin05d_city").value,before["base_city"])
            app.button(key="fin05d_resume_simulation").click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.slider(key="fin05c_italy_days").value,days)
            app.checkbox(key="ux127_custom_simulation").uncheck().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(sum(m.label=="Subtotal das despesas consideradas" for m in app.metric),1)
            self.assertFalse(any(m.label.startswith("Subtotal parcial ·") for m in app.metric))
            self.assertNotIn(SIM_DRAFT,app.session_state)
            self.assertEqual(app.session_state["advisor_plan"],before)


if __name__ == "__main__":
    unittest.main()
