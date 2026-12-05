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
        overlay = validate_research(json.loads((AUDITS / "data36_rec06_snapshot_2026_11.json").read_text()))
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
        # Preserve the deliberately pending DATA36 observations after live recovery.
        from pathlib import Path
        frozen = json.loads((Path(__file__).resolve().parents[1] / "docs/audits/data36_rec06_snapshot_2026_11.json").read_text(encoding="utf-8"))
        overlay = validate_research(frozen)["by_pair"]
        for key in (("dijon","obernai"),("saint_louis","interlaken")):
            row = deepcopy(overlay[key])
            row["source_crosscheck"]["status"] = "corroborated"
            row["source_crosscheck"]["concordance"] = "same_duration_shared_operator_feed"
            with self.assertRaises(ValueError):
                _validate_source_crosscheck(row)
        overlay = load_rec06()["by_pair"]
        bus = deepcopy(overlay["besancon","freiburg"])
        bus["source_crosscheck"]["concordance"] = "same_duration_independent_source"
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(bus)
        bus = deepcopy(overlay["besancon","freiburg"])
        bus["source_crosscheck"]["observations"][1]["arrival_local"] = "00:46"
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(bus)

    def test_pending_time_excluded_from_rec02_rec07_rec09_and_research(self):
        from test_rec02_recommendation import fixture
        from test_rec09_base_fit import economic_fixture
        from base_recommendation_model import evaluate_matrix
        from rec09_base_fit_model import compose_base_decision
        from rec05_priority_research_model import prioritize_research
        matrix = fixture({"a":{"x":(1,), "y":80, "z":80},
                          "b":{"x":300, "y":40, "z":40}}, {"x":"must_visit"})
        matrix["evidence"]["cells"]["a","x"]["status"] = "crosscheck_pending"
        initial = deepcopy(matrix)
        result = evaluate_matrix(matrix)
        self.assertEqual(matrix, initial)
        self.assertFalse(result["complete_groups"])
        a = next(c for c in result["candidates"] if c["base_id"] == "a")
        self.assertEqual(a["weighted_coverage"]["value"], 1.0)
        self.assertEqual(a["weighted_minimum_oneway"]["value"], 80)
        self.assertEqual(a["crosscheck_pending_ids"], ["x"])
        self.assertEqual(a["qualification"]["documented"]["numerator"], 3)
        self.assertIn("x", a["qualification"]["disputed_ids"])
        self.assertIn("x", a["logistics"]["bands"]["inconclusive"])
        self.assertIn("x", a["logistics"]["must_visit_pending"])
        self.assertEqual(a["logistics"]["pairs"][0]["destination_ids"], ["y","z"])
        self.assertEqual(a["logistics"]["pairs"][0]["outcome"], "loss")
        queue = prioritize_research(result, base_ids=["a"])
        tasks = [x for x in queue["tasks"] if x["destination_id"] == "x"]
        self.assertEqual([x["evidence_type"] for x in tasks], ["source_crosscheck"])
        self.assertTrue(tasks[0]["blocks_complete_comparison"])
        e = economic_fixture(["a","b"],["x","y","z"])
        decision = compose_base_decision(result,e,{"cities":[]})
        self.assertEqual(decision["pairs"][0]["logistics"]["outcome"], "loss")
        self.assertFalse(any(x["dimension"] == "logistics"
                             for x in decision["cities"]["a"]["dimension_advantages"]))
        self.assertIn("x",decision["cities"]["a"]["logistics"]["must_visit_pending"])

    def test_crosscheck_requires_equivalent_endpoints_feed_and_kind(self):
        overlay = load_rec06()["by_pair"]
        source = overlay["angers","paris"]
        for changes in ({"destination_station":"Paris Gare de Lyon"},
                        {"origin_station":"Angers peripheral station"},
                        {"feed_relation":"unknown"},
                        {"duration_kind":"published_option_duration"}):
            row = deepcopy(source)
            row["source_crosscheck"]["observations"][1].update(changes)
            with self.assertRaises(ValueError):
                _validate_source_crosscheck(row)
        bus = deepcopy(overlay["besancon","freiburg"])
        bus["source_crosscheck"]["observations"][1]["destination_station"] = "Basel"
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(bus)
        service = deepcopy(overlay["rennes","paris"])
        service["source_crosscheck"]["agreement_kind"] = "published_minima"
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(service)
