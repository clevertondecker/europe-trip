"""REC12A: verify the effective change without weakening qualification."""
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


class Rec12aRecoveryTest(unittest.TestCase):
    def test_reused_composition_and_effective_gain(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/rec12a_priority_recovery_2026_12.json").read_text(encoding="utf-8"))
        entry = manifest["admissions"][0]
        key = ("dijon", "obernai")
        live = load_rec06()
        row = live["by_pair"][key]
        self.assertEqual(row, entry["record"])
        self.assertEqual(entry["original"]["source_crosscheck"]["status"], "pending")
        self.assertEqual(row["duration_min"], 196)
        detail = composed_rail_detail(row)
        self.assertEqual([l["capture_id"] for l in detail["legs"]], entry["capture_ids"])
        self.assertEqual([c["wait_min"] for c in detail["connections"]], [29])
        self.assertFalse(row["return_verified"])
        self.assertFalse(row["valid_for_2027"])
        self.assertFalse(detail["operation_verified"])
        prior = deepcopy(live)
        prior["by_pair"][key] = entry["original"]
        discovery = build_exploration_discovery()
        research = load_research(include_candidates=True)
        interests, scope = example_scope(discovery)
        def evaluate(overlay):
            result = recommend_bases(interests, scope, discovery=discovery,
                research=research, projection_options={"rec06_overlay": overlay})
            return {c["base_id"]: c for c in result["candidates"]}
        before, after = evaluate(prior), evaluate(live)
        def assessed(cities):
            return {(b,d) for b,c in cities.items() for d in assessed_ids(c["qualification"])}
        self.assertEqual(assessed(after) - assessed(before), {key})
        self.assertFalse(assessed(before) - assessed(after))
        c = after["dijon"]
        self.assertEqual(classify_evidence(c["evidence"]["obernai"],
            c["qualification"], "obernai")["level"], "C")
        self.assertFalse(c["evidence"]["obernai"]["comparison_minimum_eligible"])
        self.assertNotIn("obernai", c["qualification"]["must_pending_ids"])
        self.assertIn("interlaken", c["qualification"]["must_pending_ids"])
        print("REC12A_RESULT", json.dumps({"before": len(assessed(before)),
            "after": len(assessed(after)), "dijon_category": c["qualification"]["category"],
            "dijon_pending": c["qualification"]["must_pending_ids"]}), flush=True)
