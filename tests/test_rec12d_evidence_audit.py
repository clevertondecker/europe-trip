"""Real REC12D1 audit on the public basket; calculated, not fixed winner."""
import json
import unittest
from copy import deepcopy
from tools.audit_rec12d_evidence import audit, comparison_gate
from tools.audit_rec12_recommendations import example_scope
from trip01_supplemental_discovery import build_exploration_discovery
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import current_projection_options


class Rec12dAuditTest(unittest.TestCase):
    def test_documentary_completion_is_not_comparability(self):
        self.assertEqual(comparison_gate({"indicative":3}),"semantic_review_required")
        self.assertEqual(comparison_gate({"indicative":2,"local":1}),"local_access_unknown")
        self.assertEqual(comparison_gate({"indicative":2,"corridor_context":1}),"context_only")
        self.assertEqual(comparison_gate({"indicative":2,"unknown":1}),"missing_or_unusable")

    def test_public_basket(self):
        discovery=build_exploration_discovery()
        interests,scope=example_scope(discovery)
        result=recommend_bases(interests,scope,discovery=discovery,
            research=load_research(include_candidates=True),projection_options=current_projection_options())
        before=deepcopy(result)
        report=audit(result)
        self.assertEqual(report["base_count"],34)
        self.assertEqual(report["destination_count"],13)
        self.assertEqual(len(report["rows"]),102)
        self.assertGreater(report["outside_matrix_queries"],0)
        self.assertEqual(sum(report["outside_matrix_statuses"].values()),report["outside_matrix_queries"])
        for row in report["rows"]:
            self.assertEqual(sum(row["before"].values()),row["required_occurrences"])
            self.assertEqual(sum(row["after"].values()),row["required_occurrences"])
        self.assertFalse(report["ranking_modified"])
        self.assertEqual(report["comparison_assessment"],"not_performed")
        self.assertEqual(sum(report["comparison_gate_counts"].values()),len(report["groups"]))
        self.assertTrue(all(not g["operationally_confirmed"] for g in report["groups"]))
        self.assertTrue(any(r["status"]=="recovered_reference" and r["source_url"]
                            and "duration_kind" in r and "comparability" in r for r in report["references"]))
        self.assertTrue(all(set(g["competitive_bases"]) <= set(g["affected_bases"])
                            for g in report["research_gaps"]))
        from tools.audit_rec12_recommendations import proximity_sensitivity
        sensitivity = proximity_sensitivity(result)
        self.assertFalse(sensitivity["policy_changed"])
        self.assertEqual(sensitivity["category_changes"]["120"],[])
        self.assertEqual(len(sensitivity["rows"]),34)
        self.assertEqual(result,before)
        print("REC12B_SENSITIVITY "+json.dumps(sensitivity,ensure_ascii=False,separators=(",",":")))
        print("REC12D1_AUDIT "+json.dumps({k:v for k,v in report.items() if k!="references"},ensure_ascii=False,separators=(",",":")))
