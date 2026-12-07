"""DATA51C1 round 2B: exact outbound gain, retained original and Vianden blockers."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


class Data51c1Round2BTest(TestCase):
    def test_outbound_and_multimodal_limits(self):
        manifest = json.loads((ROOT / "data51c1_round2b_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:61], "closed_rounds": [1]}
        self.assertEqual(len(manifest["admissions"]), 1)
        item = manifest["admissions"][0]
        key = ("thionville", "freiburg")
        row = item["record"]
        live = load_rec06()
        self.assertEqual(live["by_pair"][key], row)
        self.assertEqual(row["duration_min"], 262)
        self.assertEqual(row["kind"], "official_composed_rail_schedule")
        self.assertEqual(item["original"]["duration_min"], 168)
        self.assertEqual(item["original"]["source_crosscheck"]["status"], "pending")
        detail = composed_rail_detail(row)
        self.assertEqual([c["wait_min"] for c in detail["connections"]], [15, 68])
        self.assertFalse(row["valid_for_2027"] or row["return_verified"] or detail["operation_verified"])
        for origin in ("kehl", "offenburg", "saint_louis", "selestat"):
            attempts = [a for a in ledger["attempts"] if (a["origin_id"], a["destination_id"]) == (origin, "vianden")]
            self.assertEqual(len(attempts), 2)
            self.assertEqual({a["outcome"] for a in attempts}, {"context_only", "source_unavailable"})
        def old_sources(research):
            sources = deepcopy(load_economic_sources(research))
            sources["rec06"]["by_pair"][key] = deepcopy(item["original"])
            return sources
        current = run_audit(revision="data51c1-round2b", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before = audit(previous, {"attempts": ledger["attempts"][:52], "closed_rounds": [1]})
        after = audit(current, ledger)
        self.assertEqual(after["coverage"]["B"]["outbound"], before["coverage"]["B"]["outbound"] + 1)
        for group in before["coverage"]:
            self.assertEqual(after["coverage"][group]["bilateral"], before["coverage"][group]["bilateral"])
            if group != "B":
                self.assertEqual(after["coverage"][group]["outbound"], before["coverage"][group]["outbound"])
        self.assertEqual(after["next_round"]["round"], 2)
        self.assertEqual(after["next_round"]["attempted_unique_pairs"], 54)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"], 26)
        self.assertEqual(after["next_round"]["remaining_unique_budget"], 66)
        print("DATA51C1_ROUND2B " + json.dumps({"before": before["coverage"], "after": after["coverage"],
            "plan": after["next_round"], "budget": after["budget"]}), flush=True)
