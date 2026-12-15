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
