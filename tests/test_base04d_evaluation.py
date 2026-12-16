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
        self.assertEqual(projected["rec06_overlay"], scoped_overlay())
        self.assertEqual(projected, evaluation_projection_options(projected))
        new_keys = set(projected["rec06_overlay"]["by_pair"]) - set(original["rec06_overlay"]["by_pair"])
        self.assertTrue(new_keys)
        conflict = deepcopy(projected)
        key = next(iter(new_keys))
        conflict["rec06_overlay"]["by_pair"][key]["duration_min"] += 1
        with self.assertRaises(ValueError):
            evaluation_projection_options(conflict)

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
                    projection_options={"rec06_overlay": scoped_overlay()})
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
        for base in CANDIDATES:
            self.assertIn(base, result["qualification_sections"]["insufficient"])
        self.assertFalse(result["official_plan_modified"])


if __name__ == "__main__":
    unittest.main()
