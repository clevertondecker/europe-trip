"""REC12 diagnostics run against live production data in the existing CI."""
import json
import unittest
from collections import Counter

from tools.audit_rec12_recommendations import build_audit, gate_diagnostics


class Rec12AuditTest(unittest.TestCase):
    def test_live_scope_and_ablation(self):
        report = build_audit(include_pairs=True)
        self.assertEqual(len(report["scope"]), 13)
        self.assertEqual(sum(d["priority"] == "must_visit" for d in report["scope"]), 3)
        self.assertGreaterEqual(report["base_count"], 34)
        pairs = report["pairs"]
        self.assertEqual(len(pairs), report["pair_count"])
        self.assertEqual(len({(p["base_id"], p["destination_id"]) for p in pairs}), len(pairs))
        self.assertEqual(sum(report["levels"].values()), len(pairs))
        self.assertEqual(sum(report["sections"].values()), report["base_count"])
        self.assertEqual(sum(p["assessed"] for p in pairs), report["assessed_pairs"])
        self.assertEqual(sum(p["assessed"] and not p["assessed_without_rec06"] for p in pairs),
                         report["rec06_gains"])
        self.assertEqual(sum(not p["assessed"] and p["assessed_without_rec06"] for p in pairs),
                         report["rec06_losses"])
        self.assertEqual(Counter(p["level"] for p in pairs),
                         Counter({k: v for k, v in report["levels"].items() if v}))
        self.assertFalse(report["policy_changed"])
        self.assertFalse(report["official_plan_modified"])
        # Compact, reviewable output; do not pin classification to changing data.
        compact = {k: v for k, v in report.items() if k not in ("pairs", "bases")}
        compact["bases"] = [
            [r["base_id"], r["category"], r["assessed"]["numerator"],
             r["assessed_weighted"]["numerator"], r["mandatory"]["numerator"],
             r["near_ids"], r["must_pending"], r["unassessed"], r["gates"],
             r["rec06_gain_ids"], r["rec06_loss_ids"], r["category_binary"], r["proximity_scope"]]
            for r in report["bases"]]
        print("REC12_AUDIT " + json.dumps(compact, ensure_ascii=False, separators=(",", ":")), flush=True)

    def test_mandatory_gate_isolated(self):
        def view(n, d):
            return {"numerator": n, "denominator": d}
        q = {"category": "insufficient", "assessed": view(12, 13),
             "assessed_weighted": view(40, 45), "near_scope": view(7, 13),
             "proximity_scope": view(420, 780),
             "must_pending_ids": ["obernai"], "favorable_signal": True,
             "unfavorable_signal": False}
        self.assertTrue(gate_diagnostics(q)["only_mandatory_gate_blocks_at_least_promising"])
        self.assertEqual(gate_diagnostics(q)["gates"], ["mandatory_evidence_pending"])
        self.assertFalse(gate_diagnostics({**q, "assessed": view(4, 13)})
                         ["only_mandatory_gate_blocks_at_least_promising"])
        self.assertFalse(gate_diagnostics({**q, "favorable_signal": False})
                         ["only_mandatory_gate_blocks_at_least_promising"])
