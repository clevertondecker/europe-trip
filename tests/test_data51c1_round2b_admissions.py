"""DATA51C1 round 2B: contextual evidence does not replace historical route or alter coverage."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tools.data52_test_cohort import data53_sources

from rec06_base_research_model import load_rec06
from tools.audit_data51a_decision_readiness import run_audit
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


class Data51c1Round2BTest(TestCase):
    def test_contextual_evidence_and_multimodal_limits(self):
        manifest = json.loads((ROOT / "data51c1_round2b_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:61], "closed_rounds": [1]}
        self.assertEqual(manifest["admissions"], [])
        self.assertEqual(len(manifest["contextual_observations"]), 1)
        item = manifest["contextual_observations"][0]
        key = ("thionville", "freiburg")
        self.assertEqual(item["status"], "context_only")
        self.assertEqual(load_rec06()["by_pair"][key], item["original"])
        self.assertEqual(item["original"]["duration_min"], 168)
        self.assertEqual(item["original"]["source_crosscheck"]["status"], "pending")
        row = item["record"]
        self.assertEqual(row["duration_min"], 262)
        self.assertEqual(row["duration_kind"], "composed_schedule_elapsed")
        self.assertFalse(row["valid_for_2027"] or row["return_verified"])
        journey = item["journey"]
        self.assertFalse(journey["operation_verified"])
        self.assertEqual(journey["id"], row["composition_id"])
        captures = {c["id"]: c for c in item["captures"]}
        self.assertEqual(set(captures), set(item["capture_ids"]))
        legs = journey["legs"]
        self.assertEqual(legs[0]["from"], row["origin_station"])
        self.assertEqual(legs[-1]["to"], row["destination_station"])
        def mins(clock):
            h, m = map(int, clock.split(":"))
            return h * 60 + m
        for leg in legs:
            capture = captures[leg["capture_id"]]
            self.assertEqual(capture["service_date"], row["service_date"])
            self.assertEqual(capture["direct_option"]["service"], leg["service"])
            self.assertEqual(capture["page_origin"], leg["from"])
            self.assertEqual(capture["page_destination"], leg["to"])
            self.assertEqual(capture["direct_option"]["departure"], leg["departure"])
            self.assertEqual(capture["direct_option"]["arrival"], leg["arrival"])
            self.assertEqual(capture["direct_option"]["duration_min"],
                             mins(leg["arrival"]) - mins(leg["departure"]))
        waits = []
        for left, right, connection in zip(legs, legs[1:], journey["connections"]):
            self.assertEqual(left["to"], right["from"])
            self.assertEqual(left["to_station_id"], right["from_station_id"])
            self.assertEqual(connection["station"], left["to"])
            self.assertFalse(connection["operation_verified"])
            wait = mins(right["departure"]) - mins(left["arrival"])
            self.assertEqual(connection["wait_min"], wait)
            waits.append(wait)
        self.assertEqual(waits, [15, 68])
        self.assertEqual(mins(legs[-1]["arrival"]) - mins(legs[0]["departure"]), 262)
        for origin in ("kehl", "offenburg", "saint_louis", "selestat"):
            attempts = [a for a in ledger["attempts"] if (a["origin_id"], a["destination_id"]) == (origin, "vianden")]
            self.assertEqual(len(attempts), 2)
            self.assertEqual({a["outcome"] for a in attempts}, {"context_only", "source_unavailable"})
        attempt = [a for a in ledger["attempts"] if (a["origin_id"], a["destination_id"]) == key]
        self.assertEqual(len(attempt), 1)
        self.assertEqual(attempt[0]["outcome"], "context_only")
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=data53_sources):
            current = run_audit(revision="data51c1-round2b-context", paris_mandatory=True)
        before = audit(current, {"attempts": ledger["attempts"][:52], "closed_rounds": [1]})
        after = audit(current, ledger)
        self.assertEqual(after["coverage"], before["coverage"])
        self.assertEqual(next(r for r in after["rows"] if r["base_id"] == "thionville")["category"], "promising")
        self.assertEqual(after["next_round"]["round"], 2)
        self.assertEqual(after["next_round"]["attempted_unique_pairs"], 54)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"], 26)
        self.assertEqual(after["next_round"]["remaining_unique_budget"], 66)
        print("DATA51C1_ROUND2B_CONTEXT " + json.dumps({"coverage": after["coverage"],
            "budget": after["budget"]}), flush=True)
