"""DATA36: verify actual coverage deltas, not just presence of source URLs."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from rec06_base_research_model import load_rec06, validate_research, _validate_source_crosscheck
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from recommendation_scope_model import confirm_scope
from trip01_supplemental_discovery import build_exploration_discovery
from ux502_destination_interests_model import empty_interests, set_interest
from ux87_inline_base_comparison_ui import project_inline_comparison

AUDITS = Path(__file__).resolve().parents[1] / "docs/audits"


class Data36MatrixTests(unittest.TestCase):
    def test_scope_and_coverage(self):
        audit = json.loads((AUDITS / "data36_matrix_review_2026_11.json").read_text())
        snapshot = validate_research(json.loads((AUDITS / audit["baseline_snapshot"]).read_text()))
        overlay = load_rec06()
        matrix = {(r["base_id"], r["destination_id"]): r for r in audit["matrix"]}
        self.assertEqual(len(matrix), len(audit["matrix"]))
        research = load_research(include_candidates=True)
        bases = {x["id"] for x in research["cities"]}
        self.assertEqual(set(matrix), {(b,d) for b in bases for d in audit["scope"]})
        self.assertEqual(len(matrix), audit["baseline_totals"]["denominator"])
        checks = {(r["base_id"], r["destination_id"]): r for r in audit["checks"]}
        self.assertEqual(len(checks), len(audit["checks"]))
        additions = {k for k,v in checks.items() if v["status"] == "added_indicative"}
        replacements = {k for k,v in checks.items() if v["status"] == "rechecked_existing"}
        changed = additions | replacements
        self.assertEqual(set(overlay["by_pair"]) - set(snapshot["by_pair"]), additions)
        self.assertEqual(set(snapshot["by_pair"]) - set(overlay["by_pair"]), set())
        self.assertEqual({k:v for k,v in overlay["by_pair"].items() if k not in changed},
                         {k:v for k,v in snapshot["by_pair"].items() if k not in replacements})
        for k in replacements:
            self.assertEqual(checks[k]["original_record"], snapshot["by_pair"][k])
        self.assertEqual(overlay["housing"], snapshot["housing"])
        self.assertEqual(overlay["urban"], snapshot["urban"])
        for key, row in matrix.items():
            self.assertEqual(row["review_status"], checks.get(key, {}).get("status", "not_rechecked"))
        for key, check in checks.items():
            if key not in changed:
                continue
            row = overlay["by_pair"][key]
            self.assertEqual(row["source_crosscheck"], check["source_crosscheck"])
            self.assertEqual(row["duration_min"], check["observed_minutes"])
            self.assertFalse(row["return_verified"])
            self.assertFalse(row["valid_for_2027"])
            self.assertIsNone(row["price_range_eur"])
            self.assertEqual(row["source_crosscheck"]["status"] == "corroborated",
                             check["expected_assessed"])
        discovery = build_exploration_discovery()
        wishes = empty_interests()
        for dest in audit["scope"]:
            wishes = set_interest(wishes, dest, "interested", discovery)
        scope = confirm_scope(wishes, audit["scope"], discovery)
        initial = deepcopy((wishes, scope, overlay))
        def calculate(extra):
            result = recommend_bases(wishes, scope, discovery=discovery, research=research,
                                     projection_options={"rec06_overlay": extra})
            return {c["base_id"]: c for c in result["candidates"]}
        before, after = calculate(snapshot), calculate(overlay)
        def totals(candidates):
            return {k:sum(c["qualification"][k]["numerator"] for c in candidates.values())
                    for k in ("documented","assessed")}
        self.assertEqual(totals(before), {k:audit["baseline_totals"][k] for k in ("documented","assessed")})
        self.assertEqual(totals(after), {k:audit["expected_totals"][k] for k in ("documented","assessed")})
        for (b,d), row in matrix.items():
            old, new = before[b], after[b]
            p,q = old["qualification"], new["qualification"]
            baseline = "disputed" if d in p["disputed_ids"] else "gap" if d in p["gap_ids"] else "assessed"
            self.assertEqual(baseline, row["baseline_status"], (b,d))
            if (b,d) not in changed:
                self.assertEqual(old["evidence"][d], new["evidence"][d], (b,d))
                continue
            check = checks[(b,d)]
            cell = new["evidence"][d]
            self.assertEqual(cell["rec06_reference"]["duration_min"], check["observed_minutes"])
            self.assertNotIn(d, q["gap_ids"])
            if check["expected_assessed"]:
                if cell["rec06_reference"]["mode"] == "rail":
                    self.assertEqual(cell["display_min"], check["observed_minutes"])
                    self.assertIn(d, q["rail_ids"])
                    self.assertNotIn(d, q["disputed_ids"])
                else:
                    self.assertEqual(q["integral_other_minutes"][d], check["observed_minutes"])
                    self.assertIsNone(cell["display_min"])
                    self.assertNotIn(d, q["rail_ids"])
            else:
                self.assertEqual(cell["status"], "crosscheck_pending")
                self.assertIn(d, q["disputed_ids"])
                self.assertNotIn(d, q["rail_ids"])
                self.assertNotIn(d, q["short_ids"])
        for b in {k[0] for k in changed}:
            expected = [checks[k] for k in changed if k[0] == b]
            for metric in ("documented", "assessed"):
                self.assertEqual(after[b]["qualification"][metric]["numerator"],
                    before[b]["qualification"][metric]["numerator"] + sum(x["expected_"+metric] for x in expected))
        for group in [sorted(after)[i:i+4] for i in range(0,len(after),4)]:
            comparison = project_inline_comparison(wishes,scope,group,discovery=discovery,
                                                    research=research,rec06_overlay=overlay)
            for b in group:
                for d in audit["scope"]:
                    self.assertEqual(comparison["cells"][b,d], after[b]["evidence"][d])
        self.assertEqual((wishes,scope,overlay),initial)
        print("DATA36_RESULT", json.dumps({"denominator":len(matrix), **totals(after)}))

    def test_crosscheck_rejects_false_promotion(self):
        overlay = load_rec06()["by_pair"]
        for key in (("dijon","obernai"),("saint_louis","interlaken")):
            row = deepcopy(overlay[key])
            row["source_crosscheck"]["status"] = "corroborated"
            row["source_crosscheck"]["concordance"] = "same_duration_shared_operator_feed"
            with self.assertRaises(ValueError):
                _validate_source_crosscheck(row)
        bus = deepcopy(overlay["besancon","freiburg"])
        bus["source_crosscheck"]["concordance"] = "same_duration_independent_source"
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(bus)
        bus = deepcopy(overlay["besancon","freiburg"])
        bus["source_crosscheck"]["observations"][1]["arrival_local"] = "00:46"
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(bus)
