"""DATA51C1 round 2D: exact Basel return and retained contextual options."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from rec06_base_research_model import load_rec06
from tools.audit_data51a_decision_readiness import run_audit
from tools.data52_test_cohort import data53_sources, without_data54
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


class Data51c1Round2DTest(TestCase):
    def test_exact_return_and_context(self):
        manifest = json.loads((ROOT / "data51c1_round2d_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:73], "closed_rounds": [1]}
        item, = manifest["admissions"]
        row = item["record"]
        key = ("basel", "colmar")
        live = without_data54(load_rec06()["by_pair"])
        self.assertEqual(live[key], row)
        self.assertEqual(row["service_sample"], {"date": "2026-12-07", "departure_local": "18:51",
                         "arrival_local": "19:34", "duration_min": 43, "transfers": 0})
        self.assertEqual(item["secondary_capture"]["intermediate_departure"], "19:36")
        self.assertEqual(row["source_crosscheck"]["agreement_kind"], "exact_dated_service")
        self.assertEqual(row["direction_scope"], "destination_to_base")
        self.assertFalse(row["valid_for_2027"] or row["return_verified"])
        context_ids = {"amsterdam", "lauterbrunnen", "riquewihr", "haut_koenigsbourg", "vianden"}
        self.assertEqual({r["origin_id"] for r in manifest["contextual_observations"]}, context_ids)
        for origin in context_ids:
            self.assertNotIn((origin, "colmar"), live)
        def old_sources(research):
            sources = data53_sources(research)
            del sources["rec06"]["by_pair"][key]
            return sources
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=data53_sources):
            current = run_audit(revision="data51c1-round2d", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before = audit(previous, {"attempts": ledger["attempts"][:67], "closed_rounds": [1]})
        after = audit(current, ledger)
        self.assertEqual(current["baseline"], previous["baseline"])
        def covered(report):
            return {(r["base_id"], d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after) - covered(before), {("colmar", "basel")})
        self.assertFalse(covered(before) - covered(after))
        self.assertEqual(after["next_round"]["attempted_unique_pairs"], 60)
        self.assertEqual(after["next_round"]["open_round_used_pairs"], 26)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"], 14)
        self.assertEqual(after["next_round"]["remaining_unique_budget"], 60)
        print("DATA51C1_ROUND2D " + json.dumps({"coverage": after["coverage"],
            "budget": after["budget"]}), flush=True)
