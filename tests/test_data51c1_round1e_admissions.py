"""DATA51C1 round 1E: two Paris return compositions and explicit triage limits."""
import json
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from rec06_base_research_model import load_rec06, composed_rail_detail
from tools.audit_data51a_decision_readiness import run_audit
from tools.data52_test_cohort import data53_sources, without_data54
from tools.audit_data51c1_directed_logistics import audit

ROOT=Path(__file__).resolve().parents[1]/"docs/audits"


class Data51c1Round1ETest(TestCase):
    def test_effective_bilateral_gain_and_triage_ledger(self):
        manifest=json.loads((ROOT/"data51c1_round1e_admissions_2026_12.json").read_text())
        ledger=json.loads((ROOT/"data51c1_round1_attempts_2026_12.json").read_text())
        ledger={"attempts":ledger["attempts"][:34],"closed_rounds":[]}
        expected={("paris","haguenau"):(173,32),("paris","baden_baden"):(203,52)}
        self.assertEqual(len(manifest["admissions"]),2)
        live=load_rec06()
        for item in manifest["admissions"]:
            row=item["record"]
            key=row["base_id"],row["destination_id"]
            self.assertEqual(live["by_pair"][key],row)
            self.assertEqual(row["duration_min"],expected[key][0])
            self.assertEqual(row["origin_station"],"Paris Est")
            self.assertEqual(row["direction_scope"],"destination_to_base")
            detail=composed_rail_detail(row)
            self.assertEqual(detail["connections"][0]["wait_min"],expected[key][1])
            self.assertFalse(row["valid_for_2027"] or row["return_verified"] or detail["operation_verified"])
        for origin,dest in [("arras","interlaken"),("trier","interlaken"),("aachen","obernai")]:
            rows=[x for x in ledger["attempts"] if (x["origin_id"],x["destination_id"])==(origin,dest)]
            self.assertEqual({x["outcome"] for x in rows},{"source_unavailable","context_only"})
            self.assertEqual(len(rows),2)
        def old_sources(research):
            sources=data53_sources(research)
            for key in expected:
                del sources["rec06"]["by_pair"][key]
            return sources
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=data53_sources):
            current=run_audit(revision="data51c1-round1e",paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources",side_effect=old_sources):
            previous=run_audit(revision=manifest["baseline"],paris_mandatory=True)
        before,after=audit(previous),audit(current,ledger)
        self.assertEqual(current["baseline"],previous["baseline"])
        def covered(report):
            return {(r["base_id"],d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after)-covered(before),{(b,a) for a,b in expected})
        self.assertFalse(covered(before)-covered(after))
        self.assertEqual(after["next_round"]["attempted_unique_pairs"],31)
        self.assertEqual(after["next_round"]["open_round_remaining_slots"],9)
        self.assertEqual(after["next_round"]["remaining_unique_budget"],89)
        self.assertEqual(after["coverage"]["B"]["bilateral"],before["coverage"]["B"]["bilateral"]+2)
        print("DATA51C1_ROUND1E "+json.dumps({"before":before["coverage"],"after":after["coverage"],
            "attempted":31,"gains":sorted(covered(after)-covered(before))}),flush=True)
