"""DATA50B1: reviewed compositions must close exactly the documented route gaps."""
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
    def test_effective_gain(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/data50b1_rail_admissions_2026_12.json").read_text(encoding="utf-8"))
        expected = {("reims", "obernai"): (167, [24, 23]),
                    ("kehl", "interlaken"): (238, [17, 22])}
        self.assertEqual(len(manifest["admissions"]), len(expected))
        live = load_rec06()
        # Freeze this round before the subsequent DATA50B1A admission.
        later = live["by_pair"].pop(("nancy", "interlaken"))
        self.assertEqual(later, manifest["deferred"][0]["record"])
        before_overlay = deepcopy(live)
        found = set()
        for entry in manifest["admissions"]:
            record = entry["record"]
            key = (record["base_id"], record["destination_id"])
            self.assertIn(key, expected)
            self.assertNotIn(key, found)
            found.add(key)
            row = live["by_pair"][key]
            self.assertEqual(row, record)
            if entry["original"] is not None:
                self.assertEqual(entry["original"]["source_crosscheck"]["status"], "pending")
            self.assertEqual(row["duration_min"], expected[key][0])
            detail = composed_rail_detail(row)
            self.assertEqual([l["capture_id"] for l in detail["legs"]], entry["capture_ids"])
            self.assertEqual([c["wait_min"] for c in detail["connections"]], expected[key][1])
            self.assertFalse(row["valid_for_2027"] or row["return_verified"] or detail["operation_verified"])
            if key == ("kehl", "interlaken"):
                self.assertEqual(entry["original"]["destination_station"], "Interlaken Ost")
                self.assertEqual(row["destination_station"], "Interlaken West")
            if entry["original"] is None:
                del before_overlay["by_pair"][key]
            else:
                before_overlay["by_pair"][key] = entry["original"]
        self.assertEqual(found, set(expected))
        self.assertEqual(len(manifest["deferred"]), 1)
        deferred = manifest["deferred"][0]
        self.assertEqual((deferred["record"]["base_id"], deferred["record"]["destination_id"]),
                         ("nancy", "interlaken"))
        self.assertNotIn(("nancy", "interlaken"), live["by_pair"])
        self.assertEqual(deferred["record"]["duration_min"], 296)
        self.assertEqual([c["id"] for c in deferred["captures"]], deferred["capture_ids"])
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
        self.assertEqual(assessed(after) - assessed(before), set(expected))
        self.assertFalse(assessed(before) - assessed(after))
        for b, d in expected:
            c = after[b]
            self.assertEqual(classify_evidence(c["evidence"][d], c["qualification"], d)["level"], "C")
            self.assertFalse(c["evidence"][d]["comparison_minimum_eligible"])
            self.assertNotIn(d, c["qualification"]["must_pending_ids"])
        for b in after:
            if b not in {key[0] for key in expected}:
                self.assertEqual(before[b]["qualification"], after[b]["qualification"], b)
        print("DATA50B1_ADMISSION", json.dumps({"before": len(assessed(before)),
            "after": len(assessed(after)), "categories": {b: {"before": before[b]["qualification"]["category"],
            "after": after[b]["qualification"]["category"], "must_pending": after[b]["qualification"]["must_pending_ids"]}
            for b, _ in expected}}), flush=True)


if __name__ == "__main__":
    unittest.main()
