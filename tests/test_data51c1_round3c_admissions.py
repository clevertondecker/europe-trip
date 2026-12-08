"""DATA51C1 round 3C: terminal service retry and accurate coverage."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from rec06_base_research_model import load_rec06
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"

class Data51c1Round3CTest(TestCase):
    def test_terminal_service_and_actual_gain(self):
        manifest = json.loads((ROOT / "data51c1_round3c_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:98], "closed_rounds": [1, 2]}
        row = manifest["admissions"][0]["record"]
        key = ("basel", "mulhouse")
        self.assertEqual(load_rec06()["by_pair"][key], row)
        self.assertEqual(row["service_sample"], {"date": "2026-12-09", "departure_local": "17:08", "arrival_local": "17:39", "duration_min": 31, "transfers": 0})
        self.assertEqual(row["source_crosscheck"]["agreement_kind"], "exact_dated_service")
        self.assertFalse(row["valid_for_2027"] or row["return_verified"])
        def old_sources(research):
            sources = deepcopy(load_economic_sources(research))
            del sources["rec06"]["by_pair"][key]
            return sources
        current = run_audit(revision="data51c1-round3c", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before = audit(previous, {"attempts": ledger["attempts"][:97], "closed_rounds": [1, 2]})
        after = audit(current, ledger)
        def covered(report):
            return {(r["base_id"], d["destination_id"]) for r in report["rows"] for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after) - covered(before), {("mulhouse", "basel")})
        self.assertFalse(covered(before) - covered(after))
        self.assertEqual(current["baseline"], previous["baseline"])
        self.assertEqual(after["next_round"]["attempted_unique_pairs"], 81)
        self.assertEqual(after["next_round"]["open_round_used_pairs"], 11)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"], 29)
        print("DATA51C1_ROUND3C " + json.dumps({"coverage": after["coverage"], "plan": after["next_round"]}), flush=True)
