import unittest
from copy import deepcopy
from datetime import date, timedelta
from rec08_economic_comparison_model import comparison_basket,project_economics,load_economic_sources
from base_research_expanded_model import load_research
from trip_plan_model import new_plan

IDS=["basel","belfort","colmar","freiburg","haut_koenigsbourg","interlaken",
     "obernai","paris","riquewihr","strasbourg","vianden"]

class EconomicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.research=load_research(include_candidates=True)
        cls.sources=load_economic_sources(cls.research)
    def project(self,bases,ids=IDS,plan=None,sources=None):
        return project_economics(bases,ids,research=self.research,plan=plan,
                                 sources=self.sources if sources is None else sources)
    def test_window_and_scope(self):
        p=new_plan()
        before=deepcopy(p)
        b=comparison_basket(IDS,p)
        self.assertEqual(b["nights"],59)
        self.assertEqual(b["checkin"],"2027-09-19")
        self.assertEqual(b["calendar_months"],3)
        self.assertEqual(b["travelers"],2)
        self.assertEqual(p,before)
        self.assertEqual(comparison_basket(IDS)["checkin"],"2027-09-29")
    def test_fin22_sensitivity_windows(self):
        for month in (10, 11, 12):
            for nights in (30, 40, 50):
                start = date(2027, month, 1)
                b = comparison_basket(IDS, sensitivity_window=(start, nights))
                self.assertEqual(b["checkin"], start.isoformat())
                self.assertEqual(b["checkout"], (start + timedelta(days=nights)).isoformat())
                self.assertEqual(b["nights"], nights)
                self.assertEqual(b["destination_ids"], comparison_basket(IDS)["destination_ids"])
                self.assertTrue(all(v["kind"] == "hypothetical_one_visit" for v in b["visits"]))
                self.assertFalse(b["official_plan_modified"])
        with self.assertRaises(ValueError):
            comparison_basket(IDS, new_plan(), sensitivity_window=(date(2027, 10, 1), 30))
        with self.assertRaises(ValueError):
            comparison_basket(IDS, sensitivity_window=(date(2027, 9, 1), 30))
        with self.assertRaises(ValueError):
            comparison_basket(IDS, sensitivity_window=(date(2027, 10, 1), 31))

    def test_fin22_projection_uses_explicit_window(self):
        result = project_economics(["colmar"], IDS, research=self.research,
                                   sources=self.sources, sensitivity_window=(date(2027, 12, 1), 50))
        self.assertEqual(result["basket"]["checkout"], "2028-01-20")
        self.assertEqual(result["basket"]["nights"], 50)
        self.assertFalse(result["official_plan_modified"])
        self.assertFalse(result["applied_to_official_budget"])

    def test_real_evidence_never_becomes_quote(self):
        result=self.project(["mulhouse","strasbourg","colmar","freiburg","belfort"])
        c=result["cities"]
        for base,row in c.items():
            self.assertIsNone(row["complete_cost_range_brl"])
            self.assertIsNone(row["budget_margin_brl"])
            self.assertFalse(row["housing"]["booking_confirmed"])
            self.assertFalse(row["intercity"]["return_verified"])
            self.assertIsNone(row["documented_ranges_brl"]["intercity"])
            print("REC08_ACTUAL",base,len(row["housing"]["rec06_listings"]),
                  len(row["intercity"]["missing_destination_ids"]),row["missing_components"])
        a=next(x for x in c["colmar"]["housing"]["rec06_listings"] if x["name"]=="Alsace Chic")
        self.assertEqual(a["short_stay_monthly_reference_eur"],1180)
        self.assertEqual(a["deposit_eur"],1900)
        self.assertEqual(c["colmar"]["urban"]["hypothetical_couple_eur"],204)
        self.assertIsNone(c["belfort"]["urban"]["hypothetical_couple_eur"])
        self.assertFalse(result["applied_to_official_budget"])
    def test_outside_maximum_does_not_reappear_as_historical_alias(self):
        from rec08_economic_comparison_model import _housing, planning_references
        from tools.candidate_coverage_audit import stay_reference_context
        from housing_finance_model import listing_key
        city=deepcopy(next(c for c in self.research["cities"] if c["id"]=="lille"))
        listing=next(x for x in self.sources["rec06"]["housing"] if x["base_id"]=="lille")
        alias="https://www.morningcroissant.fr/appartement/duplex-43028"
        city["housing_offers"]=[{**city["housing_offers"][0],"listing_url":alias,
            "two_adults_confirmed":True,"short_stay_56_to_60_nights_confirmed":True}]
        basket={**comparison_basket(["paris"]),"checkin":"2027-08-31",
                "checkout":"2027-12-01","nights":92}
        h=_housing("lille",city,basket,self.sources)
        row={"base_id":"lille","housing":h}
        self.assertFalse(h["rec06_listings"][0]["housing_monthly_terms"]["applicable"])
        self.assertFalse(any(listing_key(x["source_url"])==listing_key(listing["source_url"])
                             for x in planning_references(row,basket)))
        ctx=stay_reference_context(row,basket,None)
        # DATA47C can add independent qualified properties in Lille; the
        # incompatible REC06 alias itself must never re-enter the audit.
        self.assertFalse(any(listing_key(x["source_url"]) == listing_key(listing["source_url"])
                             for x in ctx["housing_price_reference_examples"]))
        self.assertEqual(ctx["housing_price_reference_count"],
                         len(ctx["housing_price_reference_examples"]))
        self.assertTrue(all(x["basis"] == "monthly_documentary_reference"
                            for x in ctx["housing_price_reference_examples"]))
        self.assertFalse(ctx["remote_work_context_available"])
        self.assertFalse(h["booking_confirmed"])

    def test_local_zero_is_only_intercity(self):
        row=self.project(["colmar"],["colmar"])["cities"]["colmar"]
        self.assertEqual(row["documented_ranges_brl"]["intercity"],[0,0])
        self.assertIsNone(row["documented_ranges_brl"]["last_mile"])
        self.assertIsNone(row["complete_cost_range_brl"])
    def test_single_and_multiple_projection_parity(self):
        p=new_plan()
        before=deepcopy(p)
        a=self.project(["colmar"],plan=p)
        b=self.project(["colmar","mulhouse"],plan=p)
        self.assertEqual(a["cities"]["colmar"],b["cities"]["colmar"])
        self.assertEqual(a["basket"],b["basket"])
        self.assertEqual(p,before)
    def test_matching_housing_cash_and_currency_no_total(self):
        s=deepcopy(self.sources)
        q={"travelers":2,"available_on_dates":True,"mandatory_fees_verified":True,
           "private_entire_unit":True,"furnished":True,"short_stay_allowed":True,
           "currency":"CHF","refundable_deposit":100,"source_url":"https://example.org/listing",
           "checked_at":"2026-11-28"}
        record={"listing_id":"sample","quote":q,"evaluation":{"expense_total":1000,"upfront_cash_exposure":1100},
                "contract_terms":None,"cancellation_terms":None,"missing_requirements":["internet"]}
        s["housing"]["by_base"]["colmar"]={"groups":[{"checkin":"2027-09-29",
            "checkout":"2027-11-27","records":[record]}]}
        row=self.project(["colmar"],sources=s)["cities"]["colmar"]
        self.assertEqual(row["documented_subtotal_range_brl"],[7100,7100])
        self.assertEqual(row["housing"]["same_window_observations"][0]["cash_brl"],7810)
        self.assertIsNone(row["complete_cost_range_brl"])
    def test_render_read_only(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from rec08_economic_comparison_model import project_economics
from rec08_economic_comparison_ui import render_economic_comparison
from base_research_expanded_model import load_research
render_economic_comparison(project_economics(["colmar","belfort"],["paris","colmar"],
     research=load_research(include_candidates=True)))
""",default_timeout=90).run()
        self.assertFalse(app.exception,str(app.exception))
        self.assertTrue(any("Custo da estadia" in x.value for x in app.markdown))
        self.assertTrue(any("Custo completo" in x.value.columns and
                            (x.value["Custo completo"]=="Não calculável").all() for x in app.dataframe))



    def test_explicit_hypotheses_complete_and_partial(self):
        from rec08_economic_comparison_model import compare_explicit_hypotheses
        from ux44_finance_comparison_model import CATEGORIES
        p=self.project(["colmar","belfort"])
        entries={b:{k:{"amount":100,"basis":"manual_hypothesis"} for k in CATEGORIES}
                 for b in p["base_ids"]}
        entries["colmar"]["deposit"]=200
        result=compare_explicit_hypotheses(p,entries)
        self.assertTrue(result["all_baskets_complete"])
        self.assertEqual(result["lowest_hypothetical_bases"],["colmar","belfort"])
        self.assertEqual(result["cities"]["colmar"]["hypothetical_full_basket_eur"],700)
        self.assertEqual(result["cities"]["colmar"]["hypothetical_cash_brl"],5670)
        del entries["belfort"]["outings"]
        partial=compare_explicit_hypotheses(p,entries)
        self.assertFalse(partial["all_baskets_complete"])
        self.assertEqual(partial["lowest_hypothetical_bases"],[])
        self.assertIsNone(partial["cities"]["belfort"]["hypothetical_full_basket_eur"])
        self.assertIsNone(partial["budget_margin_brl"])


    def test_documented_roundtrip_and_alternatives(self):
        from test_data26b_rail_fare_evidence import fixture
        from data26b_rail_fare_evidence_model import project_rail_fares
        p=new_plan(); p["assignments"]={"2027-10-02":"colmar"}
        s=deepcopy(self.sources); payload=fixture()
        q=deepcopy(payload["quotes"][0]); q["id"]="alternative"
        q["outbound"]["service_id"]="other"
        q["total_minor"]=5000; payload["quotes"].append(q)
        s["rail_quotes"]=project_rail_fares(payload)
        rail=self.project(["mulhouse"],["colmar"],plan=p,sources=s)["cities"]["mulhouse"]["intercity"]
        self.assertEqual(rail["documented_expense_range_brl"],[252,315])
        self.assertEqual(len(rail["visits"][0]["usable_quote_ids"]),2)
        self.assertFalse(rail["return_verified"])
        payload["quotes"][0]["discount_eligibility"]="card"
        s["rail_quotes"]=project_rail_fares(payload)
        rail=self.project(["mulhouse"],["colmar"],plan=p,sources=s)["cities"]["mulhouse"]["intercity"]
        self.assertEqual(rail["documented_expense_range_brl"],[315,315])
        self.assertEqual(len(rail["visits"][0]["roundtrip_observations"]),2)
        payload["quotes"][1]["inbound"]=None
        s["rail_quotes"]=project_rail_fares(payload)
        rail=self.project(["mulhouse"],["colmar"],plan=p,sources=s)["cities"]["mulhouse"]["intercity"]
        self.assertIsNone(rail["documented_expense_range_brl"])

    def test_overnight_and_shared_journey(self):
        from test_data26b_rail_fare_evidence import fixture
        from data26b_rail_fare_evidence_model import project_rail_fares
        p=new_plan(); p["assignments"]={"2027-10-02":"colmar","2027-10-03":"colmar"}
        s=deepcopy(self.sources); payload=fixture()
        back=payload["quotes"][0]["inbound"]
        for k in ("departure_at","arrival_at"):
            back[k]=back[k].replace("10-02","10-03")
        back["calendar_dates_verified"]=["2027-10-03"]
        s["rail_quotes"]=project_rail_fares(payload)
        row=self.project(["mulhouse"],["colmar"],plan=p,sources=s)["cities"]["mulhouse"]
        self.assertEqual(row["intercity"]["documented_expense_range_brl"],[252,252])
        self.assertIsNone(row["documented_ranges_brl"]["extra_hotel"])
        p["assignments"]["2027-10-03"]="basel"
        row=self.project(["mulhouse"],["colmar","basel"],plan=p,sources=s)["cities"]["mulhouse"]
        self.assertIsNone(row["intercity"]["documented_expense_range_brl"])
        self.assertTrue(all(v["visit"]["kind"]=="grouping_unresolved" for v in row["intercity"]["visits"]))

    def test_checkout_first_and_complete_ranges(self):
        from rec08_economic_comparison_model import summarize_documented_ranges, COMPONENTS
        p=new_plan(departure="2027-09-18"); p["total_days"]=75
        # Check-out 1 December: no December civil monthly pass is needed.
        self.assertEqual(comparison_basket(IDS,p)["checkout"],"2027-12-01")
        self.assertEqual(comparison_basket(IDS,p)["calendar_months"],3)
        ranges={k:[10,20] for k in COMPONENTS}
        self.assertEqual(summarize_documented_ranges(ranges)["complete"],[80,160])
        ranges["extra_hotel"]=None
        self.assertIsNone(summarize_documented_ranges(ranges)["complete"])

    def test_planning_reference_and_tariff_relevance(self):
        from rec08_economic_comparison_model import planning_references
        p=self.project(["mulhouse","strasbourg","colmar","freiburg","belfort"])
        for base,row in p["cities"].items():
            refs=planning_references(row,p["basket"])
            print("REC08_REVIEW",base,{"housing_options":[(x["name"],x["monthly_eur"],x["amount_eur"]) for x in refs],
                  "candidates":len(row["housing"]["documentary_candidates"]),
                  "urban":row["urban"]["hypothetical_couple_eur"] if row["urban"] else None,
                  "grocery":row["groceries_hypothesis"]["amount_eur"],
                  "fare_destinations":sum(bool(v["outbound_references"] or v["legacy_outbound"]) for v in row["intercity"]["visits"]),
                  "complete":row["complete_cost_range_brl"],"missing":row["missing_components"]})
        self.assertTrue(any(x["id"]=="dual_1" and x["potentially_relevant"] for x in p["regional_products"]))
        self.assertTrue(any(x["id"]=="dual_2_family" and x["couple_use"]=="requires_children" for x in p["regional_products"]))


    def test_adopted_estimates_context_and_zero(self):
        from rec08_economic_comparison_model import (planning_entries,accepted_estimate,
            compare_explicit_hypotheses,economic_context)
        p=new_plan()
        a=self.project(["colmar","belfort"],plan=p)
        b=self.project(["colmar"],plan=p)
        self.assertEqual(economic_context(a,p["plan_id"],"one"),economic_context(b,p["plan_id"],"one"))
        self.assertNotEqual(economic_context(a,p["plan_id"],"one"),economic_context(a,p["plan_id"],"two"))
        common=accepted_estimate(1155,"https://example.org/cesta","accepted common")
        entries=planning_entries(a,{"colmar":{"groceries":{"amount":0,"basis":"manual_hypothesis"}}},common)
        out=compare_explicit_hypotheses(a,entries)
        self.assertEqual(out["cities"]["colmar"]["known_subtotal_eur"],0)
        self.assertEqual(out["cities"]["belfort"]["known_subtotal_eur"],1155)
        self.assertEqual(out["cities"]["belfort"]["input_provenance"]["groceries"]["basis"],"planning_estimate")
        self.assertEqual(out["shared_subtotals_eur"],{"colmar":0,"belfort":1155})


    def test_actual_comparison_and_simulation_render_parity_and_context(self):
        from streamlit.testing.v1 import AppTest
        script="""
import streamlit as st
from trip_plan_model import new_plan
from trip01_supplemental_discovery import build_exploration_discovery
from base_research_expanded_model import load_research
from ux502_destination_interests_model import empty_interests,set_interest
from comparison_destinations_model import from_state
from recommendation_scope_model import confirm_scope
from rec03a_session import sync_identity
from rec06_base_research_model import load_rec06
from ux87_inline_base_comparison_ui import project_inline_comparison
from rec08_economic_comparison_ui import render_from_comparison,render_from_simulation
discovery=build_exploration_discovery()
research=load_research(include_candidates=True)
s=st.session_state
if "advisor_plan" not in s:
    s["advisor_plan"]=new_plan()
    s["rec03a_identity"]="test"
    s["ux502_interests"]=empty_interests()
    for d in ("paris","colmar","basel"):
        s["ux502_interests"]=set_interest(s["ux502_interests"],d,"interested",discovery)
    s["rec03a_scope"]=confirm_scope(from_state(s,discovery),["paris","colmar","basel"],discovery)
    s["rec03a_handoff_base_selection"]=["colmar","mulhouse"]
    s["rec03a_draft"]=["paris","colmar","basel"]
    s["ux36_cloud_dirty"]=False
if st.button("Trocar identidade",key="test_identity_change"):
    sync_identity(s,"other")
    st.stop()
view=st.radio("Teste de navegação",["Comparação","Simulações"],key="test_view")
scope=s["rec03a_scope"]
if view=="Comparação":
    projection=project_inline_comparison(from_state(s,discovery),scope,
          ["colmar","mulhouse"],discovery=discovery,research=research,rec06_overlay=load_rec06())
    render_from_comparison(projection,research,s["advisor_plan"])
else:
    render_from_simulation(s["advisor_plan"],scope,"colmar")
"""
        app=AppTest.from_string(script,default_timeout=90).run()
        self.assertFalse(app.exception,str(app.exception))
        keys=("advisor_plan","ux502_interests","rec03a_scope","rec03a_handoff_base_selection",
              "rec03a_draft","ux36_cloud_dirty")
        before={k:deepcopy(app.session_state[k]) for k in keys}
        def table(a,column):
            return next(x.value for x in a.dataframe if column in x.value.columns)
        # DATA47E keeps documentary tables behind an explicit control.
        self.assertFalse(any("Custo completo" in x.value.columns for x in app.dataframe))
        app.checkbox(key="data47e_documentary_details").check().run()
        self.assertFalse(app.exception,str(app.exception))
        original=table(app,"Custo completo")
        enable=next(x for x in app.checkbox if x.label=="Comparar estimativas próprias")
        enable.check().run()
        self.assertFalse(app.exception,str(app.exception))
        next(x for x in app.button if x.label=="Usar referência comum de supermercado nesta pesquisa").click().run()
        self.assertFalse(app.exception,str(app.exception))
        ref=next(x for x in app.selectbox if x.label=="Referência de imóvel (não é cotação)")
        ref.select_index(1).run()
        self.assertFalse(app.exception,str(app.exception))
        next(x for x in app.button if x.label=="Usar esta estimativa de moradia nesta pesquisa").click().run()
        self.assertFalse(app.exception,str(app.exception))
        subtotal=table(app,"Subtotal de hipóteses (€)")
        expected=subtotal.loc[subtotal["Base"]=="Colmar","Subtotal de hipóteses (€)"].iloc[0]
        self.assertGreater(expected,0)
        app.radio(key="test_view").set_value("Simulações").run()
        self.assertFalse(app.exception,str(app.exception))
        simulated=table(app,"Custo completo")
        self.assertEqual(simulated.iloc[0].to_dict(),original.loc[original["Base"]=="Colmar"].iloc[0].to_dict())
        self.assertEqual(table(app,"Subtotal de hipóteses (€)").iloc[0]["Subtotal de hipóteses (€)"],expected)
        for k,v in before.items():
            self.assertEqual(app.session_state[k],v)
        # Returning to an edited research scope must invalidate the old
        # hypotheses even if a later scope includes the same city.
        app.button(key="test_identity_change").click().run()
        self.assertFalse(app.exception,str(app.exception))
        self.assertNotIn("rec08_hypotheses",app.session_state)


    def test_end_to_end_full_documented_basket_not_official_margin(self):
        from rec08_economic_comparison_model import COMPONENTS,comparison_basket
        from test_data26b_rail_fare_evidence import fixture
        from data26b_rail_fare_evidence_model import project_rail_fares
        p=new_plan(); p["assignments"]={"2027-10-02":"colmar"}
        basket=comparison_basket(["colmar"],p)
        s=deepcopy(self.sources); s["rail_quotes"]=project_rail_fares(fixture())
        q={"travelers":2,"available_on_dates":True,"mandatory_fees_verified":True,
           "private_entire_unit":True,"furnished":True,"short_stay_allowed":True,
           "currency":"EUR","refundable_deposit":200,"source_url":"https://example.org/listing",
           "checked_at":"2026-11-28","internet_verified":True,"work_space_verified":True,
           "kitchen_verified":True}
        record={"listing_id":"synthetic","quote":q,"evaluation":{"expense_total":1000,"upfront_cash_exposure":1200},
                "contract_terms":None,"cancellation_terms":None,"missing_requirements":[]}
        s["housing"]["by_base"]["mulhouse"]={"groups":[{"checkin":basket["checkin"],
            "checkout":basket["checkout"],"records":[record]}]}
        s["full_window_components"]=[{"base_id":"mulhouse","basket":basket,"component":k,
            "basis":"documented_full_component","unit":"couple_full_basket",
            "all_mandatory_costs_included":True,"nonoverlapping_scope":True,
            "amount":100,"currency":"EUR","source_url":"https://example.org/"+k,
            "checked_at":"2026-11-28"}
            for k in COMPONENTS if k not in ("housing","intercity","extra_hotel")]
        row=self.project(["mulhouse"],["colmar"],plan=p,sources=s)["cities"]["mulhouse"]
        self.assertEqual(row["complete_cost_range_brl"],[9702,9702])
        self.assertEqual(row["missing_components"],[])
        self.assertIsNone(row["budget_margin_brl"])
        self.assertEqual(row["housing"]["same_window_observations"][0]["cash_brl"],7560)
        s["full_window_components"].pop()
        row=self.project(["mulhouse"],["colmar"],plan=p,sources=s)["cities"]["mulhouse"]
        self.assertIsNone(row["complete_cost_range_brl"])
        self.assertEqual(len(row["missing_components"]),1)
        duplicate=deepcopy(s["full_window_components"][0])
        s["full_window_components"].append(duplicate)
        with self.assertRaises(ValueError):
            self.project(["mulhouse"],["colmar"],plan=p,sources=s)
