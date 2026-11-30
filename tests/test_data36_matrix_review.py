"""DATA36: scope accounting, source review and live projection regression."""
import json
import unittest
from pathlib import Path

from rec06_base_research_model import load_rec06
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from recommendation_scope_model import confirm_scope
from trip01_supplemental_discovery import build_exploration_discovery
from ux502_destination_interests_model import empty_interests, set_interest

ROOT = Path(__file__).resolve().parents[1]


class Data36MatrixTests(unittest.TestCase):
    def test_scope_and_additions(self):
        audit = json.loads((ROOT / "docs/audits/data36_matrix_review_2026_11.json").read_text())
        matrix = {(r["base_id"], r["destination_id"]): r for r in audit["matrix"]}
        self.assertEqual(len(matrix), len(audit["matrix"]))
        self.assertEqual(len(matrix), audit["baseline_totals"]["denominator"])
        self.assertEqual({d for _, d in matrix}, set(audit["scope"]))
        self.assertEqual(len({b for b, _ in matrix}), 34)
        self.assertEqual(sum(r["baseline_status"] == "assessed" for r in matrix.values()),
                         audit["baseline_totals"]["assessed"])
        overlay = load_rec06()
        checks = {(r["base_id"], r["destination_id"]): r for r in audit["checks"]}
        self.assertEqual(len(checks), len(audit["checks"]))
        for key, check in checks.items():
            self.assertEqual(matrix[key]["review_status"], check["status"])
            self.assertTrue(check["notes"])
            if check["status"] == "added_indicative":
                row = overlay["by_pair"][key]
                self.assertEqual(row["duration_min"], check["observed_minutes"])
                self.assertEqual(row["source_url"], check["sources"][0])
                self.assertGreaterEqual(len(check["sources"]), 2)
                self.assertFalse(row["return_verified"])
                self.assertFalse(row["valid_for_2027"])
                self.assertIsNone(row["price_range_eur"])
        discovery = build_exploration_discovery()
        wishes = empty_interests()
        for dest in audit["scope"]:
            wishes = set_interest(wishes, dest, "interested", discovery)
        scope = confirm_scope(wishes, audit["scope"], discovery)
        result = recommend_bases(wishes, scope, discovery=discovery,
                                 research=load_research(include_candidates=True),
                                 projection_options={"rec06_overlay": overlay})
        candidates = {c["base_id"]: c for c in result["candidates"]}
        for key, check in checks.items():
            if check["status"] == "added_indicative":
                cell = candidates[key[0]]["evidence"][key[1]]
                self.assertEqual(cell["rec06_reference"]["duration_min"], check["observed_minutes"])
        print("DATA36_RESULT", json.dumps({
            "denominator": len(matrix),
            "documented": sum(c["qualification"]["documented"]["numerator"] for c in candidates.values()),
            "assessed": sum(c["qualification"]["assessed"]["numerator"] for c in candidates.values())
        }))
