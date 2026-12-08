"""DATA51C1 round 2C: exact dated direct returns, same feed, no outbound changes."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


class Data51c1Round2CTest(TestCase):
    def test_exact_dated_returns_and_retry_budget(self):
        manifest = json.loads((ROOT / "data51c1_round2c_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:67], "closed_rounds": [1]}
        expected = {"colmar":145,"strasbourg":105,"metz":90,"mulhouse":179,"dijon":178}
        live = load_rec06()
        self.assertEqual(len(manifest["admissions"]), 5)
        for item in manifest["admissions"]:
            row = item["record"]
            key = ("paris", row["destination_id"])
            self.assertEqual(live["by_pair"][key], row)
            self.assertEqual(row["direction_scope"], "destination_to_base")
            self.assertEqual(row["duration_min"], expected[key[1]])
            self.assertEqual(row["service_sample"]["transfers"], 0)
            review = row["source_crosscheck"]
            self.assertEqual(review["agreement_kind"], "exact_dated_service")
            self.assertEqual(review["concordance"], "same_duration_shared_operator_feed")
            self.assertEqual([o["feed_relation"] for o in review["observations"]], ["operator", "same_operator_feed"])
            for field in ("service_id", "service_date", "departure_local", "arrival_local"):
                self.assertEqual(review["observations"][0][field], review["observations"][1][field])
            self.assertFalse(row["valid_for_2027"] or row["return_verified"])
        self.assertNotIn(("paris", "belfort"), live["by_pair"])
        self.assertEqual(manifest["contextual_observations"][0]["status"], "candidate")
        for dest in (*expected, "belfort"):
            attempts = [a for a in ledger["attempts"] if (a["origin_id"], a["destination_id"]) == ("paris", dest)]
            self.assertEqual(len(attempts), 2)
            self.assertEqual([a["round"] for a in attempts], [1, 2])
        def old_sources(research):
            sources = deepcopy(load_economic_sources(research))
            for dest in expected:
                del sources["rec06"]["by_pair"][("paris", dest)]
            return sources
        current = run_audit(revision="data51c1-round2c", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before = audit(previous, {"attempts": ledger["attempts"][:61], "closed_rounds": [1]})
        after = audit(current, ledger)
        self.assertEqual(current["baseline"], previous["baseline"])
        def covered(report):
            return {(r["base_id"], d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after) - covered(before), {(dest, "paris") for dest in expected})
        self.assertFalse(covered(before) - covered(after))
        for group in before["coverage"]:
            self.assertEqual(after["coverage"][group]["outbound"], before["coverage"][group]["outbound"])
        self.assertEqual(after["next_round"]["attempted_unique_pairs"], 54)
        self.assertEqual(after["next_round"]["open_round_used_pairs"], 20)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"], 20)
        self.assertEqual(after["next_round"]["remaining_unique_budget"], 66)
        print("DATA51C1_ROUND2C " + json.dumps({"coverage": after["coverage"],
            "budget": after["budget"]}), flush=True)
