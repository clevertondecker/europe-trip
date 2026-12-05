"""REC12A round four: exact delta and diagnostic boundary, no policy change."""
import json
import unittest
from copy import deepcopy
from pathlib import Path
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import load_rec06
from rec11_evidence_model import classify_evidence
from tools.audit_rec12_recommendations import example_scope, assessed_ids, audit_results
from trip01_supplemental_discovery import build_exploration_discovery


class Rec12aFourthRoundTest(unittest.TestCase):
    def test_effective_delta_and_boundary(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/rec12a_fourth_round_2026_12.json").read_text(encoding="utf-8"))
        expected = {("saint_louis", "freiburg"): 51, ("saint_louis", "amsterdam"): 418}
        live = load_rec06()
        prior = deepcopy(live)
        self.assertEqual({(e["record"]["base_id"], e["record"]["destination_id"])
                          for e in manifest["admissions"]}, set(expected))
        for entry in manifest["admissions"]:
            row = entry["record"]
            key = row["base_id"], row["destination_id"]
            self.assertEqual(live["by_pair"][key], row)
            self.assertEqual(row["duration_min"], expected[key])
            self.assertFalse(entry["context"]["accepted_for_crosscheck"])
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            self.assertIsNone(row["service_date"])
            self.assertNotIn("source_crosscheck", row)
            if entry["original"] is None:
                del prior["by_pair"][key]
            else:
                self.assertEqual(entry["original"]["mode"], "noncomparable")
                prior["by_pair"][key] = entry["original"]
        discovery = build_exploration_discovery()
        interests, scope = example_scope(discovery)
        research = load_research(include_candidates=True)
        def evaluate(overlay):
            return recommend_bases(interests, scope, discovery=discovery, research=research,
                                   projection_options={"rec06_overlay": overlay})
        old, new = evaluate(prior), evaluate(live)
        def assessed(result):
            return {(c["base_id"], d) for c in result["candidates"]
                    for d in assessed_ids(c["qualification"])}
        self.assertEqual(assessed(new) - assessed(old), set(expected))
        self.assertFalse(assessed(old) - assessed(new))
        candidates = {c["base_id"]: c for c in new["candidates"]}
        for b,d in expected:
            c = candidates[b]
            self.assertEqual(classify_evidence(c["evidence"][d], c["qualification"], d)["level"], "C")
            self.assertEqual(c["evidence"][d]["display_min"], expected[b,d])
        diagnostic = audit_results(new, old)
        mulhouse = next(c for c in diagnostic["bases"] if c["base_id"] == "mulhouse")
        boundary = {r["destination_id"]: r for r in mulhouse["near_boundary_121_to_135"]}
        for d in ("riquewihr", "haut_koenigsbourg"):
            self.assertEqual(boundary[d]["minutes"], 126)
            self.assertEqual(boundary[d]["minutes_above_120"], 6)
            self.assertNotIn(d, mulhouse["near_ids"])
        self.assertFalse(diagnostic["policy_changed"])
        print("REC12A_FOURTH_RESULT", json.dumps({"before": len(assessed(old)),
            "after": len(assessed(new)), "saint_louis_category": candidates["saint_louis"]["qualification"]["category"],
            "mulhouse_near_boundary": mulhouse["near_boundary_121_to_135"]},
            ensure_ascii=False), flush=True)
