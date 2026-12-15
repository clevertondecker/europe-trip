import unittest
from copy import deepcopy
import json

from tools.base04c_finance_inventory import (
    load_triage, scoped_payload, produce_inventory, window, HOUSING_PATH, CANDIDATES,
)
from data26a_housing_evidence_model import project_housing_evidence
from base04b_research_comparison_model import research_catalog


class Base04CFinanceInventoryTest(unittest.TestCase):
    def test_historical_scope_and_windows(self):
        data=load_triage()
        self.assertEqual(len(data["listing_rows"]),26)
        self.assertEqual(sum(v is not None for s in data["window_series"] for v in s["values"].values()),21)
        self.assertEqual(window(49)["checkout"],"2027-11-11")
        with self.assertRaises(ValueError):
            window(30)

    def test_existing_contract_no_invented_components(self):
        original=json.loads(HOUSING_PATH.read_text(encoding="utf-8"))
        before=deepcopy(original)
        scoped=scoped_payload(original,load_triage())
        self.assertEqual(original,before)
        candidates=[r for r in scoped["candidates"] if r["base_id"] in CANDIDATES]
        self.assertEqual(len(candidates),26)
        self.assertEqual(sum(len(r.get("planning_observations",[])) for r in candidates),1)
        self.assertTrue(all(r["quote_total"] is None and r["deposit"] is None for r in candidates))
        result=project_housing_evidence(scoped,research=research_catalog())
        self.assertFalse(set(CANDIDATES)&set(result["quotes"]["by_base"]))

    def test_public_reference_coverage_without_qualification(self):
        from tools.base04c_finance_inventory import research_reference_coverage
        r=research_reference_coverage()
        self.assertEqual(r["directional_rail_reference_count"],28)
        self.assertEqual(r["additional_pass_reference_count"],5)
        self.assertEqual(r["conditional_group_day_reference_eur"],40)
        self.assertIsNone(r["complete_outing_basket_cost_eur"])
        self.assertEqual(r["couple_basket_reference_count"],7)
        self.assertEqual(r["menu_reference_count"],11)
        self.assertEqual(r["local_store_count"],5)
        self.assertTrue(r["airport_shuttle_reference_available"])
        self.assertIsNone(r["net_savings_eur"])
        self.assertFalse(r["official_plan_supported"])
        self.assertEqual(r["candidates"]["benfeld"]["published_rail_bilateral_destinations"],["strasbourg"])
        self.assertEqual(r["candidates"]["rouffach"]["published_rail_bilateral_destinations"],[])
        for b in ("barr","chatenois"):
            self.assertTrue(r["candidates"][b]["local_store_confirmed"])
            self.assertEqual(r["candidates"][b]["grocery_reference_count"],0)
        for b in CANDIDATES:
            self.assertEqual(r["candidates"][b]["full_housing_quote_count"],0)
            self.assertEqual(r["candidates"][b]["complete_transfer_quote_count"],0)
            self.assertFalse(r["candidates"][b]["walking_access_verified"])

    def test_transfer_reference_scope_and_reject_promoted_cost(self):
        from tools.base04c_finance_inventory import transfer_reference_coverage, TRIAGE
        data=json.loads((TRIAGE.parent/"base04c_transfer_round7_2026_12.json").read_text(encoding="utf-8"))
        result=transfer_reference_coverage(data)
        self.assertEqual(result["route_reference_count"],7)
        self.assertEqual(result["dated_price_reference_count"],5)
        self.assertEqual(result["shuttle_recheck_count"],1)
        self.assertEqual(result["taxi_reference_count"],2)
        self.assertEqual(result["baggage_policy_reference_count"],3)
        self.assertEqual(result["complete_transfer_quote_count"],0)
        self.assertIsNone(result["net_savings_eur"])
        for field,value in (("full_transfer_cost",0),("connection_margin_verified",True)):
            bad=deepcopy(data)
            bad["base_access"][0][field]=value
            with self.assertRaises(ValueError):
                transfer_reference_coverage(bad)
        bad=deepcopy(data)
        bad["price_references"].append(deepcopy(bad["price_references"][0]))
        with self.assertRaises(ValueError):
            transfer_reference_coverage(bad)

    def test_canonical_finance_no_promotion(self):
        result=produce_inventory()
        self.assertEqual(len(result["windows"]),5)
        self.assertEqual(result["official_admission_count"],0)
        for w in result["windows"].values():
            self.assertTrue(w["existing_rows_identical"])
            for b in CANDIDATES:
                r=w["bases"][b]
                self.assertIsNone(r["planning_reference_kind"])
                self.assertFalse(r["same_scope_groups"])
                self.assertEqual(r["complete_applicable_stay_count"],0)
        self.assertTrue(result["candidates"]["benfeld"]["paris_sample"]["all_dates_within_sampled_limit"])
        self.assertFalse(result["candidates"]["benfeld"]["paris_sample"]["eligibility_certified"])


if __name__=="__main__":
    unittest.main()
