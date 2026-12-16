"""UX146: selected consultation is read-only; all totals come from FIN12A."""
from copy import deepcopy
from decimal import Decimal
import unittest

from route_budget_ui import outing_consultation_rows
from quote_research_ui import quote_incidence


class OutingConsultationTests(unittest.TestCase):
    def test_group_total_and_shared_costs_are_not_repeated(self):
        report={"destination_details":{
            "a":{"name":"A","known_brl":Decimal("15.31"),"pending":()},
            "b":{"name":"B","known_brl":Decimal("24.25"),"pending":("Ingresso",)},
            "c":{"name":"C","known_brl":None,"pending":("Transporte",)},
            "d":{"name":"D","known_brl":Decimal("0.00"),"pending":()}},
            "group_details":{"g":{"name":"Viagem A e B","scope":{"destinations":["a","b"]},
                "known_brl":Decimal("100.15"),"destination_known_brl":Decimal("39.56"),
                "total_known_brl":Decimal("139.71"),"pending":()}}}
        original=deepcopy(report)
        rows=outing_consultation_rows(report)
        self.assertEqual(set(rows),{("group","g"),("destination","c"),("destination","d")})
        self.assertEqual(rows[("group","g")]["amount"],Decimal("139.71"))
        self.assertIsNone(rows[("destination","c")]["amount"])
        self.assertEqual(rows[("destination","d")]["amount"],Decimal("0.00"))
        self.assertEqual(report,original)

    def test_repeated_destination_keeps_aggregate_at_proven_level(self):
        report={"destination_details":{"a":{"name":"A","known_brl":Decimal("12.30"),"pending":()}},
            "group_details":{gid:{"name":gid,"scope":{"destinations":["a"]},
                "known_brl":Decimal("10.05"),"total_known_brl":Decimal("22.35"),"pending":()}
                for gid in ("g1","g2")}}
        rows=outing_consultation_rows(report)
        self.assertEqual(rows[("group","g1")]["amount"],Decimal("10.05"))
        self.assertEqual(rows[("group","g2")]["amount"],Decimal("10.05"))
        self.assertEqual(rows[("destination","a")]["amount"],Decimal("12.30"))
        self.assertTrue(all(v["overlap"] for v in rows.values()))

    def test_mixed_overlapping_groups_keep_unique_members_and_shared_costs(self):
        report={"destination_details":{
            "a":{"name":"A","known_brl":Decimal("12.30"),"pending":()},
            "b":{"name":"B","known_brl":Decimal("18.70"),"pending":()},
            "c":{"name":"C","known_brl":Decimal("5.00"),"pending":()}},
            "group_details":{
                "g1":{"name":"G1","scope":{"destinations":["a","b"]},"known_brl":Decimal("10.05"),
                    "total_known_brl":Decimal("41.05"),"pending":()},
                "g2":{"name":"G2","scope":{"destinations":["a","c"]},"known_brl":Decimal("10.05"),
                    "total_known_brl":Decimal("27.35"),"pending":()}}}
        rows=outing_consultation_rows(report)
        self.assertEqual(set(rows),{("group","g1"),("group","g2"),("destination","a"),
                                   ("destination","b"),("destination","c")})
        self.assertEqual(sum(v["amount"] for v in rows.values()),Decimal("56.10"))
        self.assertEqual(rows[("destination","b")]["amount"],Decimal("18.70"))

    def test_selected_detail_does_not_change_canonical_projection(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
import streamlit as st
from trip_plan_model import new_plan
from data_model import load_data
from route_budget_ui import render_route_budget
if "test_plan" not in st.session_state:
    plan=new_plan()
    plan["packages"]={"colmar":[],"interlaken":[]}
    st.session_state["test_plan"]=plan
st.session_state["test_report"]=render_route_budget(load_data(),False,st.session_state["test_plan"])
""",default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        before=deepcopy(app.session_state["test_report"])
        plan=deepcopy(app.session_state["test_plan"])
        selector=next(w for w in app.selectbox if w.label=="Consultar passeio ou viagem")
        for dest in ("interlaken","colmar"):
            app.selectbox(key=selector.key).set_value(("destination",dest)).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            headings=[m.value for m in app.markdown if m.value.startswith("### Detalhe · ")]
            self.assertEqual(len(headings),1)
            flag={"interlaken":"🇨🇭","colmar":"🇫🇷"}[dest]
            self.assertEqual(headings[0],"### Detalhe · "+flag+" "+before["destination_details"][dest]["name"])
            self.assertEqual(app.session_state["test_report"],before)
            self.assertEqual(app.session_state["test_plan"],plan)

    def test_unknown_direction_never_appears_as_zero_sum(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from trip_plan_model import new_plan
from route_budget_ui import _render_directional_choice
detail={"name":"Basel","fare_adoption_state":None,"grouping_unresolved":False,
 "directional_references":{"outbound":{"range_eur":None,"references":[]},
 "inbound":{"range_eur":None,"references":[]},"two_direction_eur":(0,0)}}
_render_directional_choice(new_plan(),"basel",detail,"summary",{},editable=False)
""").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(any("Soma indicativa" in c.value for c in app.caption))
        self.assertTrue(any("sem referência monetária" in c.value for c in app.caption))

    def test_global_additional_range_survives_detail_switches(self):
        from streamlit.testing.v1 import AppTest
        from outing_cost_evidence import planning_references_for_destination,complementary_range
        app=AppTest.from_string("""
import streamlit as st
from outing_cost_evidence import planning_references_for_destination
from route_budget_ui import _prepare_complementary_range
from ux_widget_state import widget_state
st.selectbox("Consultar passeio ou viagem",["riquewihr","colmar"],key="test_detail")
report={"base_id":"nancy","destination_details":{d:{"grouping_unresolved":False,
    "complementary_references":planning_references_for_destination(d)} for d in ("riquewihr","colmar")}}
_prepare_complementary_range(report,"test",6.3,7.1)
for name in ("low","high"):
    st.number_input(name,min_value=0.,value=None,
        **widget_state("fin04a_"+name+"_test",None,lambda x:x is None or x>=0))
""",default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.checkbox(key="fin04a_prepare_test").check().run()
        chosen=[]
        for dest,qty in (("riquewihr",2),("colmar",1)):
            app.selectbox(key="test_detail").set_value(dest).run()
            key="fin04a_extra_test_"+dest+"_local_transport"
            select=app.selectbox(key=key)
            ref=next(r for r in planning_references_for_destination(dest) if r["category"]=="local_transport")
            option=next(v for v in select.options if v.startswith(ref["id"]+" · "))
            select.set_value(option).run()
            app.number_input(key=key+"_"+ref["id"]+"_qty").set_value(qty).run()
            chosen.append((ref,qty))
        app.selectbox(key="test_detail").set_value("riquewihr").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        for ref,qty in chosen:
            self.assertEqual(app.number_input(key="fin04a_extra_test_"+ref["destination_id"]+"_local_transport_"+ref["id"]+"_qty").value,qty)
        next(c for c in app.checkbox if c.key.startswith("fin04a_confirm_extra_")).check().run()
        next(b for b in app.button if b.key.startswith("fin04a_copy_extra_")).click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        low,high=complementary_range(chosen,6.3,7.1)
        self.assertAlmostEqual(app.number_input(key="fin04a_low_test").value,float(low),places=2)
        self.assertAlmostEqual(app.number_input(key="fin04a_high_test").value,float(high),places=2)


class QuoteIncidenceTests(unittest.TestCase):
    def test_authority_revision_and_ledger_must_all_agree(self):
        q={"id":"quote-a","binding_revision":"r1","binding":{"conditions":"Fixture"}}
        collection={"quotes":[q]}
        report={"available":True,"private_quote_status":{"quote-a":{"state":"adopted"}},
                "breakdown":[{"reference":{"quote_id":"quote-a","binding_revision":"r1"}}]}
        self.assertEqual(quote_incidence(q,report,collection),"Considerada")
        self.assertEqual(quote_incidence(q,report,{"quotes":[{**q,"binding_revision":"r2"}]}),"A revisar")
        self.assertEqual(quote_incidence(q,report,None),"A revisar")
        self.assertEqual(quote_incidence(q,{**report,"breakdown":[]} ,collection),"A revisar")
        self.assertEqual(quote_incidence(q,{**report,"available":False},collection),"Incidência não verificada")
        self.assertEqual(quote_incidence(q,{**report,"private_quote_status":{}},collection),"Pesquisa não somada")

    def test_quote_page_uses_single_projection_and_authoritative_read(self):
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        from tests.test_fin12a_quote_consumers import Fin12QuoteConsumerTests
        from route_budget_model import grounded_itinerary_projection
        fixture=Fin12QuoteConsumerTests()
        fixture.setUp()
        app=AppTest.from_string("""
import streamlit as st
from financial_quotes_ui import render_financial_quotes
from data_model import load_data
render_financial_quotes(load_data(),st.session_state["advisor_plan"],False)
""",default_timeout=120)
        for key,value in fixture.state.items():
            app.session_state[key]=deepcopy(value)
        with patch("quote_research_ui.read_current_private_quotes",return_value=fixture.collection) as read, \
             patch("quote_research_ui._store",return_value=None), \
             patch("financial_quotes_ui.grounded_itinerary_projection",wraps=grounded_itinerary_projection) as projection:
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(projection.call_count,1)
            self.assertEqual(read.call_count,1)
        self.assertEqual(app.session_state["advisor_plan"],fixture.plan)

    def test_real_fin12a_report_proves_private_price_and_changed_revision(self):
        from tests.test_fin12a_quote_consumers import Fin12QuoteConsumerTests
        from data_model import load_data
        from route_budget_model import grounded_itinerary_projection
        from financial_adoption_model import decisions
        from quote_research_model import upsert_quote
        fixture=Fin12QuoteConsumerTests()
        fixture.setUp()
        report=grounded_itinerary_projection(load_data(),False,fixture.plan,
            adoptions=decisions(fixture.state,fixture.plan),private_quote_collection=fixture.collection)
        self.assertEqual(quote_incidence(fixture.quote,report,fixture.collection),"Considerada")
        changed=upsert_quote(fixture.collection,{**fixture.quote,"amount":"19.00"})
        self.assertEqual(quote_incidence(fixture.quote,report,changed),"A revisar")
        missing=grounded_itinerary_projection(load_data(),False,fixture.plan,
            adoptions=decisions(fixture.state,fixture.plan),private_quote_collection=None)
        self.assertEqual(quote_incidence(fixture.quote,missing,None),"A revisar")

if __name__=="__main__":
    unittest.main()
