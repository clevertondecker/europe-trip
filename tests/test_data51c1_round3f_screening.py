"""DATA51C1 round 3F: final screening budget and correction of bus calendar."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from copy import deepcopy
from tools.audit_data51c1_directed_logistics import audit, ledger_state, next_round
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


# Keep the completed DATA51C1 cohort fixed while DATA52 separately measures
# the later admissions. Do not remove any historical admission.
def data51c1_sources(research):
    sources = deepcopy(load_economic_sources(research))
    for key in (("obernai", "strasbourg"), ("strasbourg", "mulhouse"),
                ("riquewihr", "mulhouse"), ("riquewihr", "strasbourg"),
                ("lauterbrunnen", "mulhouse"), ("lauterbrunnen", "strasbourg"),
                ("amsterdam", "mulhouse"), ("amsterdam", "strasbourg"),
                ("haut_koenigsbourg", "mulhouse"), ("haut_koenigsbourg", "strasbourg"),
                ("vianden", "mulhouse"), ("vianden", "strasbourg")):
        row = sources["rec06"]["by_pair"].get(key)
        if row and row.get("notes", "").startswith("DATA52:"):
            del sources["rec06"]["by_pair"][key]
    return sources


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
        self.assertEqual(ledger["closed_rounds"], [1, 2, 3])
        self.assertEqual([len(by_round[n]) for n in (1, 2, 3)], [40, 40, 40])
        self.assertEqual(len(ledger["attempts"]), 128)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=data51c1_sources):
            result = audit(run_audit(revision="data51c1-final", paris_mandatory=True), ledger)
        plan = result["next_round"]
        self.assertIsNone(plan["round"])
        self.assertEqual(plan["stop_reason"], "round_limit")
        self.assertEqual(plan["remaining_round_slots"], 0)
        self.assertEqual(plan["remaining_unique_budget"], 12)
        self.assertEqual(plan["optimistic_remaining_pair_capacity"], 0)
        self.assertEqual(plan["planned_pairs"], [])
        self.assertEqual(plan["retry_candidates"], [])
        self.assertFalse(result["targets_met"])
        self.assertFalse(result["uniform_core_complete"])
        self.assertTrue(result["budget"]["cannot_meet_all_targets_with_remaining_new_pairs"])
        self.assertEqual({g: (c["outbound"], c["bilateral"], c["nonlocal"])
                          for g, c in result["coverage"].items()},
                         {"A": (94, 56, 102), "B": (68, 40, 90),
                          "C": (50, 10, 64), "uniform": (132, 21, 182)})
        latest = {(a["origin_id"], a["destination_id"]): a["outcome"]
                  for a in ledger["attempts"]}
        self.assertEqual(sum(v == "admitted" for v in latest.values()), 55)
        print("DATA51C1_FINAL " + json.dumps({"coverage": result["coverage"],
              "budget": result["budget"], "plan": plan}), flush=True)
        original = next(a for a in ledger["attempts"] if a["origin_id"] == "haut_koenigsbourg" and a["destination_id"] == "colmar")
        self.assertEqual(original["outcome"], "contract_blocked")
        self.assertIn("INVÁLIDO", original["notes"])
