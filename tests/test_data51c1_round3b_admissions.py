"""DATA51C1 round 3B: four evening compositions, no changes to public outbound scope."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


class Data51c1Round3BTest(TestCase):
    def test_exact_delta_and_budget(self):
        manifest = json.loads((ROOT / "data51c1_round3b_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:97], "closed_rounds": [1, 2]}
        expected = {tuple(k.split("|")): v for k, v in {"belfort|metz":213,"belfort|saint_louis":84,"belfort|selestat":101,"colmar|metz":123}.items()}
        live = load_rec06()["by_pair"]
        self.assertEqual(len(manifest["admissions"]), 0)
        self.assertEqual(len(manifest["contextual_valid_compositions"]), 4)
        for item in manifest["contextual_valid_compositions"]:
            row = item["record"]
            key = row["base_id"], row["destination_id"]
            self.assertEqual(live[key], row)
            self.assertEqual(row["duration_min"], expected[key])
            self.assertEqual(row["direction_scope"], "base_to_destination")
            self.assertEqual(row["service_date"], "2026-12-08")
            detail = composed_rail_detail(row)
            self.assertTrue(all(c["wait_min"] >= 15 for c in detail["connections"]))
            self.assertFalse(row["valid_for_2027"] or row["return_verified"] or detail["operation_verified"])
        self.assertEqual(live["belfort", "saint_louis"]["destination_station"], "Saint-Louis")
        self.assertEqual(live["colmar", "metz"]["service_sample"]["departure_local"], "19:06")
        def old_sources(research):
            sources = deepcopy(load_economic_sources(research))
            for key in expected:
                del sources["rec06"]["by_pair"][key]
            return sources
        current = run_audit(revision="data51c1-round3b", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before = audit(previous, {"attempts": ledger["attempts"][:93], "closed_rounds": [1, 2]})
        after = audit(current, ledger)
        self.assertEqual(current["baseline"], previous["baseline"])
        def covered(report):
            return {(r["base_id"], d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after), covered(before))
        def inbound(report, base, dest):
            return next(d["inbound"] for r in report["rows"] if r["base_id"] == base
                        for d in r["destinations"] if d["destination_id"] == dest)
        for item in manifest["contextual_valid_compositions"]:
            row = item["record"]
            base, dest = row["destination_id"], row["base_id"]
            for field in ("status", "minutes", "source_url"):
                self.assertEqual(inbound(after, base, dest).get(field),
                                 inbound(before, base, dest).get(field))
            self.assertEqual(inbound(after, base, dest)["source_url"], item["prior_reference"]["source_url"])
        self.assertFalse(covered(before) - covered(after))
        for group in before["coverage"]:
            self.assertEqual(after["coverage"][group]["outbound"], before["coverage"][group]["outbound"])
        plan = after["next_round"]
        self.assertEqual(plan["round"], 3)
        self.assertEqual(plan["attempted_unique_pairs"], 81)
        self.assertEqual(plan["open_round_used_pairs"], 10)
        self.assertEqual(plan["open_round_remaining_slots"], 30)
        self.assertEqual(plan["remaining_unique_budget"], 39)
        print("DATA51C1_ROUND3B " + json.dumps({"coverage": after["coverage"], "budget": after["budget"]}), flush=True)
