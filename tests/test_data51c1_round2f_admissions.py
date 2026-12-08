"""DATA51C1 round 2F: exact return delta and full round budget."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import audit

ROOT = Path(__file__).resolve().parents[1] / "docs/audits"


class Data51c1Round2FTest(TestCase):
    def test_exact_delta_and_round_limit(self):
        manifest = json.loads((ROOT / "data51c1_round2f_admissions_2026_12.json").read_text())
        ledger = json.loads((ROOT / "data51c1_round1_attempts_2026_12.json").read_text())
        ledger = {"attempts": ledger["attempts"][:87], "closed_rounds": [1]}
        keys = {("basel", "metz"), ("basel", "strasbourg")}
        live = load_rec06()["by_pair"]
        self.assertEqual(len(manifest["admissions"]), 2)
        for item in manifest["admissions"]:
            row = item["record"]
            self.assertEqual(live[row["base_id"], row["destination_id"]], row)
            self.assertEqual(row["direction_scope"], "destination_to_base")
            self.assertFalse(row["valid_for_2027"] or row["return_verified"])
        metz = live["basel", "metz"]
        self.assertEqual(metz["duration_min"], 205)
        self.assertEqual([c["wait_min"] for c in composed_rail_detail(metz)["connections"]], [40])
        direct = live["basel", "strasbourg"]
        self.assertEqual(direct["duration_min"], 78)
        self.assertEqual(direct["source_crosscheck"]["agreement_kind"], "exact_dated_service")
        self.assertEqual(direct["service_date"], "2026-12-08")
        # The round 2F candidates were not admitted at that time. Later
        # exact dated retries may qualify them, but only via their own manifest.
        later_3e = json.loads((ROOT / "data51c1_round3e_admissions_2026_12.json").read_text())
        later_rows = {(item["record"]["base_id"], item["record"]["destination_id"]): item["record"]
                      for item in later_3e["admissions"]}
        for dest in ("saint_louis", "selestat"):
            key = ("basel", dest)
            self.assertIn(key, later_rows)
            self.assertEqual(live[key], later_rows[key])
            self.assertEqual(live[key]["source_crosscheck"]["agreement_kind"], "exact_dated_service")
            self.assertTrue(any(a["origin_id"] == "basel" and a["destination_id"] == dest
                                and a["outcome"] == "candidate" for a in ledger["attempts"]))
        # A later, separate retry establishes Mulhouse with a different dated terminal train.
        if ("basel", "mulhouse") in live:
            later = json.loads((ROOT / "data51c1_round3c_admissions_2026_12.json").read_text())
            self.assertEqual(live["basel", "mulhouse"], later["admissions"][0]["record"])
            self.assertEqual(live["basel", "mulhouse"]["service_date"], "2026-12-09")
        def old_sources(research):
            sources = deepcopy(load_economic_sources(research))
            for key in keys:
                del sources["rec06"]["by_pair"][key]
            return sources
        current = run_audit(revision="data51c1-round2f", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=old_sources):
            previous = run_audit(revision=manifest["baseline"], paris_mandatory=True)
        before = audit(previous, {"attempts": ledger["attempts"][:82], "closed_rounds": [1]})
        after = audit(current, ledger)
        self.assertEqual(current["baseline"], previous["baseline"])
        def covered(report):
            return {(r["base_id"], d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after) - covered(before), {(b, a) for a, b in keys})
        self.assertFalse(covered(before) - covered(after))
        for group in before["coverage"]:
            self.assertEqual(after["coverage"][group]["outbound"], before["coverage"][group]["outbound"])
        plan = after["next_round"]
        self.assertEqual(plan["attempted_unique_pairs"], 71)
        self.assertEqual(plan["open_round_used_pairs"], 40)
        self.assertEqual(plan["open_round_remaining_slots"], 0)
        self.assertEqual(plan["remaining_unique_budget"], 49)
        self.assertEqual(plan["remaining_round_slots"], 40)
        print("DATA51C1_ROUND2F " + json.dumps({"coverage": after["coverage"], "budget": after["budget"]}), flush=True)
