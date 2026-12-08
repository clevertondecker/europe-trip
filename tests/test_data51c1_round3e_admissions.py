"""DATA51C1 round 3E: exact intermediate arrival and public coverage delta."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from rec06_base_research_model import load_rec06
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"

class Data51c1Round3ETest(TestCase):
    def test_exact_dated_intermediate_arrivals_and_gain(self):
        manifest = json.loads((ROOT / "data51c1_round3e_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:103], "closed_rounds": [1, 2]}
        keys = {("basel", "saint_louis"), ("basel", "selestat")}
        for item in manifest["admissions"]:
            row = item["record"]
            key = (row["base_id"], row["destination_id"])
            self.assertIn(key, keys)
            self.assertEqual(load_rec06()["by_pair"][key], row)
            self.assertEqual(row["service_sample"]["transfers"], 0)
            self.assertFalse(row["valid_for_2027"] or row["return_verified"])
            self.assertEqual(row["source_crosscheck"]["agreement_kind"], "exact_dated_service")
        def old_sources(research):
            sources = deepcopy(load_economic_sources(research))
            for key in keys:
                del sources["rec06"]["by_pair"][key]
            return sources
        current = run_audit(revision="data51c1-round3e", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before = audit(previous, {"attempts": ledger["attempts"][:101], "closed_rounds": [1, 2]})
        after = audit(current, ledger)
        def covered(report):
            return {(r["base_id"], d["destination_id"]) for r in report["rows"] for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after) - covered(before), {("saint_louis", "basel"), ("selestat", "basel")})
        self.assertFalse(covered(before) - covered(after))
        self.assertEqual(current["baseline"], previous["baseline"])
        self.assertEqual(after["next_round"]["attempted_unique_pairs"], 83)
        self.assertEqual(after["next_round"]["open_round_used_pairs"], 15)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"], 25)
        print("DATA51C1_ROUND3E " + json.dumps({"coverage": after["coverage"], "plan": after["next_round"]}), flush=True)
