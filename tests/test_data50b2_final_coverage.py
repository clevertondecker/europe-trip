"""Verify exact cumulative DATA50B2 changes and public-basket goal."""
import json
import unittest
from copy import deepcopy
from pathlib import Path
from rec06_base_research_model import load_rec06
from tools.data52_test_cohort import without_data54, without_data56, without_data57, without_data58, without_data59, without_data60, without_data61, without_data62, without_data63
from ux132_research_coverage_model import build_coverage_view
from trip01_supplemental_discovery import build_exploration_discovery
from tools.data50b2_coverage_audit import report
from tools.audit_rec12_recommendations import MUST, INTERESTED
from test_data37_reconciliation import projection_context

MANIFESTS = (
    "data50b2_esch_rail_admissions_2026_12.json",
    "data50b2_esch_mandatory_admissions_2026_12.json",
    "data50b2_esch_belfort_admission_2026_12.json",
    "data50b2_esch_freiburg_admission_2026_12.json",
    "data50b2_namur_admissions_2026_12.json",
    "data50b2_arlon_admissions_2026_12.json",
    "data50b2_liege_admissions_2026_12.json",
    "data50b2_trier_admissions_2026_12.json",
)
EXPECTED = {"esch": 6, "namur": 4, "arlon": 3, "liege": 3, "trier": 3}
BEFORE = {"esch": 2, "namur": 4, "arlon": 5, "liege": 5, "trier": 5}
CATALOG_BEFORE = {"esch": 11, "namur": 18, "arlon": 19, "liege": 19, "trier": 18}


class Data50b2FinalCoverage(unittest.TestCase):
    def test_cumulative_coverage_and_assessed_delta(self):
        live = load_rec06()
        live["by_pair"] = without_data54(without_data56(without_data57(without_data58(without_data59(without_data60(without_data61(without_data62(without_data63(live["by_pair"])))))))))
        prior = deepcopy(live)
        audits = Path(__file__).resolve().parents[1] / "docs/audits"
        seen = set()
        for name in MANIFESTS:
            for entry in json.loads((audits / name).read_text())["admissions"]:
                row = entry["record"]
                key = row["base_id"], row["destination_id"]
                self.assertNotIn(key, seen)
                seen.add(key)
                self.assertEqual(prior["by_pair"].pop(key), row)
                original = entry["original"]
                if original is not None:
                    self.assertEqual((original["base_id"], original["destination_id"]), key)
                    prior["by_pair"][key] = original
        self.assertEqual(len(seen), 19)
        self.assertEqual({base: sum(k[0] == base for k in seen) for base in EXPECTED}, EXPECTED)
        discovery = build_exploration_discovery(include_regional=False)
        old = build_coverage_view(discovery=discovery, projection_options={"rec06_overlay": prior})
        new = build_coverage_view(discovery=discovery, projection_options={"rec06_overlay": live})
        self.assertEqual(set(old["pairs"]), set(new["pairs"]))
        self.assertEqual({k for k in old["pairs"] if old["pairs"][k] != new["pairs"][k]}, seen)
        for scope, ids, expected_before, denominator in (
            ("REC12", [*MUST, *INTERESTED], BEFORE, 13),
            ("catalog", [r["id"] for r in new["destinations"]], CATALOG_BEFORE, 58),
        ):
            before, after = report(old, ids), report(new, ids)
            a = {r["id"]: r for r in before["bases"]}
            b = {r["id"]: r for r in after["bases"]}
            for base, gain in EXPECTED.items():
                self.assertEqual(a[base]["eligible"], denominator)
                self.assertEqual(b[base]["eligible"], denominator)
                self.assertEqual(a[base]["timed"], expected_before[base])
                self.assertEqual(b[base]["timed"], expected_before[base] + gain)
                self.assertEqual(b[base]["usable_rail_count"] - a[base]["usable_rail_count"], gain)
                if scope == "REC12":
                    self.assertGreaterEqual(b[base]["usable_rail_count"], 8)
            print("DATA50B2_FINAL_COVERAGE", json.dumps({"scope": scope, "before": a, "after": b}, ensure_ascii=False), flush=True)
        calculate, _, _, _, _ = projection_context([*MUST, *INTERESTED])
        before, after = calculate(prior), calculate(live)
        gains = {"esch": 3, "namur": 3, "arlon": 2, "liege": 1, "trier": 0}
        for base, old_candidate in before.items():
            new_candidate = after[base]
            self.assertEqual(old_candidate["minimum_comparable_destination_ids"], new_candidate["minimum_comparable_destination_ids"])
            self.assertEqual(old_candidate["weighted_minimum_oneway"], new_candidate["weighted_minimum_oneway"])
            self.assertEqual(new_candidate["qualification"]["assessed"]["numerator"] -
                             old_candidate["qualification"]["assessed"]["numerator"], gains.get(base, 0))
        print("DATA50B2_FINAL_ASSESSED_GAIN", sum(gains.values()), flush=True)
