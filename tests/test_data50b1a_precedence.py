"""DATA50B1A: isolate the Nancy precedence issue without admitting evidence."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from rec06_base_research_model import load_rec06
from rec10_recommendation_policy import time_evidence_disputed, usable_time
from test_data37_reconciliation import projection_context

AUDITS = Path(__file__).resolve().parents[1] / "docs/audits"


class Data50b1aPrecedenceTest(unittest.TestCase):
    def test_nancy_deferred_candidate_does_not_reconcile_data26c(self):
        # A diagnostic projection only. The deferred record is deliberately
        # not passed to REC06 validation, promoted, or used for arithmetic.
        manifest = json.loads((AUDITS / "data50b1_rail_admissions_2026_12.json").read_text())
        deferred, = manifest["deferred"]
        key = ("nancy", "interlaken")
        record = deferred["record"]
        self.assertEqual((record["base_id"], record["destination_id"]), key)
        live = load_rec06()
        self.assertNotIn(key, live["by_pair"])
        injected = deepcopy(live)
        injected["by_pair"][key] = deepcopy(record)
        calculate, _, _, _, _ = projection_context(["interlaken"])
        before = calculate(live, include_selected_duration=False)
        after = calculate(injected, include_selected_duration=False)
        self.assertEqual(set(before), set(after))
        self.assertEqual(len(before), 34)
        old = before["nancy"]["evidence"]["interlaken"]
        candidate = after["nancy"]["evidence"]["interlaken"]
        self.assertEqual(old["display_basis"], "data26c_priority_reference")
        self.assertEqual(old["display_min"], 290)
        self.assertEqual(old["published_arrival_station"], "Interlaken Ost")
        self.assertIs(old["data26c_quality_review"]["selected_summary_reproduced"], False)
        self.assertTrue(time_evidence_disputed(old))
        self.assertFalse(usable_time(old))
        self.assertEqual(candidate["rec06_reference"], record)
        self.assertEqual(candidate["display_min"], old["display_min"])
        self.assertEqual(candidate["data26c_quality_review"], old["data26c_quality_review"])
        self.assertTrue(time_evidence_disputed(candidate))
        self.assertFalse(usable_time(candidate))
        self.assertNotIn("interlaken", after["nancy"]["qualification"]["rail_ids"])
        for base in before:
            self.assertEqual(before[base]["qualification"], after[base]["qualification"], base)
            if base != "nancy":
                self.assertEqual(before[base]["evidence"], after[base]["evidence"], base)


if __name__ == "__main__":
    unittest.main()
