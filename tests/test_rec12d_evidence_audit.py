"""Real REC12D1 audit on the public basket; calculated, not fixed winner."""
import json
import unittest
from copy import deepcopy
from tools.audit_rec12d_evidence import audit
from tools.audit_rec12_recommendations import example_scope
from trip01_supplemental_discovery import build_exploration_discovery
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import current_projection_options


class Rec12dAuditTest(unittest.TestCase):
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
        self.assertEqual(result,before)
        print("REC12D1_AUDIT "+json.dumps(report,ensure_ascii=False,separators=(",",":")))
