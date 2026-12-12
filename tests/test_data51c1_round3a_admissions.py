"""DATA51C1 round 3A: close round two and admit exact Freiburg compositions."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import audit
from tools.data52_test_cohort import without_data62

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"

class Data51c1Round3ATest(TestCase):
    def test_delta_and_final_round(self):
        manifest = json.loads((ROOT / "data51c1_round3a_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:93], "closed_rounds": [1, 2]}
        expected = {("freiburg", "metz"): 220, ("freiburg", "selestat"): 123}
        live = without_data62(load_rec06()["by_pair"])
        self.assertEqual(len(manifest["admissions"]), 1)
        self.assertEqual(len(manifest["contextual_valid_compositions"]), 1)
        for item in manifest["admissions"] + manifest["contextual_valid_compositions"]:
            row = item["record"]
            key = row["base_id"], row["destination_id"]
            self.assertEqual(live[key], row)
            self.assertEqual(row["duration_min"], expected[key])
            self.assertEqual(row["direction_scope"], "base_to_destination")
            detail = composed_rail_detail(row)
            self.assertTrue(all(c["wait_min"] >= 15 for c in detail["connections"]))
            self.assertFalse(row["valid_for_2027"] or row["return_verified"] or detail["operation_verified"])
        for dest in ("kehl", "offenburg", "mulhouse", "colmar"):
            self.assertNotIn(("freiburg", dest), live)
        def current_sources(research):
            sources = deepcopy(load_economic_sources(research))
            sources["rec06"]["by_pair"] = without_data62(sources["rec06"]["by_pair"])
            return sources
        def old_sources(research):
            sources = current_sources(research)
            for key in expected:
                del sources["rec06"]["by_pair"][key]
            return sources
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=current_sources):
            current = run_audit(revision="data51c1-round3a", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before = audit(previous, {"attempts": ledger["attempts"][:87], "closed_rounds": [1, 2]})
        after = audit(current, ledger)
        self.assertEqual(current["baseline"], previous["baseline"])
        def covered(report):
            return {(r["base_id"], d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after) - covered(before), {("selestat", "freiburg")})
        def inbound(report, base, dest):
            return next(d["inbound"] for r in report["rows"] if r["base_id"] == base
                        for d in r["destinations"] if d["destination_id"] == dest)
        for field in ("status", "minutes", "source_url"):
            self.assertEqual(inbound(after, "metz", "freiburg").get(field),
                             inbound(before, "metz", "freiburg").get(field))
        self.assertEqual(inbound(after, "metz", "freiburg")["source_url"],
                         manifest["contextual_valid_compositions"][0]["prior_reference"]["source_url"])
        self.assertFalse(covered(before) - covered(after))
        self.assertEqual(after["next_round"]["round"], 3)
        self.assertEqual(after["next_round"]["attempted_unique_pairs"], 77)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"], 34)
        print("DATA51C1_ROUND3A " + json.dumps({"coverage": after["coverage"], "budget": after["budget"]}), flush=True)
