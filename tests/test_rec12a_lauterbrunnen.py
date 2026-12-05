"""REC12A: named-endpoint secondary summaries stay indicative, with isolated delta."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import load_rec06
from rec11_evidence_model import classify_evidence
from tools.audit_rec12_recommendations import example_scope, assessed_ids
from trip01_supplemental_discovery import build_exploration_discovery


class Rec12aLauterbrunnenTest(unittest.TestCase):
    def test_live_projection_and_indicative_delta(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/rec12a_lauterbrunnen_2026_12.json").read_text(encoding="utf-8"))
        expected = {("colmar", "lauterbrunnen"): 213,
                    ("strasbourg", "lauterbrunnen"): 245,
                    ("saint_louis", "lauterbrunnen"): 164}
        live = load_rec06()
        prior = deepcopy(live)
        for entry in manifest["admissions"]:
            row = entry["record"]
            key = row["base_id"], row["destination_id"]
            self.assertEqual(row, live["by_pair"][key])
            self.assertEqual(row["duration_min"], expected[key])
            self.assertEqual(row["kind"], "secondary_rail_summary")
            self.assertIsNone(row["service_date"])
            self.assertNotIn("source_crosscheck", row)
            self.assertFalse(entry["secondary_context"]["accepted_for_crosscheck"])
            self.assertFalse(entry["operation_verified"])
            self.assertFalse(row["return_verified"])
            self.assertFalse(row["valid_for_2027"])
            del prior["by_pair"][key]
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
        self.assertEqual(assessed(after) - assessed(before), set(expected))
        self.assertFalse(assessed(before) - assessed(after))
        for b,d in expected:
            c = after[b]
            self.assertEqual(classify_evidence(c["evidence"][d], c["qualification"], d)["level"], "C")
            self.assertEqual(c["evidence"][d]["display_min"], expected[b,d])
        print("REC12A_LAUTERBRUNNEN_RESULT", json.dumps({
            "before": len(assessed(before)), "after": len(assessed(after)),
            "categories": {b: after[b]["qualification"]["category"] for b,d in expected}
        }), flush=True)
