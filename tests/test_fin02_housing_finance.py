import unittest
from copy import deepcopy
from datetime import date
from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from rec06_base_research_model import load_rec06
from housing_assisted_model import REQUIRED
from quote_research_model import new_quote
from housing_finance_model import (housing_finance_options, housing_finance_hypothesis,
    evidence_token, rec06_monthly_terms)
from unified_budget import scenario_total,resolve_french_budget
from data_model import load_data,get_scenario

WINDOW={"checkin":"2027-09-25","checkout":"2027-11-22","nights":58,"travelers":2}
PID="trip-fixture-fin02"

class Fin02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.research=load_research(include_candidates=True)
        cls.rec06=load_rec06()

    def rows(self, *, payload=None, market=(), simple=(), window=WINDOW):
        evidence=project_housing_evidence(payload,research=self.research)
        return housing_finance_options(window,self.research,evidence,self.rec06,market,simple,PID)

    def test_production_candidates_not_priced_and_no_independent_confirmation(self):
        rows=self.rows()
        self.assertTrue(any(x["kind"]=="candidate" for x in rows))
        self.assertTrue(all(x["amount"] is None and not x["applicable"] for x in rows if x["kind"]=="candidate"))
        self.assertTrue(all(not x["independently_verified"] for x in rows))
        for row in rows:
            if row["applicable"]:
                h=housing_finance_hypothesis(row,WINDOW,eur_fx=6.3,chf_fx=7.1)
                self.assertGreaterEqual(h["known_expense_brl"],0)
                self.assertFalse(h["independently_verified"])

    def test_structured_quote_replaces_rent_and_separates_fees_and_deposit(self):
        from data26a_housing_evidence_model import CHECKS
        q={"base_id":"metz","checkin":WINDOW["checkin"],"checkout":WINDOW["checkout"],
           "source_url":"https://example.org/listing/fin02","checked_at":"2026-11-27",
           "currency":"EUR","travelers":2,**dict.fromkeys(CHECKS,True),
           "rent_total":2000,"cleaning_fee":100,"service_fee":50,"mandatory_taxes":30,
           "utilities_total":20,"refundable_deposit":500}
        record={"id":"fin02-fixture","listing_id":"fixture:1","quote":q,
                "evidence_url":"https://example.org/evidence/fin02",
                "contract_terms":"Fixture terms","cancellation_terms":"Fixture cancellation"}
        payload={"schema_version":1,"quotes":[record]}
        before=deepcopy(payload)
        row=next(x for x in self.rows(payload=payload) if x["kind"]=="structured")
        h=housing_finance_hypothesis(row,WINDOW,eur_fx=6,chf_fx=7)
        self.assertEqual((h["rent_brl"],h["fees_brl"],h["deposit_brl"]),(12000,1200,3000))
        self.assertEqual(h["housing_resources_brl"],16200)
        self.assertTrue(h["complete_expense"])
        self.assertFalse(h["independently_verified"])
        scenario=get_scenario(load_data(),"70k")
        budget=resolve_french_budget(scenario,False)
        args=dict(french_days=budget["french_days"],outings_weekly=2,outing_couple_eur=60,
                  fx_brl_per_eur=6,use_budget_dining=True,compare_historical_cap=False)
        old=scenario_total(scenario,budget,**args)
        new=scenario_total(scenario,budget,**args,rent_override_total_brl=h["rent_brl"],
                           housing_fee_brl=h["fees_brl"],included_housing_fee_brl=300)
        self.assertEqual(new["total"]-old["total"],12000-budget["amounts"]["rent"]+1200-300)
        self.assertIsNone(new["margin"])
        self.assertEqual(payload,before)
        with self.assertRaises(ValueError):
            scenario_total(scenario,budget,**args,rent_override_total_brl=12000,rent_override_eur_month=1000)
        q["service_fee"]=None
        partial=next(x for x in self.rows(payload=payload) if x["kind"]=="structured")
        self.assertIsNone(partial["amount"])
        self.assertFalse(partial["applicable"])

    def test_assisted_inclusive_total_not_prorated_or_double_counted(self):
        market={"base_id":"metz","source_url":"https://www.airbnb.com/rooms/123",
                "name":"Fixture","checkin":WINDOW["checkin"],"checkout":WINDOW["checkout"],
                "checked_at":"2026-11-01","travelers":2,"currency":"CHF","total":2000,
                "refundable_deposit":500,"mandatory_fees_included":True,**dict.fromkeys(REQUIRED,True)}
        row=next(x for x in self.rows(market=[market]) if x["kind"]=="assisted")
        h=housing_finance_hypothesis(row,WINDOW,eur_fx=6,chf_fx=7)
        self.assertEqual((h["rent_brl"],h["fees_brl"],h["deposit_brl"]),(14000,0,3500))
        self.assertEqual(h["housing_resources_brl"],17500)
        self.assertFalse(h["independently_verified"])
        changed={**WINDOW,"checkout":"2027-11-23","nights":59}
        other=next(x for x in self.rows(market=[market],window=changed) if x["kind"]=="assisted")
        self.assertFalse(other["applicable"])
        with self.assertRaises(ValueError):
            housing_finance_hypothesis(row,changed,eur_fx=6,chf_fx=7)
        self.assertNotEqual(evidence_token(row,WINDOW,PID),evidence_token(row,WINDOW,"trip-other"))

    def test_simple_quote_is_scoped_partial_and_plan_isolated(self):
        def quote(pid,unit,quantity=1):
            return new_quote(pid,"Fixture","housing","100","BRL",unit,
                city_id="metz",start_date=WINDOW["checkin"],end_date=WINDOW["checkout"],
                quantity=quantity,travelers=2,researched_at="2026-11-01")
        rows=[x for x in self.rows(simple=[quote(PID,"night"),quote("trip-other","stay"),
                                         quote(PID,"month",2)]) if x["kind"]=="simple"]
        self.assertEqual(len(rows),2)
        eligible=next(x for x in rows if x["unit"]=="night")
        h=housing_finance_hypothesis(eligible,WINDOW,eur_fx=6,chf_fx=7)
        self.assertEqual(h["rent_brl"],5800)
        self.assertFalse(h["complete_expense"])
        self.assertIsNone(h["housing_resources_brl"])
        monthly=next(x for x in rows if x["unit"]=="month")
        self.assertTrue(monthly["applicable"])
        self.assertEqual(monthly["quantity"],2)
        self.assertEqual(housing_finance_hypothesis(monthly,WINDOW,eur_fx=6,chf_fx=7)["rent_brl"],200)
        with self.assertRaises(ValueError):
            housing_finance_hypothesis(monthly,WINDOW,eur_fx=6,chf_fx=7,charged_months=1)

    def test_historical_month_requires_hypothesis_and_respects_minimum(self):
        rows=[x for x in self.rows() if x["kind"]=="historical_rec06"]
        self.assertTrue(rows)
        row=next(x for x in rows if x["applicable"])
        h=housing_finance_hypothesis(row,WINDOW,eur_fx=6,chf_fx=7,charged_months=2)
        self.assertAlmostEqual(h["rent_brl"],row["amount"]*12)
        self.assertFalse(h["complete_expense"])
        short={"checkin":"2027-09-25","checkout":"2027-10-02","nights":7,"travelers":2}
        self.assertTrue(all(not x["applicable"] for x in self.rows(window=short) if x["kind"]=="historical_rec06"))

    def test_stay_maximum_calendar_boundary_and_finance_rejection(self):
        lille=next(x for x in self.rec06["housing"] if x["base_id"]=="lille")
        self.assertEqual(lille["maximum_months"],3)
        self.assertTrue(rec06_monthly_terms(lille,WINDOW)["applicable"])
        # Calendar months, not 90 fixed nights.
        exact={"checkin":"2027-08-31","checkout":"2027-11-30","nights":91,"travelers":2}
        beyond={**exact,"checkout":"2027-12-01","nights":92}
        self.assertTrue(rec06_monthly_terms(lille,exact)["maximum_met"])
        self.assertFalse(rec06_monthly_terms(lille,beyond)["maximum_met"])
        row=next(x for x in self.rows(window=exact) if x["kind"]=="historical_rec06" and x["base_id"]=="lille")
        self.assertTrue(row["applicable"])
        self.assertIn("máxima anunciada: 3",row["contract_terms"])
        rejected=next(x for x in self.rows(window=beyond) if x["kind"]=="historical_rec06" and x["base_id"]=="lille")
        self.assertFalse(rejected["applicable"])
        self.assertIn("Janela superior à estadia máxima anunciada.",rejected["limitations"])
        with self.assertRaises(ValueError):
            housing_finance_hypothesis(rejected,beyond,eur_fx=6,chf_fx=7)
        unknown={k:v for k,v in lille.items() if k!="maximum_months"}
        self.assertIsNone(rec06_monthly_terms(unknown,beyond)["maximum_met"])
        self.assertTrue(rec06_monthly_terms(unknown,beyond)["applicable"])

    def test_supplement_unknown_costs_and_cap_fee_reconciliation(self):
        from housing_finance_model import missing_supplement_fields,housing_reconciliation_limit
        rows=self.rows()
        row=next(x for x in rows if x["kind"]=="historical_rec06" and x["name"]=="Alsace Chic")
        self.assertNotIn("cleaning_fee",missing_supplement_fields(row))
        self.assertNotIn("refundable_deposit",missing_supplement_fields(row))
        self.assertIn("utilities_total",missing_supplement_fields(row))
        h=housing_finance_hypothesis(row,WINDOW,eur_fx=6,chf_fx=7,charged_months=2,
                                     supplements={"utilities_total":100,"service_fee":30})
        self.assertEqual(h["rent_brl"],14160)
        self.assertEqual(h["fees_brl"],1680)
        self.assertEqual(h["utilities_brl"],600)
        self.assertEqual(housing_reconciliation_limit(h,2000),1080)
        self.assertEqual(h["deposit_brl"],11400)
        with self.assertRaises(ValueError):
            housing_finance_hypothesis(row,WINDOW,eur_fx=6,chf_fx=7,supplements={"cleaning_fee":50})

    def test_rec08_and_fin02_use_same_monthly_rate_and_listing_identity(self):
        from rec08_economic_comparison_model import project_economics,planning_references,housing_window
        from housing_finance_model import listing_key
        from trip_plan_model import new_plan
        plan=new_plan()
        window=housing_window(plan)
        result=project_economics(["colmar"],["paris"],research=self.research,plan=plan)
        refs=planning_references(result["cities"]["colmar"],result["basket"])
        rec08=next(x for x in refs if x["name"]=="Alsace Chic")
        fin02=next(x for x in self.rows(window=window) if x["id"]==rec08["finance_id"])
        h=housing_finance_hypothesis(fin02,window,eur_fx=1,chf_fx=1)
        self.assertEqual(h["rent_brl"],rec08["amount_eur"])
        self.assertEqual(listing_key("https://www.morningcroissant.fr/appartement/alsace-chic-45779"),
                         listing_key("https://www.morningcroissant.com/apts/alsace-chic-colmar-45779?tracking=x"))
        self.assertTrue(any(x["requires_confirmation"] for x in self.rows() if x["kind"]=="historical_expanded"))

    def test_comparison_handoff_requires_current_context(self):
        from housing_finance_model import comparison_housing_reference
        origin={"finance_context":[PID,"owner:test"],"finance_scope":{"scope":"a"},
                "finance_window":[WINDOW["checkin"],WINDOW["checkout"]],
                "finance_id":"historical_rec06:example","source_url":"https://example.org/1",
                "reference_amount_eur":2000,"kind":"historical"}
        saved={"housing":{"amount":2000,"housing_origin":origin}}
        args=dict(plan_id=PID,identity="owner:test",scope={"scope":"a"})
        self.assertEqual(comparison_housing_reference(saved,WINDOW,**args)["id"],origin["finance_id"])
        self.assertIsNone(comparison_housing_reference(saved,WINDOW,**{**args,"identity":"owner:other"}))
        self.assertIsNone(comparison_housing_reference(saved,WINDOW,**{**args,"scope":None}))
        self.assertIsNone(comparison_housing_reference(saved,{**WINDOW,"checkout":"2027-11-23"},**args))
        origin.update(kind="market",window=["2026-09-25","2026-11-22"])
        self.assertIsNone(comparison_housing_reference(saved,WINDOW,**args))

    def test_ui_adopt_historical_and_add_only_unknown_components(self):
        from streamlit.testing.v1 import AppTest
        script="""from housing_finance_ui import render_housing_evidence
import streamlit as st
plan={"plan_id":"trip-fixture-fin02"}
window={"checkin":"2027-09-25","checkout":"2027-11-22","nights":58,"travelers":2}
result=render_housing_evidence(plan,"nancy",window,6.0,7.0,1000.)
st.session_state["fin02_test_result"]=result
"""
        app=AppTest.from_string(script,default_timeout=60).run()
        def widget(items,label):
            return next(x for x in items if x.label.startswith(label))
        widget(app.checkbox,"Consultar evidências").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        selector=widget(app.selectbox,"Referência para a cidade")
        selector.set_value("historical_rec06:morningcroissant:41263").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        widget(app.checkbox,"Informar utilidades").check().run()
        widget(app.number_input,"Utilidades (contas e internet) adicional").set_value(100.).run()
        widget(app.checkbox,"Usar esta hipótese").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        result=app.session_state["fin02_test_result"]
        self.assertEqual(result["utilities_brl"],600)
        self.assertEqual(result["deposit_brl"],8310)
        self.assertFalse(result["complete_expense"])
        widget(app.selectbox,"Referência para a cidade").set_value(None).run()
        self.assertIsNone(app.session_state["fin02_test_result"])

if __name__=="__main__":
    unittest.main()
