"""FIN07A/E: one real consumer projection and explicit historical alternatives."""
import unittest
from copy import deepcopy
from decimal import Decimal
from unittest.mock import patch
from data_model import load_data,get_scenario,money_brl
from trip_plan_model import new_plan
from route_budget_model import (grounded_itinerary_projection,current_itinerary_projection,
    simulation_evidence_inputs,route_budget_projection,itinerary_projection_inputs)
from financial_dashboard_model import dashboard_projection
from financial_comparison_model import compare_route_estimates
from unified_budget import scenario_total,resolve_french_budget
from rec08_economic_comparison_model import housing_window
from budget_composition_model import compose_budget,simulation_origins
from italy_honeymoon_model import load_honeymoon,flexible_proposal_snapshot


def fixture():
    p=new_plan(base="metz")
    p["italy_proposal"]=flexible_proposal_snapshot(load_honeymoon(),"balanced",
        rome_nights=4,coast_nights=5,naples_nights=0,coast_base="minori",reset_editorial=True)
    from itinerary_flow_model import add_undated_choices,upsert_choice,FRANCE_STAGE
    from attractions_model import load_attractions
    catalog=load_attractions()
    p=add_undated_choices(p,catalog,["obernai","colmar","strasbourg","basel","interlaken"],FRANCE_STAGE)
    return upsert_choice(p,catalog,"basel",["basel_munster"])


class ConsumerProjectionTests(unittest.TestCase):
    def setUp(self):
        self.data=load_data()
        self.plan=fixture()

    def test_fixture_reconciliation_and_public_audit(self):
        p=self.plan
        before=deepcopy((self.data,p))
        legacy=current_itinerary_projection(self.data,False,p)
        report=grounded_itinerary_projection(self.data,False,p,target=70000)
        self.assertTrue(report["available"],report["pending"])
        self.assertEqual(report["projection_mode"],"grounded")
        self.assertEqual(report["italy_decision_origin"],"automatic")
        self.assertEqual(report["stay_estimate_coverage"],"partial")
        self.assertEqual(report["outing_estimate_coverage"],"partial")
        self.assertEqual(sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),
                         report["partial_total_brl"])
        self.assertEqual(report["partial_total_brl"],grounded_itinerary_projection(self.data,False,p,target=60000)["partial_total_brl"])
        self.assertIsNone(report["partial_difference_to_target_brl"])
        self.assertEqual((self.data,p),before)
        comparison=compare_route_estimates(legacy,report)
        self.assertIsNone(comparison["partial_delta_brl"])
        print("FIN07A_PUBLIC_FIXTURE",{"base":p["base_city"],"days":p["total_days"],
             "scenario":p["budget_scenario"],"legacy":str(legacy["partial_total_brl"]),
             "grounded":str(report["partial_total_brl"]),
             "categories":[(row["key"],str(row["current_brl"]),str(row["alternative_brl"]),
                            row["alternative_origin"],str(row["delta_brl"]),row["status"]) for row in comparison["rows"]],
             "deposit":str(report["deposit_brl"]),"unknown":[row["key"] for row in report["rows"] if row["amount_brl"] is None]})

    def test_fin08_historical_rent_is_not_a_city_quote(self):
        from stay_financial_projection import _unknown
        unknown = _unknown("Sem cotação para a janela.")
        with patch("stay_financial_projection._housing",
                   return_value=(unknown, unknown, unknown, None)):
            report = grounded_itinerary_projection(self.data, False, self.plan)
        rent = next(r for r in report["rows"] if r["key"] == "rent")
        self.assertEqual(rent["evidence_kind"], "provision")
        self.assertEqual(rent["coverage"], "partial")
        self.assertEqual(rent["decision_origin"], "historical")
        self.assertIsNotNone(rent["amount_brl"])
        dashboard = dashboard_projection(report)
        self.assertTrue(dashboard["by_key"]["housing"]["missing"])
        housing = next(p for p in dashboard["priorities"] if p["key"] == "housing")
        self.assertIn("não uma cotação da cidade", housing["fact"])
        self.assertIn("subestimar", housing["fact"])

    def test_simulation_unedited_parity_and_manual_precedence(self):
        p=self.plan
        scenario=get_scenario(self.data,p["budget_scenario"])
        budget=resolve_french_budget(scenario,False)
        window=housing_window(p)
        inputs=dict(french_days=p["total_days"]-p["italy_days"],lodging_nights=window["nights"],
                    outings_weekly=0,outing_couple_eur=0,fx_brl_per_eur=6.3,
                    use_budget_dining=True,compare_historical_cap=False)
        def estimate(inputs):
            automatic=simulation_evidence_inputs(p,inputs,eur_fx=6.3,chf_fx=7.1)
            result=scenario_total(scenario,budget,**inputs,**automatic)
            origins=simulation_origins(budget,result,fx=6.3,chf_fx=7.1,window=window)
            composition=compose_budget(scenario,budget,result,custom=True,origins=origins,
                                        country="França",italy_days=p["italy_days"],window=window)
            return route_budget_projection(p,result,composition=composition,use_researched_outings=True)
        current=grounded_itinerary_projection(self.data,False,p)
        self.assertEqual(estimate(inputs)["partial_total_brl"],current["partial_total_brl"])
        alternative=estimate({**inputs,"groceries_override_eur_day":20,"local_transport_delta_brl":100})
        rows={r["key"]:r for r in alternative["rows"]}
        self.assertEqual(rows["groceries"]["amount_brl"],Decimal("7560.00"))
        self.assertNotIn("groceries",alternative["stay_automatic_keys"])
        self.assertNotIn("transport",alternative["stay_automatic_keys"])
        self.assertIn("dining",alternative["stay_automatic_keys"])
        self.assertEqual(alternative["italy_decision_origin"],"automatic")
        self.assertIsNone(compare_route_estimates(current,alternative)["partial_delta_brl"])

    def test_manual_dining_frequency_and_grocery_ledger_parity(self):
        from stay_financial_projection import _food, stay_financial_scope
        p=self.plan
        scenario=get_scenario(self.data,p["budget_scenario"])
        budget=resolve_french_budget(scenario,False)
        scope=stay_financial_scope(p)
        days=scope["days"]
        window=scope["window"]
        previous=None
        for frequency in (0,3,7):
            for manual_groceries in (None,20):
                with self.subTest(frequency=frequency,manual_groceries=manual_groceries):
                    inputs=dict(french_days=days,lodging_nights=window["nights"],
                        outings_weekly=frequency,outing_couple_eur=40,fx_brl_per_eur=6.3,
                        use_budget_dining=False,compare_historical_cap=False,
                        groceries_override_eur_day=manual_groceries)
                    automatic=simulation_evidence_inputs(p,inputs,eur_fx=6.3,chf_fx=7.1)
                    result=scenario_total(scenario,budget,**inputs,**automatic)
                    origins=simulation_origins(budget,result,fx=6.3,chf_fx=7.1,window=window,
                        use_budget_dining=False,outings=frequency,spend=40,groceries_override=manual_groceries)
                    composition=compose_budget(scenario,budget,result,custom=True,origins=origins,
                        country="França",italy_days=p["italy_days"],window=window)
                    report=route_budget_projection(p,result,composition=composition,use_researched_outings=True)
                    rows={r["key"]:r for r in report["rows"]}
                    expected_dining=(Decimal(days)*frequency*40*Decimal("6.3")/7).quantize(Decimal(".01"))
                    self.assertEqual(rows["dining"]["amount_brl"],expected_dining)
                    self.assertNotIn("dining",report["stay_automatic_keys"])
                    self.assertEqual(rows["dining"]["origin"],"Hipótese manual")
                    if manual_groceries is None:
                        expected,_=_food(p,scope,6.3,external_meals=Decimal(days)*frequency/7)
                        self.assertEqual(rows["groceries"]["amount_brl"],Decimal(str(expected["amount_brl"])))
                        self.assertIn("groceries",report["stay_automatic_keys"])
                        if previous is not None:
                            self.assertLess(rows["groceries"]["amount_brl"],previous)
                        previous=rows["groceries"]["amount_brl"]
                    else:
                        self.assertEqual(rows["groceries"]["amount_brl"],Decimal(days)*20*Decimal("6.3"))
                        self.assertNotIn("groceries",report["stay_automatic_keys"])
                        self.assertEqual(rows["groceries"]["origin"],"Hipótese manual")
                    self.assertEqual(sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),
                        report["partial_total_brl"])

    def test_changed_italy_duration_and_invalid_dated_outing(self):
        p=self.plan
        p["assignments"]={"2027-09-20":"colmar"}
        alternative={**p,"italy_days":15}
        report=grounded_itinerary_projection(self.data,False,alternative)
        self.assertFalse(report["italy_historical_fallback"])
        self.assertEqual(report["italy_estimate_coverage"],"unknown")
        self.assertTrue(report["destination_details"]["colmar"]["financial_selection"]["dates_incompatible"])
        self.assertFalse(any(r["kind"]=="rail_direction" for r in report["destination_details"]["colmar"]["breakdown"]))
        self.assertIsNone(compare_route_estimates(grounded_itinerary_projection(self.data,False,p),report)["partial_delta_brl"])

    def test_memory_and_dashboard_use_same_report(self):
        from streamlit.testing.v1 import AppTest
        from pathlib import Path
        p=self.plan
        expected=grounded_itinerary_projection(self.data,False,p)
        source="""
import streamlit as st
from data_model import load_data
from attractions_model import load_attractions
from itinerary_flow_ui import _compact_budget
from budget_sections_ui import render_budget_summary
from route_budget_ui import render_route_budget
p=st.session_state["plan"]
mode=st.session_state["mode"]
if mode=="planning":
    _compact_budget(p,load_attractions(),load_data(),False,visual=True,show_link=False)
elif mode=="dashboard":
    render_budget_summary(load_data(),p,False)
else:
    render_route_budget(load_data(),False,p,context="details",grounded=True)
"""
        for mode in ("planning","dashboard","memory"):
            with self.subTest(mode=mode):
                app=AppTest.from_string(source,default_timeout=120)
                app.session_state["plan"]=deepcopy(p)
                app.session_state["mode"]=mode
                app.run()
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertEqual(next(m.value for m in app.metric if m.label=="Subtotal das despesas consideradas"),
                                 money_brl(expected["partial_total_brl"]))
                self.assertEqual(app.session_state["plan"],p)
                if mode!="planning":
                    self.assertTrue(any("Cobertura" in t.value.columns for t in app.dataframe))
                    self.assertTrue(any("Câmbio" in t.value.columns and "Fonte" in t.value.columns for t in app.dataframe))

    def test_projection_benchmark_on_public_fixture(self):
        from statistics import median
        from time import perf_counter
        measured={}
        for label,project in (("historical",current_itinerary_projection),("grounded",grounded_itinerary_projection)):
            project(self.data,False,self.plan)
            durations=[]
            totals=[]
            for _ in range(5):
                start=perf_counter()
                report=project(self.data,False,self.plan)
                durations.append((perf_counter()-start)*1000)
                totals.append(report["partial_total_brl"])
            self.assertEqual(len(set(totals)),1)
            measured[label]={"median_ms":round(median(durations),2),"max_ms":round(max(durations),2)}
        print("FIN07A_BENCHMARK",measured)

    def test_obsolete_destination_never_becomes_zero_cost(self):
        p={**self.plan,"packages":{"obsolete_fixture":[]}}
        report=grounded_itinerary_projection(self.data,False,p)
        self.assertFalse(report["available"])
        self.assertIsNone(report["partial_total_brl"])
        self.assertEqual(report["outing_estimate_coverage"],"unknown")


class ProjectionSessionTests(unittest.TestCase):
    def test_financial_mode_is_cleared_on_identity_change(self):
        from rec03a_session import sync_identity
        state = {"rec03a_identity":"owner-a", "fin07a_simulation_mode":"Referência histórica"}
        sync_identity(state,"owner-b")
        self.assertNotIn("fin07a_simulation_mode",state)
