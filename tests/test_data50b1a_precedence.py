"""DATA50B1A: reviewed Nancy composition replaces only the disputed display."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from rec06_base_research_model import load_rec06, composed_rail_detail
from rec10_recommendation_policy import time_evidence_disputed, usable_time
from rec11_evidence_model import classify_evidence
from test_data37_reconciliation import projection_context
from ux87_inline_base_comparison_ui import project_inline_comparison

AUDITS = Path(__file__).resolve().parents[1] / "docs/audits"


class Data50b1aPrecedenceTest(unittest.TestCase):
    def test_dijon_reviewed_composition_and_exact_delta(self):
        entry = json.loads((AUDITS / "data50b1a_dijon_admission_2026_12.json").read_text())
        key = ("dijon", "interlaken")
        live = load_rec06()
        record = live["by_pair"][key]
        self.assertEqual(record, entry["record"])
        detail = composed_rail_detail(record)
        self.assertEqual([leg["capture_id"] for leg in detail["legs"]], entry["capture_ids"])
        self.assertEqual([c["wait_min"] for c in detail["connections"]], [35])
        self.assertFalse(detail["operation_verified"] or record["return_verified"] or record["valid_for_2027"])
        self.assertEqual(entry["original"]["duration_min"], 201)
        prior = deepcopy(live)
        prior["by_pair"][key] = entry["original"]
        calculate, wishes, scope, discovery, research = projection_context(["interlaken", "obernai", "strasbourg"])
        before, after = calculate(prior), calculate(live)
        self.assertEqual(len(before), 34)
        old = before["dijon"]["evidence"]["interlaken"]
        current = after["dijon"]["evidence"]["interlaken"]
        self.assertFalse(usable_time(old))
        self.assertEqual(current["display_min"], 232)
        self.assertEqual(current["published_arrival_station"], "Interlaken West")
        self.assertTrue(usable_time(current))
        self.assertIsNone(current["fastest_min"])
        self.assertFalse(current["comparison_minimum_eligible"])
        self.assertTrue(current["selected_duration"]["qualified"])
        self.assertEqual(classify_evidence(current, after["dijon"]["qualification"], "interlaken")["level"], "C")
        def assessed(cities):
            return {(b, d) for b, c in cities.items() for d in c["qualification"]["rail_ids"]}
        self.assertEqual(assessed(after) - assessed(before), {key})
        self.assertFalse(assessed(before) - assessed(after))
        for base in before:
            for dest, cell in before[base]["evidence"].items():
                if (base, dest) != key:
                    self.assertEqual(cell, after[base]["evidence"][dest], (base, dest))
            if base != "dijon":
                self.assertEqual(before[base]["qualification"], after[base]["qualification"], base)
        projection = project_inline_comparison(wishes, scope, ["dijon", "strasbourg"],
                                               discovery=discovery, research=research, rec06_overlay=live)
        self.assertEqual(projection["cells"][key], current)
        print("DATA50B1A_DIJON_GAIN", {"before": len(assessed(before)), "after": len(assessed(after))})

    def test_baden_baden_reviewed_composition_and_exact_delta(self):
        entry = json.loads((AUDITS / "data50b1a_baden_baden_admission_2026_12.json").read_text())
        key = ("baden_baden", "interlaken")
        live = load_rec06()
        record = live["by_pair"][key]
        self.assertEqual(record, entry["record"])
        detail = composed_rail_detail(record)
        self.assertEqual([leg["capture_id"] for leg in detail["legs"]], entry["capture_ids"])
        self.assertEqual([c["wait_min"] for c in detail["connections"]], [16, 20])
        self.assertFalse(detail["operation_verified"] or record["return_verified"] or record["valid_for_2027"])
        self.assertEqual(entry["original"]["duration_min"], 197)
        prior = deepcopy(live)
        prior["by_pair"][key] = entry["original"]
        calculate, wishes, scope, discovery, research = projection_context(["interlaken", "obernai", "strasbourg"])
        before, after = calculate(prior), calculate(live)
        self.assertEqual(len(before), 34)
        old = before["baden_baden"]["evidence"]["interlaken"]
        current = after["baden_baden"]["evidence"]["interlaken"]
        self.assertFalse(usable_time(old))
        self.assertEqual(current["display_min"], 258)
        self.assertEqual(current["published_arrival_station"], "Interlaken West")
        self.assertTrue(usable_time(current))
        self.assertIsNone(current["fastest_min"])
        self.assertFalse(current["comparison_minimum_eligible"])
        self.assertTrue(current["selected_duration"]["qualified"])
        self.assertEqual(classify_evidence(current, after["baden_baden"]["qualification"], "interlaken")["level"], "C")
        def assessed(cities):
            return {(b, d) for b, c in cities.items() for d in c["qualification"]["rail_ids"]}
        self.assertEqual(assessed(after) - assessed(before), {key})
        self.assertFalse(assessed(before) - assessed(after))
        for base in before:
            for dest, cell in before[base]["evidence"].items():
                if (base, dest) != key:
                    self.assertEqual(cell, after[base]["evidence"][dest], (base, dest))
            if base != "baden_baden":
                self.assertEqual(before[base]["qualification"], after[base]["qualification"], base)
        projection = project_inline_comparison(wishes, scope, ["baden_baden", "strasbourg"],
                                               discovery=discovery, research=research, rec06_overlay=live)
        self.assertEqual(projection["cells"][key], current)
        print("DATA50B1A_BADEN_BADEN_GAIN", {"before": len(assessed(before)), "after": len(assessed(after))})

    def test_nancy_reviewed_composition_and_exact_delta(self):
        manifest = json.loads((AUDITS / "data50b1_rail_admissions_2026_12.json").read_text())
        deferred, = manifest["deferred"]
        key = ("nancy", "interlaken")
        live = load_rec06()
        record = live["by_pair"][key]
        self.assertEqual(record, deferred["record"])
        detail = composed_rail_detail(record)
        self.assertEqual([leg["capture_id"] for leg in detail["legs"]], deferred["capture_ids"])
        self.assertEqual([c["wait_min"] for c in detail["connections"]], [22, 22])
        self.assertFalse(detail["operation_verified"] or record["return_verified"] or record["valid_for_2027"])
        prior = deepcopy(live)
        del prior["by_pair"][key]
        calculate, wishes, scope, discovery, research = projection_context(["interlaken", "obernai", "strasbourg"])
        before, after = calculate(prior), calculate(live)
        self.assertEqual(set(before), set(after))
        self.assertEqual(len(before), 34)
        old = before["nancy"]["evidence"]["interlaken"]
        current = after["nancy"]["evidence"]["interlaken"]
        self.assertEqual(old["display_min"], 290)
        self.assertEqual(old["published_arrival_station"], "Interlaken Ost")
        self.assertIs(old["data26c_quality_review"]["selected_summary_reproduced"], False)
        self.assertTrue(time_evidence_disputed(old))
        self.assertFalse(usable_time(old))
        self.assertEqual(current["display_min"], 296)
        self.assertEqual(current["published_arrival_station"], "Interlaken West")
        self.assertEqual(current["historical_reference"]["display_min"], 290)
        self.assertEqual(current["historical_reference"]["data26c_quality_review"], old["data26c_quality_review"])
        self.assertEqual(current["historical_reference"]["published_arrival_station"], "Interlaken Ost")
        self.assertEqual(current["rec06_reference"], record)
        self.assertTrue(usable_time(current))
        self.assertIsNone(current["fastest_min"])
        self.assertFalse(current["comparison_minimum_eligible"])
        self.assertTrue(current["selected_duration"]["qualified"])
        self.assertEqual(current["selected_duration"]["destination_station"], "Interlaken West")
        self.assertEqual(classify_evidence(current, after["nancy"]["qualification"], "interlaken")["level"], "C")
        def assessed(cities):
            return {(b, d) for b, c in cities.items() for d in c["qualification"]["rail_ids"]}
        self.assertEqual(assessed(after) - assessed(before), {key})
        self.assertFalse(assessed(before) - assessed(after))
        for base in before:
            for dest, cell in before[base]["evidence"].items():
                if (base, dest) != key:
                    self.assertEqual(cell, after[base]["evidence"][dest], (base, dest))
            if base != "nancy":
                self.assertEqual(before[base]["qualification"], after[base]["qualification"], base)
        projection = project_inline_comparison(wishes, scope, ["nancy", "strasbourg"],
                                               discovery=discovery, research=research, rec06_overlay=live)
        self.assertEqual(projection["cells"][key], current)
        for mutation in ({"duration_min": 295}, {"destination_station": "Interlaken Ost"},
                         {"composition_id": "unreviewed"}, {"valid_for_2027": True}):
            bad = deepcopy(live)
            bad["by_pair"][key].update(mutation)
            rejected = calculate(bad)["nancy"]["evidence"]["interlaken"]
            self.assertEqual(rejected["display_min"], 290)
            self.assertFalse(usable_time(rejected))
        print("DATA50B1A_NANCY_GAIN", {"before": len(assessed(before)), "after": len(assessed(after))})


if __name__ == "__main__":
    unittest.main()
