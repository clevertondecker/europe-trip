"""DATA50B1: one reviewed composition must close exactly one real route gap."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec11_evidence_model import classify_evidence
from tools.audit_rec12_recommendations import example_scope, assessed_ids
from trip01_supplemental_discovery import build_exploration_discovery


class Data50b1AdmissionTest(unittest.TestCase):
    def test_reims_obernai_effective_gain(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data50b1_rail_admissions_2026_12.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["admissions"]), 1)
        entry = manifest["admissions"][0]
        key = ("reims", "obernai")
        live = load_rec06()
        row = live["by_pair"][key]
        self.assertEqual(row, entry["record"])
        self.assertEqual(entry["original"]["source_crosscheck"]["status"], "pending")
        self.assertEqual(row["duration_min"], 167)
        detail = composed_rail_detail(row)
        self.assertEqual([l["capture_id"] for l in detail["legs"]], entry["capture_ids"])
        self.assertEqual([c["wait_min"] for c in detail["connections"]], [24, 23])
        self.assertFalse(row["valid_for_2027"] or row["return_verified"] or detail["operation_verified"])
        before_overlay = deepcopy(live)
        before_overlay["by_pair"][key] = entry["original"]
        discovery = build_exploration_discovery()
        interests, scope = example_scope(discovery)
        research = load_research(include_candidates=True)
        def evaluate(overlay):
            result = recommend_bases(interests, scope, discovery=discovery, research=research,
                                     projection_options={"rec06_overlay": overlay})
            return {c["base_id"]: c for c in result["candidates"]}
        before, after = evaluate(before_overlay), evaluate(live)
        def assessed(cities):
            return {(b, d) for b, c in cities.items() for d in assessed_ids(c["qualification"])}
        self.assertEqual(set(before), set(after))
        self.assertEqual(len(after), 34)
        self.assertEqual(assessed(after) - assessed(before), {key})
        self.assertFalse(assessed(before) - assessed(after))
        c = after["reims"]
        self.assertEqual(classify_evidence(c["evidence"]["obernai"], c["qualification"], "obernai")["level"], "C")
        self.assertFalse(c["evidence"]["obernai"]["comparison_minimum_eligible"])
        self.assertNotIn("obernai", c["qualification"]["must_pending_ids"])
        for b in after:
            if b != "reims":
                self.assertEqual(before[b]["qualification"], after[b]["qualification"], b)
        print("DATA50B1_ADMISSION", json.dumps({"before": len(assessed(before)),
            "after": len(assessed(after)), "category_before": before["reims"]["qualification"]["category"],
            "category_after": c["qualification"]["category"],
            "must_pending": c["qualification"]["must_pending_ids"]}), flush=True)


if __name__ == "__main__":
    unittest.main()
