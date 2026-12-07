"""DATA51C1 round 1: verify actual directed gain, not a ledger declaration."""
import json
from pathlib import Path
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import audit, pair

ROOT=Path(__file__).resolve().parents[1]/"docs/audits"


class Data51c1Round1Test(TestCase):
    def test_round1_real_gain(self):
        manifest=json.loads((ROOT/"data51c1_round1_admissions_2026_12.json").read_text())
        ledger=json.loads((ROOT/"data51c1_round1_attempts_2026_12.json").read_text())
        # Freeze first sub-batch even as the round ledger grows.
        ledger={"attempts":ledger["attempts"][:9],"closed_rounds":[]}
        expected={("obernai","colmar"):84,("obernai","mulhouse"):107}
        live=load_rec06()
        self.assertEqual(len(manifest["admissions"]),2)
        for item in manifest["admissions"]:
            record=item["record"]
            key=record["base_id"],record["destination_id"]
            self.assertEqual(record,live["by_pair"][key])
            self.assertEqual(record["duration_min"],expected[key])
            self.assertEqual(record["direction_scope"],"destination_to_base")
            detail=composed_rail_detail(record)
            self.assertEqual([c["wait_min"] for c in detail["connections"]],[22])
            self.assertFalse(record["return_verified"] or record["valid_for_2027"] or detail["operation_verified"])
        def old_sources(research):
            sources=deepcopy(load_economic_sources(research))
            for key in expected:
                del sources["rec06"]["by_pair"][key]
            return sources
        after_source=run_audit(revision="data51c1-round1",paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources",side_effect=old_sources):
            before_source=run_audit(revision=manifest["baseline"],paris_mandatory=True)
        before=audit(before_source)
        after=audit(after_source,ledger)
        self.assertEqual(after_source["baseline"],before_source["baseline"])
        def covered(report):
            return {(r["base_id"],d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after)-covered(before),{("colmar","obernai"),("mulhouse","obernai")})
        self.assertFalse(covered(before)-covered(after))
        for row in after["rows"]:
            for d in row["destinations"]:
                if (d["destination_id"],row["base_id"]) in expected:
                    self.assertEqual(d["inbound"]["status"],"recovered_reference")
                    self.assertEqual(d["inbound"]["minutes"],expected[d["destination_id"],row["base_id"]])
        self.assertEqual(after["next_round"]["attempted_unique_pairs"],9)
        self.assertEqual(after["next_round"]["round"],1)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"],31)
        self.assertEqual(after["next_round"]["remaining_unique_budget"],111)
        self.assertEqual(after["coverage"]["A"]["bilateral"],before["coverage"]["A"]["bilateral"]+2)
        print("DATA51C1_ROUND1 "+json.dumps({"before":before["coverage"],"after":after["coverage"],
            "budget":after["budget"],"attempted":9,"gains":sorted(covered(after)-covered(before))}),flush=True)
