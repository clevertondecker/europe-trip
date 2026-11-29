import unittest
from copy import deepcopy
from datetime import date
from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from rec06_base_research_model import load_rec06
from housing_assisted_model import REQUIRED
from quote_research_model import new_quote
from housing_finance_model import housing_finance_options, housing_finance_hypothesis, evidence_token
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
        self.assertFalse(next(x for x in rows if x["unit"]=="month")["applicable"])

    def test_historical_month_requires_hypothesis_and_respects_minimum(self):
        rows=[x for x in self.rows() if x["kind"]=="historical_rec06"]
        self.assertTrue(rows)
        row=next(x for x in rows if x["applicable"])
        h=housing_finance_hypothesis(row,WINDOW,eur_fx=6,chf_fx=7,charged_months=2)
        self.assertAlmostEqual(h["rent_brl"],row["amount"]*12)
        self.assertFalse(h["complete_expense"])
        short={"checkin":"2027-09-25","checkout":"2027-10-02","nights":7,"travelers":2}
        self.assertTrue(all(not x["applicable"] for x in self.rows(window=short) if x["kind"]=="historical_rec06"))

if __name__=="__main__":
    unittest.main()
