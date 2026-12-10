"""Run DATA52 baseline against real versioned producers in the normal CI."""
import unittest
from tools.audit_data52_finalists import BASES, run, summary
from tools.audit_data51a_decision_readiness import encode


class Data52BaselineTest(unittest.TestCase):
    def test_public_baseline_and_scope(self):
        report = run(revision="ci")
        self.assertEqual(set(report["cities"]), set(BASES))
        self.assertEqual(report["scope"], "anonymous_public_REC12")
        self.assertEqual(len(report["priorities"]), 13)
        self.assertEqual(report["stay"]["nights"], 59)
        self.assertEqual(report["stay"]["checkin"], "2027-09-19")
        self.assertEqual(report["stay"]["checkout"], "2027-11-17")
        self.assertFalse(report["official_plan_modified"])
        self.assertFalse(report["valid_for_2027"])
        for base, city in report["cities"].items():
            d = city["documentary"]
            self.assertEqual(d["nonlocal"] + d["local"], 13)
            self.assertLessEqual(d["bilateral_qualified"], d["inbound_qualified"])
            self.assertLessEqual(d["bilateral_qualified"], d["outbound_qualified"])
            self.assertEqual(set(city["fare_status"]), set(report["stay"]["destination_ids"]))
            self.assertEqual(len(city["logistics_details"]), 13)
        pairs = [(r["origin_id"], r["destination_id"])
                 for r in report["pending_documentary_pairs"]]
        self.assertEqual(len(pairs), len(set(pairs)))
        self.assertTrue(all(a != b and (a in BASES or b in BASES) for a,b in pairs))
        for row in report["pending_documentary_pairs"]:
            self.assertEqual(row["requires_new_strategy"], bool(row["prior_attempts"]))
        print("DATA52_BASELINE " + encode(summary(report)))
