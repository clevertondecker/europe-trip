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
        self.assertTrue(any("Não calculável" in str(x.value) for x in app.dataframe))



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
