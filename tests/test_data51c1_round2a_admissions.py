"""DATA51C1 round 2A: preserve gains and close round one without counting retries twice."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data51a_decision_readiness import run_audit
from tools.data52_test_cohort import data53_sources
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


class Data51c1Round2ATest(TestCase):
    def test_exact_gains_and_round_transition(self):
        manifest = json.loads((ROOT / "data51c1_round2a_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:52], "closed_rounds": [1]}
        expected = {tuple(k.split("|")): v for k, v in {"interlaken|karlsruhe":331,"obernai|karlsruhe":170,"paris|karlsruhe":223,"interlaken|saverne":279,"obernai|saverne":106,"paris|saverne":165,"interlaken|thionville":400,"obernai|thionville":149,"paris|thionville":136}.items()}
        self.assertEqual(len(manifest["admissions"]), 9)
        live = load_rec06()
        for item in manifest["admissions"]:
            row = item["record"]
            key = row["base_id"], row["destination_id"]
            self.assertEqual(live["by_pair"][key], row)
            self.assertEqual(row["duration_min"], expected[key])
            self.assertEqual(row["direction_scope"], "destination_to_base")
            if key[0] == "interlaken":
                self.assertEqual(row["origin_station"], "Interlaken West")
            detail = composed_rail_detail(row)
            self.assertTrue(all(c["wait_min"] >= 15 for c in detail["connections"]))
            self.assertFalse(row["valid_for_2027"] or row["return_verified"] or detail["operation_verified"])
        def old_sources(research):
            sources = data53_sources(research)
            for key in expected:
                del sources["rec06"]["by_pair"][key]
            return sources
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=data53_sources):
            current = run_audit(revision="data51c1-round2a", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before = audit(previous, {"attempts": ledger["attempts"][:43], "closed_rounds": [1]})
        after = audit(current, ledger)
        self.assertEqual(current["baseline"], previous["baseline"])
        def covered(report):
            return {(r["base_id"], d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after) - covered(before), {(b, a) for a, b in expected})
        self.assertFalse(covered(before) - covered(after))
        self.assertEqual(after["next_round"]["round"], 2)
        self.assertEqual(after["next_round"]["attempted_unique_pairs"], 49)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"], 31)
        self.assertEqual(after["next_round"]["remaining_unique_budget"], 71)
        self.assertEqual(after["coverage"]["B"]["bilateral"], before["coverage"]["B"]["bilateral"] + 9)
        print("DATA51C1_ROUND2A " + json.dumps({"before": before["coverage"], "after": after["coverage"],
            "plan": after["next_round"], "budget": after["budget"]}), flush=True)
