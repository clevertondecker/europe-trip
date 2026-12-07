"""DATA51C1 round 2E: six reviewed return-role routes, exact scope and bounded retries."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


class Data51c1Round2ETest(TestCase):
    def test_exact_gains_and_catalog_scope(self):
        manifest = json.loads((ROOT / "data51c1_round2e_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:82], "closed_rounds": [1]}
        expected = {tuple(k.split("|")): v for k, v in {"basel|kehl":131,"basel|offenburg":138,"colmar|kehl":86,"colmar|offenburg":93,"belfort|kehl":176,"belfort|offenburg":196}.items()}
        self.assertEqual(len(manifest["admissions"]), 6)
        live = load_rec06()
        for item in manifest["admissions"]:
            row = item["record"]
            key = row["base_id"], row["destination_id"]
            self.assertEqual(live["by_pair"][key], row)
            self.assertEqual(row["duration_min"], expected[key])
            self.assertEqual(row["direction_scope"], "destination_to_base" if key[0] == "basel" else "base_to_destination")
            detail = composed_rail_detail(row)
            self.assertTrue(all(c["wait_min"] >= 15 for c in detail["connections"]))
            self.assertFalse(row["valid_for_2027"] or row["return_verified"] or detail["operation_verified"])
        for c in manifest["contextual_observations"]:
            key = c["origin_id"], c["destination_id"]
            attempts = [a for a in ledger["attempts"] if (a["origin_id"], a["destination_id"]) == key]
            self.assertEqual(len(attempts), 2)
            self.assertEqual(attempts[-1]["outcome"], "candidate")
        def old_sources(research):
            sources = deepcopy(load_economic_sources(research))
            for key in expected:
                del sources["rec06"]["by_pair"][key]
            return sources
        current = run_audit(revision="data51c1-round2e", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before = audit(previous, {"attempts": ledger["attempts"][:73], "closed_rounds": [1]})
        after = audit(current, ledger)
        self.assertEqual(current["baseline"], previous["baseline"])
        def covered(report):
            return {(r["base_id"], d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after) - covered(before), {(b, a) for a, b in expected})
        self.assertFalse(covered(before) - covered(after))
        for group in before["coverage"]:
            self.assertEqual(after["coverage"][group]["outbound"], before["coverage"][group]["outbound"])
        self.assertEqual(after["next_round"]["attempted_unique_pairs"], 66)
        self.assertEqual(after["next_round"]["open_round_used_pairs"], 35)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"], 5)
        self.assertEqual(after["next_round"]["remaining_unique_budget"], 54)
        print("DATA51C1_ROUND2E " + json.dumps({"coverage": after["coverage"],
            "budget": after["budget"]}), flush=True)
