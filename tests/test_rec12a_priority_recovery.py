"""REC12A: verify the effective change without weakening qualification."""
import json
import unittest
from copy import deepcopy
from composed_admission_assertions import data50b1a_historical_pairs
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
        # Restore the reviewed pre-DATA50B1A references for this historical gate.
        live["by_pair"] = data50b1a_historical_pairs(self, live["by_pair"])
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

    def test_sunday_recovery(self):
        from rec06_composed_rail import validate_composed_rail
        manifest = json.loads((Path(__file__).resolve().parents[1] /
            "docs/audits/rec12a_priority_recovery_2026_12.json").read_text(encoding="utf-8"))
        entries = manifest["admissions"][1:]
        expected = {("selestat", "interlaken"): 191, ("saint_louis", "interlaken"): 141}
        self.assertEqual({(e["record"]["base_id"], e["record"]["destination_id"]) for e in entries}, set(expected))
        live = load_rec06()
        prior = deepcopy(live)
        evidence = json.loads((Path(__file__).resolve().parents[1] /
            "data/rec06_composed_rail_evidence_2026_12.json").read_text(encoding="utf-8"))
        for entry in entries:
            row = entry["record"]
            key = row["base_id"], row["destination_id"]
            self.assertEqual(live["by_pair"][key], row)
            self.assertEqual(row["duration_min"], expected[key])
            self.assertEqual(row["service_date"], "2026-12-06")
            self.assertEqual(composed_rail_detail(row)["connections"][0]["wait_min"], 22)
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            prior["by_pair"][key] = entry["original"]
            bad = deepcopy(evidence)
            cap = next(c for c in bad["captures"] if c["id"] == "rec12a-ic61-615-sunday")
            cap["annual_calendar"]["reviewed_service_date"] = "2026-12-07"
            with self.assertRaises(ValueError):
                validate_composed_rail(row, bad)
        discovery = build_exploration_discovery()
        interests, scope = example_scope(discovery)
        research = load_research(include_candidates=True)
        def evaluate(overlay):
            result = recommend_bases(interests, scope, discovery=discovery, research=research,
                projection_options={"rec06_overlay": overlay})
            return {c["base_id"]: c for c in result["candidates"]}
        before, after = evaluate(prior), evaluate(live)
        def assessed(cities):
            return {(b,d) for b,c in cities.items() for d in assessed_ids(c["qualification"])}
        self.assertEqual(assessed(after) - assessed(before), set(expected))
        self.assertFalse(assessed(before) - assessed(after))
        for b,d in expected:
            q = after[b]["qualification"]
            self.assertNotIn(d, q["must_pending_ids"])
            self.assertEqual(classify_evidence(after[b]["evidence"][d], q, d)["level"], "C")
            self.assertFalse(after[b]["evidence"][d]["comparison_minimum_eligible"])
        print("REC12A_SUNDAY_RESULT", json.dumps({"before":len(assessed(before)),
            "after":len(assessed(after)), "categories":{b:after[b]["qualification"]["category"]
            for b,d in expected}}), flush=True)
