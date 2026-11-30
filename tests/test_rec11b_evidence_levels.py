"""REC11B contract and shadow inventory: no new production eligibility."""
import json
import unittest
from collections import Counter
from copy import deepcopy

from rec06_base_research_model import load_rec06
from rec11_evidence_model import LEVELS, classify_evidence
from test_rec11a_qualification_audit import frozen_overlay, read
from test_data37_reconciliation import projection_context
from test_data39_documentary_recovery import pair_sets


class Rec11bEvidenceTest(unittest.TestCase):
    def test_shadow_inventory_reconciles_with_rec10(self):
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        calculate, *_ = projection_context(ids)
        for name, overlay in (("data39a", frozen_overlay()), ("live", load_rec06())):
            cities = calculate(overlay)
            before = deepcopy(cities)
            sets = pair_sets(cities, ids)
            counts, assessed_levels, relations, scopes = Counter(), Counter(), Counter(), Counter()
            for base, candidate in sorted(cities.items()):
                for dest in sorted(ids):
                    item = classify_evidence(candidate["evidence"][dest],
                                             candidate["qualification"], dest)
                    level = item["level"]
                    self.assertIn(level, LEVELS)
                    self.assertFalse(item["operationally_confirmed"])
                    self.assertFalse(item["return_verified"])
                    self.assertFalse(item["valid_for_2027"])
                    counts[level] += 1
                    if (base, dest) in sets["assessed"]:
                        assessed_levels[level] += 1
                        relations[item["crosscheck_relation"]] += 1
                        scopes[item["scope"]] += 1
                    else:
                        self.assertEqual(level, "D")
                    if level == "A":
                        self.assertEqual(item["crosscheck_relation"], "independent")
                    if level in ("A", "B"):
                        self.assertEqual(item["agreement_kind"], "exact_dated_service")
                    print("REC11B_PAIR", json.dumps({"projection": name, "base": base,
                        "destination": dest, "legacy_assessed": (base, dest) in sets["assessed"],
                        **item}, sort_keys=True))
            self.assertEqual(sum(counts.values()), len(cities) * len(ids))
            self.assertEqual(sum(assessed_levels.values()), len(sets["assessed"]))
            self.assertEqual(cities, before)
            self.assertEqual(pair_sets(cities, ids), sets)
            if name == "data39a":
                self.assertEqual(len(sets["assessed"]), 238)
                self.assertEqual(len(sets["documented"]), 249)
                self.assertEqual({k: counts[k] for k in LEVELS},
                                 {"A": 0, "B": 5, "C": 229, "D": 136, "local": 4})
            print("REC11B_INVENTORY", json.dumps({"projection": name,
                "levels": {k: counts[k] for k in LEVELS},
                "legacy_assessed_levels": {k: assessed_levels[k] for k in LEVELS},
                "relations": dict(relations), "scopes": dict(scopes),
                "legacy_assessed": len(sets["assessed"]),
                "legacy_documented": len(sets["documented"]),
                "production_eligibility_changed": False}, sort_keys=True))

    def test_same_feed_not_independent_and_exact_not_minimum(self):
        overlay = frozen_overlay()
        row = next(r for r in overlay["by_pair"].values()
                   if r["kind"] == "official_dated_rail_service")
        d = row["destination_id"]
        cell = {"display_basis": "rec06_rail_reference", "display_min": row["duration_min"],
                "source_url": row["source_url"], "rec06_reference": row}
        q = {"local_ids": [], "rail_ids": [d], "integral_other_minutes": {}}
        self.assertEqual(classify_evidence(cell, q, d)["level"], "B")
        independent = deepcopy(cell)
        review = independent["rec06_reference"]["source_crosscheck"]
        review["concordance"] = "same_duration_independent_source"
        # A label without corroborating observation must fail closed.
        self.assertEqual(classify_evidence(independent, q, d)["level"], "D")
        review["observations"][1]["feed_relation"] = "independent"
        self.assertEqual(classify_evidence(independent, q, d)["level"], "A")
        self.assertEqual(classify_evidence({**cell, "display_min": row["duration_min"] + 1},
                                           q, d)["level"], "D")
        minimum = next(r for r in overlay["by_pair"].values()
                       if r["kind"] == "official_dated_rail"
                       and (r.get("source_crosscheck") or {}).get("status") == "corroborated")
        min_cell = {**cell, "rec06_reference": minimum, "display_min": minimum["duration_min"],
                    "source_url": minimum["source_url"]}
        self.assertEqual(classify_evidence(min_cell, q, d)["level"], "C")

    def test_attachment_not_selected_and_local_not_zero_minute_rail(self):
        cell = {"category": "reference_only", "display_basis": "data13_reference",
                "display_min": 90, "source_url": "https://example.org/rail",
                "source_kind": "official_operator_minimum",
                "rec06_reference": {"source_crosscheck": {"status": "pending"}}}
        q = {"local_ids": [], "rail_ids": ["d"], "integral_other_minutes": {}}
        result = classify_evidence(cell, q, "d")
        self.assertEqual(result["level"], "C")
        self.assertEqual(result["crosscheck_relation"], "outside_rec06_contract")
        self.assertEqual(classify_evidence({**cell, "source_url": "http://example.org"}, q, "d")["level"], "D")
        q["rail_ids"] = []
        self.assertEqual(classify_evidence(cell, q, "d")["level"], "D")
        q["local_ids"] = ["d"]
        result = classify_evidence(cell, q, "d")
        self.assertEqual(result["level"], "local")
        self.assertIsNone(result["selected"]["minutes"])
