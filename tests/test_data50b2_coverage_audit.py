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
                if row["eligible"]:
                    self.assertEqual(row["target_timed"], (4 * row["eligible"] + 6) // 7)
                    self.assertEqual(row["additional_needed"], max(0, row["target_timed"] - row["timed"]))
                else:
                    self.assertIsNone(row["target_timed"])
                    self.assertIsNone(row["additional_needed"])
            print("DATA50B2_BASELINE", json.dumps(result, ensure_ascii=False), flush=True)
        self.assertEqual(view, before)
        for invalid in ([], ["unknown"], [MUST[0], MUST[0]]):
            with self.assertRaises(ValueError):
                report(view, invalid)

    def test_synthetic_provenance_and_disputed_time(self):
        names = [{"id": b, "name": b} for b in BASES]
        destinations = [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}]
        pairs = {}
        for base in BASES:
            pairs[base, "a"] = {"cell": {"category": "reference_only",
                "status": "crosscheck_pending", "display_min": 99,
                "source_url": "https://example.org/selected",
                "rec06_reference": {"source_url": "https://example.org/attached",
                                    "source_crosscheck": {"status": "pending"}}}, "row": {}}
            pairs[base, "b"] = {"cell": {"category": "local"}, "row": {}}
        view = {"bases": names, "destinations": destinations, "pairs": pairs}
        result = report(view, ["a", "b"])
        for row in result["bases"]:
            self.assertEqual(row["timed"], 1)
            self.assertEqual(row["eligible"], 1)
            self.assertEqual(row["usable_rail_count"], 0)
            self.assertEqual(row["disputed_timed_count"], 1)
            self.assertEqual(row["target_timed"], 1)
            cell = row["cells"][0]
            self.assertEqual(cell["selected_source_url"], "https://example.org/selected")
            self.assertEqual(cell["attached_rec06_source_url"], "https://example.org/attached")
            self.assertEqual(cell["pending_state"], "A confirmar")
        for row in report(view, ["b"])["bases"]:
            self.assertIsNone(row["target_timed"])
            self.assertIsNone(row["additional_needed"])
        del pairs[BASES[0], "a"]
        with self.assertRaises(ValueError):
            report(view, ["a", "b"])
