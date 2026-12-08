"""DATA51C1 round 1D: preserve Swiss endpoint and exact dated bilateral gains."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import audit

ROOT=Path(__file__).resolve().parents[1]/"docs/audits"


class Data51c1Round1DTest(TestCase):
    def test_effective_bilateral_gain(self):
        manifest=json.loads((ROOT/"data51c1_round1d_admissions_2026_12.json").read_text())
        ledger=json.loads((ROOT/"data51c1_round1_attempts_2026_12.json").read_text())
        ledger={"attempts":ledger["attempts"][:24],"closed_rounds":[]}
        expected={"interlaken|kehl":268,"interlaken|offenburg":275,"interlaken|metz":342}
        expected={tuple(k.split("|")):v for k,v in expected.items()}
        live=load_rec06()
        self.assertEqual(len(manifest["admissions"]),3)
        for item in manifest["admissions"]:
            row=item["record"]
            key=row["base_id"],row["destination_id"]
            self.assertEqual(live["by_pair"][key],row)
            self.assertEqual(row["duration_min"],expected[key])
            self.assertEqual(row["origin_station"],"Interlaken West")
            self.assertEqual(row["direction_scope"],"destination_to_base")
            detail=composed_rail_detail(row)
            self.assertEqual([c["wait_min"] for c in detail["connections"]],
                             [22,40] if key[1]=="metz" else [21,43] if key[1]=="kehl" else [21,39])
            self.assertEqual(detail["legs"][0]["service"],"IC61 628" if key[1]=="metz" else "IC61 976")
            self.assertEqual(row["service_sample"]["transfers"],2)
            self.assertEqual(detail["legs"][0]["annual_sections"][0]["from"],"Interlaken West")
            self.assertFalse(row["valid_for_2027"] or row["return_verified"] or detail["operation_verified"])
        def old_sources(research):
            sources=deepcopy(load_economic_sources(research))
            for key in expected:
                del sources["rec06"]["by_pair"][key]
            return sources
        current=run_audit(revision="data51c1-round1d",paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources",side_effect=old_sources):
            previous=run_audit(revision=manifest["baseline"],paris_mandatory=True)
        before,after=audit(previous),audit(current,ledger)
        self.assertEqual(current["baseline"],previous["baseline"])
        def covered(report):
            return {(r["base_id"],d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after)-covered(before),{(b,a) for a,b in expected})
        self.assertFalse(covered(before)-covered(after))
        self.assertEqual(after["next_round"]["attempted_unique_pairs"],24)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"],16)
        self.assertEqual(after["next_round"]["remaining_unique_budget"],96)
        self.assertEqual(after["coverage"]["A"]["bilateral"],before["coverage"]["A"]["bilateral"]+3)
        print("DATA51C1_ROUND1D "+json.dumps({"before":before["coverage"],"after":after["coverage"],
            "attempted":24,"gains":sorted(covered(after)-covered(before))}),flush=True)
