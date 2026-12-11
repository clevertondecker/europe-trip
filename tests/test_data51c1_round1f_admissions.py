"""DATA51C1 round 1F: exact bilateral gains and full first-round accounting."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data51a_decision_readiness import run_audit
from tools.data52_test_cohort import data53_sources, without_data54
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


class Data51c1Round1FTest(TestCase):
    def test_exact_gains_and_first_round_budget(self):
        manifest = json.loads((ROOT / "data51c1_round1f_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:43], "closed_rounds": []}
        expected = {tuple(k.split("|")): v for k, v in {"obernai|metz":102,"interlaken|baden_baden":326,"obernai|baden_baden":113,"interlaken|belfort":216,"obernai|belfort":195,"interlaken|dijon":324,"obernai|dijon":176,"interlaken|haguenau":259,"obernai|haguenau":86}.items()}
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
            current = run_audit(revision="data51c1-round1f", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before, after = audit(previous), audit(current, ledger)
        self.assertEqual(current["baseline"], previous["baseline"])
        def covered(report):
            return {(r["base_id"], d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after) - covered(before), {(b, a) for a, b in expected})
        self.assertFalse(covered(before) - covered(after))
        self.assertEqual(after["next_round"]["attempted_unique_pairs"], 40)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"], 0)
        self.assertEqual(after["next_round"]["remaining_unique_budget"], 80)
        self.assertEqual(after["coverage"]["A"]["bilateral"], before["coverage"]["A"]["bilateral"] + 1)
        self.assertEqual(after["coverage"]["B"]["bilateral"], before["coverage"]["B"]["bilateral"] + 8)
        print("DATA51C1_ROUND1F " + json.dumps({"before": before["coverage"], "after": after["coverage"],
            "attempted": 40, "gains": sorted(covered(after) - covered(before))}), flush=True)
