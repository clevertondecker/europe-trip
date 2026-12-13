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
        self.assertGreater(rows["groceries"]["amount_brl"],0)
        self.assertIn("FIN09A",rows["groceries"]["detail"])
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
            self.assertGreater(result["components"]["groceries"]["amount_brl"],0)
            self.assertEqual(result["components"]["transport"]["coverage"],"partial")
            self.assertGreater(result["components"]["housing_fees"]["amount_brl"],0)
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
        from rec08_economic_comparison_model import housing_window
        from data_model import get_scenario
        from unified_budget import resolve_french_budget
        tax=resolve_french_budget(get_scenario(self.data,p["budget_scenario"]),False)["reference_tax_provision_brl"]
        adopt_housing(state,p,housing_fixture(p),tax)
        adopt_food(state,p,base_id=p["base_city"],window=housing_window(p),scenario_id=p["budget_scenario"],
                   groceries_eur_day=20,use_budget_dining=False,outings=2,spend=40,fx=6.3)
        saved=decisions(state,p)
        before=deepcopy((state,p))
        report=current_itinerary_projection(self.data,False,p,use_researched_stay=True,adoptions=saved)
        self.assertEqual(tuple(report["stay_automatic_keys"]),("transport",))
        self.assertEqual((state,p),before)
        self.assertEqual(report["adoption_status"]["food"]["state"],"adopted")
        self.assertEqual(report["adoption_status"]["housing"]["state"],"adopted")


    def test_dated_outing_preserves_food_until_incremental_cost_is_known(self):
        p=self.plan
        a=researched_stay_estimate(p,6.3,7.1)
        # Saturday inside the base window.
        changed={**p,"assignments":{"2027-09-25":"paris"}}
        b=researched_stay_estimate(changed,6.3,7.1)
        self.assertEqual(a["components"]["groceries"]["amount_brl"],b["components"]["groceries"]["amount_brl"])
        self.assertEqual(a["components"]["dining"]["amount_brl"],b["components"]["dining"]["amount_brl"])
        self.assertIn("2027-09-25",b["scope"]["away_days"])
        with self.assertRaises(ValueError):
            current_itinerary_projection(self.data,False,changed,stay_estimate=a)

    def test_public_structured_housing_utilities_deposit_and_fee_overlap(self):
        from stay_financial_projection import _housing
        from tests.test_fin06b_financial_adoption import housing_fixture
        from rec08_economic_comparison_model import housing_window
        p=self.plan
        row=housing_fixture(p)["row"]
        # Synthetic exact-scope documentary record, not a private adoption.
        # Reuse FIN02 calculations with one qualified alternative.
        with patch("stay_financial_projection.housing_finance_options",return_value=[row]):
            rent,fees,utilities,deposit=_housing(p,housing_window(p),6.3,7.1)
            self.assertEqual(rent["amount_brl"],12600)
            self.assertEqual(utilities["amount_brl"],126)
            self.assertEqual(fees["amount_brl"],1134)
            self.assertIn("cleaning_fee",[p["unit"] for p in fees["provenance"]])
            self.assertEqual(deposit["amount_brl"],3150)
            report=current_itinerary_projection(self.data,False,p,use_researched_stay=True,eur_fx=6.3)
        ledger={x["key"]:x for x in report["rows"]}
        self.assertEqual(ledger["rent"]["amount_brl"],Decimal("12600"))
        self.assertEqual(ledger["utilities"]["amount_brl"],Decimal("126"))
        self.assertEqual(ledger["housing_fees"]["amount_brl"],Decimal("1134"))
        self.assertEqual(report["deposit_brl"],Decimal("3150"))
        self.assertEqual(ledger["covered_fees"]["amount_brl"],Decimal("-189.00"))
        self.assertEqual(sum(x["amount_brl"] for x in ledger.values() if x["amount_brl"] is not None),
                         report["partial_total_brl"])

    def test_app_consumer_handles_null_stay_components(self):
        from streamlit.testing.v1 import AppTest
        script="""
from route_budget_model import itinerary_projection_inputs
from route_budget_ui import render_route_budget
from data_model import load_data
from trip_plan_model import new_plan
data=load_data()
plan=new_plan(base="metz")
from unittest.mock import patch
from stay_financial_projection import _unknown
unknown=_unknown("Encargos sem evidência na fixture")
with patch("stay_financial_projection._housing",return_value=(unknown,unknown,unknown,None)):
    basis,kw=itinerary_projection_inputs(data,False,plan,use_researched_stay=True)
render_route_budget(data,False,plan,result=basis,composition=kw["composition"],target=70000)
"""
        app=AppTest.from_string(script,default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        ledgers=[x.value for x in app.dataframe if "Valor considerado" in x.value.columns]
        self.assertTrue(ledgers)
        self.assertIn("A pesquisar",list(ledgers[0]["Valor considerado"]))
