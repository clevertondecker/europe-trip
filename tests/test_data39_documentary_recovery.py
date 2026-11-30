import json
import unittest
from pathlib import Path
from copy import deepcopy

from rec06_base_research_model import load_rec06, validate_research, _validate_source_crosscheck
from test_data37_reconciliation import projection_context, totals
from ux87_inline_base_comparison_ui import project_inline_comparison

AUDITS = Path(__file__).resolve().parents[1] / "docs/audits"


class Data39DocumentaryRecoveryTest(unittest.TestCase):
    def test_live_delta_and_no_regression(self):
        audit = json.loads((AUDITS / "data39a_documentary_recovery_2026_11.json").read_text())
        snapshot = validate_research(json.loads((AUDITS / "data37_rec06_snapshot_2026_11.json").read_text()))
        live = load_rec06()
        changes = {(p["base_id"], p["destination_id"]): p for p in audit["promotions"]}
        self.assertEqual(set(live["by_pair"]), set(snapshot["by_pair"]) | set(changes))
        self.assertEqual({k:v for k,v in live["by_pair"].items() if k not in changes},
                         {k:v for k,v in snapshot["by_pair"].items() if k not in changes})
        self.assertEqual(live["housing"], snapshot["housing"])
        self.assertEqual(live["urban"], snapshot["urban"])
        calculate, wishes, scope, discovery, research = projection_context(audit["scope"])
        before, after = calculate(snapshot), calculate(live)
        self.assertEqual(set(before), set(after))
        self.assertEqual(len(after)*len(audit["scope"]), audit["baseline"]["denominator"])
        self.assertEqual(totals(before), {k:audit["baseline"][k] for k in ("documented","assessed")})
        self.assertEqual(totals(after), {k:audit["expected_totals"][k] for k in ("documented","assessed")})
        for b, city in before.items():
            for d, cell in city["evidence"].items():
                if (b,d) not in changes:
                    self.assertEqual(cell, after[b]["evidence"][d], (b,d))
            if not any(key[0] == b for key in changes):
                self.assertEqual(city["qualification"], after[b]["qualification"], b)
        for (b,d), change in changes.items():
            self.assertEqual(snapshot["by_pair"].get((b,d)), change["original_record"])
            self.assertEqual(live["by_pair"][b,d], change["record"])
            self.assertIn(d, before[b]["qualification"]["gap_ids"])
            self.assertNotIn(d, after[b]["qualification"]["gap_ids"])
            self.assertNotIn(d, after[b]["qualification"]["rail_ids"])
            self.assertEqual(after[b]["qualification"]["integral_other_minutes"][d], change["record"]["duration_min"])
            self.assertIsNone(after[b]["evidence"][d]["fastest_min"])
            self.assertFalse(after[b]["evidence"][d]["valid_for_2027"])
            self.assertFalse(after[b]["evidence"][d]["weekend_return_known"])
        p = project_inline_comparison(wishes,scope,["luxembourg_city","thionville"],
                                      discovery=discovery,research=research,rec06_overlay=live)
        self.assertEqual(p["cells"]["luxembourg_city","freiburg"], after["luxembourg_city"]["evidence"]["freiburg"])
        print("DATA39_LIVE_RESULT", json.dumps({"denominator":374,**totals(after)}))

    def test_inventory_and_negative_crosscheck(self):
        audit = json.loads((AUDITS / "data39a_documentary_recovery_2026_11.json").read_text())
        prior = json.loads((AUDITS / "data38_sample_comparison_2026_11.json").read_text())
        self.assertEqual({(r["base_id"],r["destination_id"]) for r in audit["inventory"]},
                         {tuple(x["pair"]) for x in prior["deltas"]})
        self.assertEqual(len(audit["inventory"]),len(prior["deltas"]))
        self.assertEqual(sum(r["status"]=="promoted_nonrail_option" for r in audit["inventory"]),len(audit["promotions"]))
        row = audit["promotions"][0]["record"]
        _validate_source_crosscheck(row)
        for updates in ({"capture_origin":"historical_cache"},{"destination_station":"Freiburg airport"},
                        {"duration_min":314},{"feed_relation":"unknown"},{"arrival_local":"16:11"}):
            bad = deepcopy(row)
            bad["source_crosscheck"]["observations"][1].update(updates)
            with self.assertRaises(ValueError):
                _validate_source_crosscheck(bad)
        bad = deepcopy(row)
        bad["source_crosscheck"]["concordance"] = "same_duration_independent_source"
        with self.assertRaises(ValueError):
            _validate_source_crosscheck(bad)
