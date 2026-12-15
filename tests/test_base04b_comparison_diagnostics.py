import unittest

from base04b_candidate_evidence_model import DATES, load_candidate_evidence
from base04b_comparison_diagnostics import diagnostic_projection, public_diagnostic


class Base04BComparisonTest(unittest.TestCase):
    def test_common_subset_and_distinct_evidence_lanes(self):
        snapshot=load_candidate_evidence()
        ids=["paris","colmar","strasbourg"]
        comparison={"base_ids":["colmar"]}
        cells={
            ("colmar","paris"):{"category":"reference_only","display_min":120,
              "selected_duration":{"duration_kind":"published_route_minimum"}},
            ("colmar","colmar"):{"category":"local","display_min":None},
            ("colmar","strasbourg"):{"category":"reference_only","display_min":60,
              "status":"crosscheck_pending"},
        }
        d=diagnostic_projection(comparison,{"cells":cells},snapshot,ids)
        old=d["existing"]["colmar"]
        self.assertEqual(old["denominator"],3)
        self.assertEqual(old["minimum_reference"]["at_most_minutes"]["120"],1)
        self.assertEqual(old["local_ids"],["colmar"])
        self.assertEqual(old["pending_ids"],["strasbourg"])
        self.assertEqual(len(d["candidates"]),5)
        for new in d["candidates"].values():
            self.assertEqual(new["denominator"],3)
            self.assertFalse(new["ranking_eligible"])
            self.assertFalse(new["official_plan_supported"])
            self.assertEqual(new["by_date"][DATES[0]]["outbound"]["denominator"],3)
        self.assertFalse(d["mixed_evidence_ranking"])
        with self.assertRaises(ValueError):
            diagnostic_projection(comparison,{"cells":cells},snapshot,ids[:-1])

    def test_public_projection_34_plus_five(self):
        result=public_diagnostic()
        self.assertEqual(len(result["destination_ids"]),68)
        self.assertEqual(len(result["existing"]),34)
        self.assertEqual(len(result["candidates"]),5)
        for b in result["existing"].values():
            self.assertEqual(b["denominator"],68)
            self.assertEqual(len(b["status_by_destination"]),68)
            self.assertEqual(sum(b[k]["count"] for k in ("minimum_reference","dated_or_option_reference",
                "integral_nonrail_reference"))+len(b["local_ids"])+len(b["pending_ids"]),68)
        self.assertTrue(result["candidates"]["benfeld"]["paris"]["all_dates_within_sampled_limit"])
        self.assertFalse(result["candidates"]["benfeld"]["paris"]["eligibility_certified"])


if __name__=="__main__":
    unittest.main()
