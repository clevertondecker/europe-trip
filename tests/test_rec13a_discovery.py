"""REC13A: discovery can surface incomplete candidates without altering REC10."""
from copy import deepcopy
from unittest import TestCase
from base_recommendation_model import evaluate_matrix
from rec13a_discovery_model import project_discovery, VISIBLE_GROUPS
from test_rec02_recommendation import fixture

class DiscoveryPotentialTest(TestCase):
    def test_fourteen_of_fifteen_missing_mandatory(self):
        ids = [str(i) for i in range(15)]
        result = evaluate_matrix(fixture({"good": {d: 60 for d in ids[:-1]},
                                          "all": {d: 60 for d in ids}},
                                         {ids[-1]: "must_visit"}))
        before = deepcopy(result)
        p = project_discovery(result)
        row = p["by_base"]["good"]
        self.assertEqual(row["strict_category"], "insufficient")
        self.assertEqual(row["group"], "strong")
        self.assertEqual(row["research_gaps"], [{"destination_id": ids[-1],
            "priority": "must_visit", "reason": "unknown", "mandatory": True}])
        self.assertTrue(row["research_may_change_strict_qualification"])
        self.assertIn("good", p["recovered_ids"])
        self.assertEqual(result, before)
        self.assertFalse(p["official_plan_modified"])

    def test_thresholds_and_robust_long(self):
        scope = {str(i): None for i in range(10)}
        rows = {"scope": scope, "thin": {"0": 30},
                "half": {str(i): 30 for i in range(5)},
                "strong": {str(i): 30 for i in range(8)},
                "long": {str(i): 240 for i in range(6)},
                "uncertain": {str(i): 240 for i in range(5)},
                "complete": {str(i): 30 for i in range(10)}}
        result = evaluate_matrix(fixture(rows, {"9": "must_visit"}))
        p = project_discovery(result)
        self.assertEqual({b:r["group"] for b,r in p["by_base"].items()},
                         {"scope":"insufficient", "thin":"insufficient", "half":"promising",
                          "strong":"strong", "long":"low", "uncertain":"alternative",
                          "complete":"recommended"})
        self.assertEqual(p["by_base"]["scope"]["observed_proximity"], None)
        self.assertFalse(p["by_base"]["long"]["research_may_change_strict_qualification"])
        self.assertEqual(set(sum(p["groups"].values(), [])), set(rows))
        self.assertEqual(p, project_discovery(evaluate_matrix(fixture(dict(reversed(list(rows.items()))),
                                                                 {"9": "must_visit"}))))

    def test_disputed_and_local_not_gaps_of_same_kind(self):
        m = fixture({"a":{"x":"local", "y":60, "z":None, "w":None}}, {"z":"must_visit"})
        m["evidence"]["cells"]["a","y"]["data26c_quality_review"] = {
            "modality_status":"rail_summary", "selected_summary_reproduced":False}
        m["evidence"]["cells"]["a","w"]["village_connection"] = {"segments":[{"minimum_min":10}]}
        p = project_discovery(evaluate_matrix(m))["by_base"]["a"]
        self.assertEqual(p["assessed_count"], 1)
        self.assertEqual(p["research_gaps"][0]["destination_id"], "z")
        self.assertEqual({r["destination_id"]:r["reason"] for r in p["research_gaps"]},
                         {"z":"unknown","y":"disputed","w":"partial"})

    def test_real_scope_audit(self):
        import json
        from tools.audit_rec13a_discovery import run
        p = run()
        self.assertEqual(len(p["by_base"]), 34)
        self.assertEqual(len(p["priorities"]), 13)
        self.assertEqual(sum(map(len,p["groups"].values())),34)
        self.assertEqual(p["new_visible_count"], sum(len(p["groups"][g]) for g in VISIBLE_GROUPS))
        self.assertGreaterEqual(p["new_visible_count"], p["old_visible_count"])
        self.assertFalse(p["no_longer_featured_ids"])
        print("REC13A_DISCOVERY " + json.dumps(p, ensure_ascii=False, sort_keys=True))
