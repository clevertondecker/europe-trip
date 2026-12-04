import unittest
from copy import deepcopy
from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from housing_finance_model import (housing_finance_options, housing_finance_hypothesis,
    monthly_finance_rows, listing_key, missing_supplement_fields)
from rec06_base_research_model import load_rec06
from rec08_economic_comparison_model import (project_economics, planning_references,
    load_economic_sources, housing_window)
from trip_plan_model import new_plan


class MonthlyFinanceIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.research=load_research(include_candidates=True)
        cls.evidence=project_housing_evidence(research=cls.research)
        cls.window=housing_window(new_plan())
        cls.rec06=load_rec06()
        cls.sources=load_economic_sources(cls.research)

    def test_real_reference_same_identity_and_amount_in_both_flows(self):
        plan=new_plan()
        before=deepcopy(plan)
        projection=project_economics(["metz","thionville"],["colmar"],research=self.research,
                                    plan=plan,sources=self.sources)
        rows=housing_finance_options(self.window,self.research,self.evidence,self.rec06)
        by_id={r["id"]:r for r in rows}
        refs=[x for city in projection["cities"].values()
              for x in planning_references(city,projection["basket"]) if x.get("monthly_data47b")]
        self.assertTrue(refs)
        for opt in refs:
            row=by_id[opt["finance_id"]]
            self.assertEqual(row["source_url"],opt["source_url"])
            self.assertEqual(row["checked_at"],opt["checked_at"])
            self.assertEqual(row["currency"],"EUR")
            self.assertEqual(opt["amount_eur"],round(row["amount"]*self.window["nights"]/30,2))
            self.assertFalse(row["complete_expense"])
            self.assertTrue(row["requires_confirmation"])
        self.assertEqual(plan,before)
        self.assertFalse(projection["applied_to_official_budget"])
        self.assertIsNone(projection["cities"]["metz"]["housing"]["documented_expense_range_brl"])

    def test_no_duplicate_rec06_alias_and_no_preliminary_adoption(self):
        rows=housing_finance_options(self.window,self.research,self.evidence,self.rec06)
        monthly=[r for r in rows if r["kind"]=="monthly_data47b"]
        self.assertTrue(monthly)
        legacy={listing_key(r["source_url"]) for r in rows if r["kind"]=="historical_rec06"}
        self.assertFalse(legacy & {listing_key(r["source_url"]) for r in monthly})
        self.assertTrue(all(r["monthly_reference"]["evidence_state"]=="qualified" for r in monthly))
        print("FIN01_MONTHLY_OPTIONS",len(monthly),sorted({r["base_id"] for r in monthly}))

    def test_unknown_and_deposit_are_not_expense_or_double_count(self):
        rows=housing_finance_options(self.window,self.research,self.evidence,self.rec06)
        row=next(r for r in rows if r["id"]=="monthly_data47b:morningcroissant:36362")
        out=housing_finance_hypothesis(row,self.window,eur_fx=1,chf_fx=1)
        self.assertEqual(out["deposit_brl"],450)
        self.assertEqual(out["reconcilable_fee_brl"],50)
        self.assertEqual(out["known_expense_brl"],round(1700*self.window["nights"]/30,2)+50)
        self.assertFalse(out["complete_expense"])
        self.assertNotIn("utilities_total",missing_supplement_fields(row))
        with self.assertRaises(ValueError):
            housing_finance_hypothesis(row,self.window,eur_fx=1,chf_fx=1,supplements={"cleaning_fee":50})

    def test_price_basis_and_duration_gate(self):
        records=self.evidence["monthly_offers"]["records_by_base"]["thionville"]
        rows=monthly_finance_rows(records,self.window,set())
        row=next(r for r in rows if r["unit"]=="30_nights")
        with self.assertRaises(ValueError):
            housing_finance_hypothesis(row,self.window,eur_fx=1,chf_fx=1,charged_months=2)
        bad=deepcopy(row["monthly_reference"])
        bad["evidence_state"]="preliminary"
        self.assertEqual(monthly_finance_rows([bad],self.window,set()),[])
        bad=deepcopy(row["monthly_reference"])
        bad["min_stay_days"]=100
        self.assertEqual(monthly_finance_rows([bad],self.window,set()),[])
