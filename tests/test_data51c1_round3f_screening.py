"""DATA51C1 round 3F: final screening budget and correction of bus calendar."""
import json
from pathlib import Path
from unittest import TestCase
from tools.audit_data51c1_directed_logistics import ledger_state, next_round

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


class Data51c1Round3FTest(TestCase):
    def test_final_screening_is_not_admission(self):
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        manifest = json.loads((ROOT / "data51c1_round3f_screening_2026_12.json").read_text())
        self.assertEqual(ledger["attempts"][103:128], manifest["attempts"])
        self.assertEqual(len(manifest["attempts"]), 25)
        self.assertEqual(len({(a["origin_id"], a["destination_id"]) for a in manifest["attempts"]}), 25)
        self.assertTrue(all(a["outcome"] != "admitted" for a in manifest["attempts"]))
        by_round, by_pair = ledger_state(ledger)
        self.assertEqual(len(by_pair), 108)
        self.assertEqual(len(by_round[3]), 40)
        self.assertEqual(next_round([], ledger)["remaining_round_slots"], 0)
        original = next(a for a in ledger["attempts"] if a["origin_id"] == "haut_koenigsbourg" and a["destination_id"] == "colmar")
        self.assertEqual(original["outcome"], "contract_blocked")
        self.assertIn("INVÁLIDO", original["notes"])
