import unittest
from copy import deepcopy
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
