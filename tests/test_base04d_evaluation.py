import unittest
from copy import deepcopy

from base04b_research_comparison_model import CANDIDATES, scoped_overlay
from base04d_evaluation_model import (
    evaluation_catalog, evaluation_capabilities, evaluation_projection_options,
)
from base_recommendation_evidence_model import build_recommendation_matrix
from base_recommendation_model import evaluate_matrix
from base_research_expanded_model import load_research
from rec04_candidate_capabilities import candidate_capabilities
from rec06_base_research_model import current_projection_options
from tests.test_base04b_research_comparison import fixture
from trip_plan_model import BASES
from attractions_model import VALID_BASES
from base_scenario_impact import SUPPORTED_ROUTE_BASES
from base_scenario_model import base_options


def expected_evaluation_overlay():
    from rec06_base04e_weekly import candidate_research
    result = scoped_overlay()
    weekly = candidate_research()["by_pair"]
    if set(result["by_pair"]) & set(weekly):
        raise ValueError("BASE04E overlaps historical overlay")
    result["by_pair"].update(weekly)
    return result


class Base04DEvaluationTest(unittest.TestCase):
    def test_catalog_and_capability_boundary(self):
        old = load_research(include_candidates=True)
        frozen = deepcopy(old)
        expanded = evaluation_catalog(old)
        ids = {r["id"] for r in expanded["cities"]}
        self.assertEqual(len(expanded["cities"]), 39)
        self.assertEqual(len(ids), 39)
        self.assertEqual(ids - {r["id"] for r in old["cities"]}, set(CANDIDATES))
        self.assertEqual(old, frozen)
        original = candidate_capabilities()
        evaluated = evaluation_capabilities()
        self.assertEqual({k: v for k, v in evaluated.items() if k not in CANDIDATES}, original)
        for base in CANDIDATES:
            cap = evaluated[base]
            self.assertTrue(cap["recommendable"])
            self.assertTrue(cap["comparable"])
            self.assertTrue(cap["research_only"])
            for flag in ("scenario_selectable", "detailed_budget_supported",
                         "official_plan_supported", "rental_quote_2027_available"):
                self.assertFalse(cap[flag])
        for ids in (BASES, VALID_BASES, SUPPORTED_ROUTE_BASES,
                    {r["id"] for r in base_options(include_candidates=True)}):
            self.assertFalse(set(CANDIDATES) & set(ids))
        self.assertEqual(candidate_capabilities(), original)

    def test_projection_options_preserve_input_and_reject_conflict(self):
        original = current_projection_options()
        frozen = deepcopy(original)
        projected = evaluation_projection_options(original)
        self.assertEqual(original, frozen)
        self.assertEqual(projected["rec06_overlay"], expected_evaluation_overlay())
        self.assertEqual(projected, evaluation_projection_options(projected))
        new_keys = set(projected["rec06_overlay"]["by_pair"]) - set(original["rec06_overlay"]["by_pair"])
        self.assertTrue(new_keys)
        conflict = deepcopy(projected)
        key = next(iter(new_keys))
        conflict["rec06_overlay"]["by_pair"][key]["duration_min"] += 1
        with self.assertRaises(ValueError):
            evaluation_projection_options(conflict)

    def test_full_public_scope_replay_and_benchmark(self):
        # Real default scope, no production state. Compare 34/39 using the same
        # destinations, weights and runner; independently re-evaluate the
        # restricted output rather than dropping arbitrary changed fields.
        from time import perf_counter
        from statistics import median
        from tools.base04b_public_comparison_audit import synthetic_scope
        from trip01_supplemental_discovery import build_exploration_discovery
        from recommendation_scope_model import confirm_scope
        discovery = build_exploration_discovery()
        interests, ids = synthetic_scope(discovery)
        scope = confirm_scope(interests, ids, discovery)
        ids = scope["destination_ids"]
        self.assertEqual(len(ids), 68)
        old = load_research(include_candidates=True)
        options = current_projection_options()
        timings = {"34": [], "39": []}
        for _ in range(3):
            start = perf_counter()
            before = build_recommendation_matrix(interests, ids, discovery=discovery,
                    research=old, projection_options=options)
            prior = evaluate_matrix(before)
            timings["34"].append(perf_counter() - start)
            start = perf_counter()
            full = build_recommendation_matrix(interests, ids, discovery=discovery,
                    projection_options=options)
            result = evaluate_matrix(full)
            timings["39"].append(perf_counter() - start)
        old_ids = set(before["comparison"]["base_ids"])
        subset = {**full,
            "comparison": {**full["comparison"],
                "base_ids": before["comparison"]["base_ids"],
                "rows": [r for r in full["comparison"]["rows"] if r["base_id"] in old_ids],
                "summaries": [r for r in full["comparison"]["summaries"] if r["base_id"] in old_ids]},
            "evidence": {**full["evidence"],
                "cells": {k: v for k, v in full["evidence"]["cells"].items() if k[0] in old_ids}}}
        self.assertEqual(before["comparison"]["rows"], subset["comparison"]["rows"])
        self.assertEqual(before["evidence"]["cells"], subset["evidence"]["cells"])
        self.assertEqual(prior, evaluate_matrix(subset))
        self.assertEqual(len(result["candidates"]), 39)
        old_q = {r["base_id"]: r["qualification"] for r in prior["candidates"]}
        new_q = {r["base_id"]: r["qualification"] for r in result["candidates"]}
        self.assertEqual(old_q, {b: new_q[b] for b in old_ids})
        for b in sorted(CANDIDATES):
            q = new_q[b]
            print("BASE04D_CANDIDATE", b, q["category"], q["assessed"], flush=True)
        print("BASE04D_BENCHMARK", {k: round(median(v)*1000, 2) for k,v in timings.items()}, flush=True)

    def test_simulation_handoff_rejects_every_candidate(self):
        from rec04_simulation_handoff import request_simulation, apply_simulation_request, ERROR
        from trip_plan_model import new_plan
        for base in CANDIDATES:
            state = {"advisor_plan": new_plan(), "rec03a_identity": "public-fixture"}
            before = deepcopy(state)
            request_simulation(state, base)
            self.assertFalse(apply_simulation_request(state))
            self.assertIn(ERROR, state)
            self.assertEqual(state["advisor_plan"], before["advisor_plan"])
            self.assertNotIn("scenario_base_selected", state)

    def test_default_matrix_and_explicit_frozen_scope(self):
        discovery, interests, scope = fixture()
        ids = scope["destination_ids"]
        original = load_research(include_candidates=True)
        opts = current_projection_options()
        before = build_recommendation_matrix(interests, ids, discovery=discovery,
                                              research=original, projection_options=opts)
        full = build_recommendation_matrix(interests, ids, discovery=discovery,
                                            projection_options=opts)
        expected = build_recommendation_matrix(interests, ids, discovery=discovery,
                    research=evaluation_catalog(original),
                    projection_options={"rec06_overlay": expected_evaluation_overlay()})
        self.assertEqual(full, expected)
        self.assertEqual(len(before["comparison"]["base_ids"]), 34)
        self.assertEqual(len(full["comparison"]["base_ids"]), 39)
        self.assertEqual(before["comparison"]["destinations"], full["comparison"]["destinations"])
        old_ids = set(before["comparison"]["base_ids"])
        self.assertEqual(before["evidence"]["cells"], {
            k: v for k, v in full["evidence"]["cells"].items() if k[0] in old_ids
        })
        result = evaluate_matrix(full)
        candidates = {c["base_id"]: c for c in result["candidates"]}
        self.assertTrue(set(CANDIDATES) <= set(candidates))
        self.assertEqual(sum(map(len, result["qualification_sections"].values())), 39)
        self.assertIn("chatenois", result["qualification_sections"]["insufficient"])
        # Other candidates have new dated observations; their classification is
        # determined by unchanged REC10, not a frozen insufficient assumption.
        self.assertFalse(result["official_plan_modified"])


if __name__ == "__main__":
    unittest.main()
