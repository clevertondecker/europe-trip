"""FIN08: evidence-backed rent planning, not a second budget."""
from copy import deepcopy
from decimal import Decimal
import unittest

from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from rec06_base_research_model import load_rec06
from rec08_economic_comparison_model import housing_window
from housing_finance_model import housing_finance_options, planning_housing_groups
from stay_financial_projection import researched_stay_estimate
from trip_plan_model import new_plan
from data_model import load_data
from route_budget_model import grounded_itinerary_projection, current_itinerary_projection


class Fin08PlanningTests(unittest.TestCase):
    def plan(self,base):
        return {**new_plan(base=base),"departure_date":"2027-09-08","italy_days":15,"total_days":65}

    def test_grouped_sources_and_scope(self):
        p=self.plan("strasbourg")
        w=housing_window(p)
        research=load_research(include_candidates=True)
        evidence=project_housing_evidence(research=research)
        rows=housing_finance_options(w,research,evidence,load_rec06())
        groups=planning_housing_groups(["strasbourg","colmar","metz","mulhouse"],w,rows,evidence)
        self.assertTrue(groups)
        for g in groups:
            self.assertEqual(g["count"],len({s["id"] for s in g["samples"]}))
            self.assertGreaterEqual(g["bedrooms"],1)
            self.assertIn("internet",g["utilities_included"])
            self.assertFalse(g["adoptable"])
            self.assertIsNone(g["confirmed_total_eur"])
            self.assertEqual(g["cleaning_documented_count"],sum(s["cleaning_eur"] is not None for s in g["samples"]))
            self.assertEqual(g["deposit_documented_count"],sum(s["deposit_eur"] is not None for s in g["samples"]))
            self.assertLessEqual(g["min_eur"],g["central_eur"])
            self.assertLessEqual(g["central_eur"],g["max_eur"])
            if g["unit"]=="month":
                self.assertEqual(g["billing_months"],2)

    def test_five_finalists_use_qualified_planning_references(self):
        expected={"selestat":19404,"colmar":14868,"metz":11907,
                  "strasbourg":15025.50,"mulhouse":18900}
        # FIN21: four comparable monthly rents (999, 1190, 1195, 1250).
        # Median 1192.50 EUR x two billed months x 6.30 BRL/EUR.
        for base,rent in expected.items():
            with self.subTest(base=base):
                estimate=researched_stay_estimate(self.plan(base),6.3,7.1)
                self.assertNotIn("rent",estimate["historical_fallback"])
                self.assertEqual(estimate["components"]["rent"]["amount_brl"],rent)
                self.assertEqual(estimate["components"]["rent"]["evidence_kind"],"estimate")
                self.assertEqual(estimate["components"]["rent"]["coverage"],"partial")
                self.assertGreater(estimate["components"]["housing_fees"]["amount_brl"],0)
                self.assertEqual(estimate["components"]["housing_fees"]["coverage"],"partial")

    def test_seasonal_rent_enters_canonical_ledger_once(self):
        p=self.plan("selestat")
        before=deepcopy(p)
        data=load_data()
        legacy=current_itinerary_projection(data,False,p)
        report=grounded_itinerary_projection(data,False,p,eur_fx=6.3,target=70000)
        rows={r["key"]:r for r in report["rows"]}
        self.assertTrue(report["available"],report["pending"])
        self.assertEqual(rows["rent"]["amount_brl"],Decimal("19404.00"))
        self.assertEqual(rows["rent"]["coverage"],"partial")
        self.assertEqual(rows["rent"]["evidence_kind"],"estimate")
        self.assertEqual(rows["housing_fees"]["amount_brl"],Decimal("1544.76"))
        self.assertEqual(report["deposit_brl"],Decimal("630.00"))
        self.assertEqual(rows["covered_fees"]["amount_brl"],Decimal("-679.14"))
        self.assertEqual(sum(r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),report["partial_total_brl"])
        self.assertEqual(grounded_itinerary_projection(data,False,p,eur_fx=6.3,target=100000)["partial_total_brl"],report["partial_total_brl"])
        self.assertEqual(p,before)
        print("FIN08_PUBLIC_BEFORE_AFTER",{"base":p["base_city"],"nights":housing_window(p)["nights"],
              "historical_rent":str(next(r["amount_brl"] for r in legacy["rows"] if r["key"]=="rent")),
              "planned_rent":str(rows["rent"]["amount_brl"]),"historical_subtotal":str(legacy["partial_total_brl"]),
              "grounded_subtotal":str(report["partial_total_brl"])})

    def test_monthly_fee_and_cash_context(self):
        estimate=researched_stay_estimate(self.plan("colmar"),6.3,7.1)
        fees=estimate["components"]["housing_fees"]
        self.assertGreater(fees["amount_brl"],0)
        self.assertEqual(fees["coverage"],"partial")
        self.assertEqual(estimate["deposit"]["amount_brl"],11970)
        self.assertGreater(estimate["components"]["utilities"]["amount_brl"],0)

    def test_generic_policy_for_existing_smaller_base(self):
        estimate=researched_stay_estimate(self.plan("haguenau"),6.3,7.1)
        self.assertNotIn("rent",estimate["historical_fallback"])
        self.assertGreater(estimate["components"]["rent"]["amount_brl"],0)
        self.assertGreater(estimate["components"]["housing_fees"]["amount_brl"],0)

    def test_planning_band_is_not_a_ledger(self):
        from housing_finance_model import planning_housing_band,planning_housing_reference
        w=housing_window(self.plan("colmar"))
        research=load_research(include_candidates=True)
        evidence=project_housing_evidence(research=research)
        rows=housing_finance_options(w,research,evidence,load_rec06())
        p=planning_housing_reference("colmar",w,rows,evidence,eur_fx=6.3,chf_fx=7.1)
        band=planning_housing_band(p,w)
        scenarios=band["scenarios"]
        self.assertLessEqual(scenarios["economy"]["expense_eur"],scenarios["likely"]["expense_eur"])
        self.assertLessEqual(scenarios["likely"]["expense_eur"],scenarios["conservative"]["expense_eur"])
        for s in scenarios.values():
            self.assertEqual(s["expense_eur"],s["rent_eur"]+s["fees_eur"]+s["utilities_eur"])
        self.assertFalse(band["confirmed"])

    def test_fin08_planning_reprices_and_preserves_manual(self):
        p=self.plan("selestat")
        estimate=researched_stay_estimate(p,6.3,7.1)
        self.assertEqual(estimate["components"]["rent"]["amount_brl"],19404)
        self.assertEqual(researched_stay_estimate(p,7,7.1)["components"]["rent"]["amount_brl"],21560)
        away={**p,"assignments":{"2027-10-02":"paris"}}
        self.assertEqual(researched_stay_estimate(away,6.3,7.1)["components"]["rent"],estimate["components"]["rent"])
        changed={**p,"total_days":58}
        self.assertEqual(researched_stay_estimate(changed,6.3,7.1)["components"]["rent"]["amount_brl"],16632)
        manual=researched_stay_estimate(p,6.3,7.1,manual_components={"housing"})
        self.assertNotIn("rent",manual["components"])
        self.assertIsNone(manual["deposit"])

    def test_replacement_stress_and_small_sample_dispersion(self):
        from housing_finance_model import planning_housing_band,planning_housing_reference
        from stay_financial_projection import housing_planning_summary
        research=load_research(include_candidates=True)
        evidence=project_housing_evidence(research=research)
        for base in ("selestat","colmar","metz","strasbourg","mulhouse"):
            w=housing_window(self.plan(base))
            rows=housing_finance_options(w,research,evidence,load_rec06())
            p=planning_housing_reference(base,w,rows,evidence,eur_fx=6.3,chf_fx=7.1)
            band=planning_housing_band(p,w)
            s=band["scenarios"]
            if base in ("selestat","colmar"):
                self.assertEqual(band["replacement"]["count"],2)
                self.assertGreater(s["conservative"]["expense_eur"],s["likely"]["expense_eur"])
                self.assertGreaterEqual(s["conservative"]["expense_eur"],band["replacement"]["expense_eur"])
            if base in ("metz","strasbourg"):
                self.assertLess(s["economy"]["rent_eur"],s["conservative"]["rent_eur"])
            if base=="mulhouse":
                self.assertTrue(band["rent_dispersion_supported"])
                self.assertGreater(s["conservative"]["expense_eur"],s["likely"]["expense_eur"])
            self.assertGreaterEqual(band["replacement"]["count"],1)
            summary=housing_planning_summary(base,w,rows,evidence,6.3,7.1)
            self.assertAlmostEqual(float(summary["expense_brl"]),float(s["likely"]["expense_eur"])*6.3,places=1)
