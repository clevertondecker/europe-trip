"""FIN07A/C: public reference replay, no private plan or bookings."""
import unittest
from copy import deepcopy
from decimal import Decimal
from unittest.mock import patch

from data_model import load_data
from trip_plan_model import new_plan
from route_budget_model import current_itinerary_projection,itinerary_projection_inputs,route_budget_projection
from stay_financial_projection import researched_stay_estimate,_billing_months
from financial_dashboard_model import dashboard_projection
from financial_comparison_model import compare_route_estimates


class StayProjectionTests(unittest.TestCase):
    def setUp(self):
        self.data=load_data()
        self.plan=new_plan(base="metz")

    def test_real_catalogue_and_reconciled_combined_projection(self):
        p=self.plan
        before=deepcopy(p)
        report=current_itinerary_projection(self.data,False,p,eur_fx=6.3,
                    use_researched_stay=True,use_researched_italy=True,target=70000)
        self.assertEqual(p,before)
        self.assertEqual(report["stay_estimate_coverage"],"partial")
        rows={x["key"]:x for x in report["rows"]}
        self.assertEqual(rows["groceries"]["amount_brl"],Decimal("5567.37")) # 883.71 EUR x 6.3
        self.assertEqual(rows["transport"]["amount_brl"],Decimal("1735.02")) # 3 civil months x 2 x 45.9 x 6.3
        self.assertEqual(rows["groceries"]["decision_origin"],"automatic")
        self.assertIsNone(rows["groceries"]["delta_brl"])
        self.assertEqual(sum(x["amount_brl"] for x in rows.values() if x["amount_brl"] is not None),report["partial_total_brl"])
        self.assertIsNone(report["partial_difference_to_target_brl"])
        self.assertEqual(dashboard_projection(report)["total_brl"],report["partial_total_brl"])
        other=current_itinerary_projection(self.data,False,p,use_researched_stay=True,eur_fx=6.3,target=60000)
        target=current_itinerary_projection(self.data,False,p,use_researched_stay=True,eur_fx=6.3,target=70000)
        self.assertEqual(other["partial_total_brl"],target["partial_total_brl"])
        self.assertIsNone(compare_route_estimates(other,target)["partial_delta_brl"])

    def test_billing_and_base_scope(self):
        self.assertIsNone(_billing_months({"checkin":"2027-09-19","checkout":"2027-11-17"}))
        self.assertEqual(_billing_months({"checkin":"2027-09-19","checkout":"2027-11-19"}),2)
        for base in ("metz","strasbourg","mulhouse","colmar"):
            p={**self.plan,"base_city":base}
            result=researched_stay_estimate(p,6.3,7.1)
            self.assertEqual(result["scope"]["base_id"],base)
            self.assertEqual(result["components"]["groceries"]["amount_brl"],5567.37)
            self.assertEqual(result["components"]["transport"]["coverage"],"partial")
            self.assertIsNone(result["components"]["housing_fees"]["amount_brl"])
        foreign=researched_stay_estimate({**self.plan,"base_city":"freiburg"},6.3,7.1)
        self.assertIsNone(foreign["components"]["groceries"]["amount_brl"])
        self.assertNotIn("groceries",foreign["historical_fallback"])
        self.assertEqual(foreign["components"]["transport"]["coverage"],"partial")

    def test_missing_evidence_preserves_generic_french_fallback(self):
        with patch("stay_financial_projection._housing",side_effect=ValueError("fixture")), patch(
                "stay_financial_projection._food",side_effect=ValueError("fixture")),patch(
                "stay_financial_projection._transport",side_effect=ValueError("fixture")):
            report=current_itinerary_projection(self.data,False,self.plan,use_researched_stay=True)
        legacy=current_itinerary_projection(self.data,False,self.plan)
        self.assertEqual(report["partial_total_brl"],legacy["partial_total_brl"])
        rows={x["key"]:x for x in report["rows"]}
        self.assertEqual(rows["rent"]["decision_origin"],"historical")
        self.assertEqual(rows["rent"]["coverage"],"partial")
        self.assertIsNone(rows["housing_fees"]["amount_brl"])

    def test_scope_revalidated_in_direct_projection(self):
        basis,kw=itinerary_projection_inputs(self.data,False,self.plan,use_researched_stay=True)
        with self.assertRaises(ValueError):
            route_budget_projection({**self.plan,"base_city":"colmar"},basis,**kw)
        with self.assertRaises(ValueError):
            route_budget_projection(self.plan,basis)

    def test_explicit_adoptions_precede_automatic_components(self):
        from financial_adoption_model import adopt_housing,adopt_food,decisions
        from tests.test_fin06b_financial_adoption import housing_fixture
        p=self.plan
        state={"rec03a_identity":"fin07c-fixture"}
        adopt_housing(state,p,housing_fixture(p))
        adopt_food(state,p,groceries_eur_day=20,use_budget_dining=False,outings=2,spend=40,eur_fx=6.3)
        saved=decisions(state,p)
        before=deepcopy((state,p))
        report=current_itinerary_projection(self.data,False,p,use_researched_stay=True,adoptions=saved)
        self.assertEqual(tuple(report["stay_automatic_keys"]),("transport",))
        self.assertEqual((state,p),before)
        self.assertEqual(report["adoption_status"]["food"]["state"],"adopted")
        self.assertEqual(report["adoption_status"]["housing"]["state"],"adopted")
