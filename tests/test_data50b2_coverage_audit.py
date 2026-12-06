"""Verify the diagnostic against the live canonical coverage projection."""
import json
import unittest
from copy import deepcopy
from tools.data50b2_coverage_audit import BASES, report
from tools.audit_rec12_recommendations import MUST, INTERESTED
from ux132_research_coverage_model import build_coverage_view
from ux133a_coverage_model import scope_rail
from rec06_base_research_model import current_projection_options

class Data50b2CoverageTest(unittest.TestCase):
    def test_canonical_scope_parity_and_read_only(self):
        view = build_coverage_view(projection_options=current_projection_options())
        before = deepcopy(view)
        for ids in ([*MUST, *INTERESTED], [r["id"] for r in view["destinations"]]):
            result = report(view, ids)
            expected = scope_rail(view, BASES, ids)
            self.assertEqual(result["global"], expected["global"])
            self.assertEqual({r["id"] for r in result["bases"]}, set(BASES))
            for row in result["bases"]:
                original = next(r for r in expected["bases"] if r["id"] == row["id"])
                self.assertEqual({k: row[k] for k in original}, original)
                self.assertEqual(len(row["cells"]), len(ids))
                self.assertEqual(sum(c["category"] == "no_time" for c in row["cells"]), row["missing"])
                self.assertLessEqual(row["usable_rail_count"], row["timed"])
                self.assertGreaterEqual(row["additional_needed"], 0)
            print("DATA50B2_BASELINE", json.dumps(result, ensure_ascii=False), flush=True)
        self.assertEqual(view, before)
        for invalid in ([], ["unknown"], [MUST[0], MUST[0]]):
            with self.assertRaises(ValueError):
                report(view, invalid)
