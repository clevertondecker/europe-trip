"""DATA44A batch: actual REC06/REC10/REC11 coverage delta, no unrelated changes."""
import copy
import json
import unittest
from unittest.mock import patch
from rec06_base_research_model import DATA, load_rec06, composed_rail_detail
from base_recommendation_model import recommend_bases
from test_data37_reconciliation import projection_context
from tools.audit_rec11_evidence import read
from rec06_composed_rail import COMPOSED_KIND, COMPOSED_DURATION, validate_composed_rail
from tools.audit_data40a_catalog import measure

KEYS = {
    ("luxembourg_city", "obernai"),
    ("thionville", "obernai"),
    ("saarbrucken", "obernai"),
    ("saarbrucken", "colmar"),
    ("saarbrucken", "belfort"),
    ("annecy", "obernai"),
    ("annecy", "belfort"),
    ("angers", "belfort"),
    ("le_mans", "belfort"),
    ("le_mans", "obernai"),
    ("rennes", "belfort"),
    ("rennes", "obernai"),
    ("baden_baden", "belfort"),
    ("baden_baden", "obernai"),
    ("karlsruhe", "belfort"),
}


class Data44aAdmissionsTest(unittest.TestCase):
    def test_priority_delta_and_preservation(self):
        after_overlay=load_rec06()
        before_overlay=copy.deepcopy(after_overlay)
        for k in KEYS:
            r=before_overlay["by_pair"].pop(k)
            self.assertEqual(r["kind"],COMPOSED_KIND)
            self.assertEqual(r["duration_kind"],COMPOSED_DURATION)
            detail=composed_rail_detail(r)
            self.assertEqual(len(detail["legs"])-1,r["service_sample"]["transfers"])
            self.assertTrue(all(c["wait_min"]>=15 and not c["operation_verified"] for c in detail["connections"]))
        with patch("tools.audit_data40a_catalog.current_projection_options",return_value={"rec06_overlay":before_overlay}):
            before=measure()
        with patch("tools.audit_data40a_catalog.current_projection_options",return_value={"rec06_overlay":after_overlay}):
            after=measure()
        b={(r["base_id"],r["destination_id"]):r for r in before["pairs"]}
        a={(r["base_id"],r["destination_id"]):r for r in after["pairs"]}
        self.assertEqual(set(a),set(b))
        self.assertEqual({k for k in a if a[k]!=b[k]},KEYS)
        for k in KEYS:
            self.assertFalse(b[k]["usable"])
            self.assertTrue(a[k]["usable"])
            self.assertEqual(a[k]["level"],"C")
        for scope in ("priority_destinations","global"):
            self.assertEqual(after[scope]["usable"]-before[scope]["usable"],len(KEYS))
        print("DATA44A_COVERAGE",json.dumps({"priority_before":before["priority_destinations"],
              "priority_after":after["priority_destinations"],"global_before":before["global"],
              "global_after":after["global"],"gains":sorted(KEYS)},ensure_ascii=False))

    def test_real_minimum_comparison_and_projection_parity(self):
        live=load_rec06()
        before=copy.deepcopy(live)
        for k in KEYS:
            del before["by_pair"][k]
        ids=read("data39a_documentary_recovery_2026_11.json")["scope"]
        _, wishes, scope, discovery, research=projection_context(ids)
        def project(overlay):
            return recommend_bases(wishes,scope,discovery=discovery,research=research,
                                   projection_options={"rec06_overlay":overlay})
        old,new=project(before),project(live)
        # Group membership, comparison scopes and numeric minima must not change.
        for field in ("complete_groups","conditional_comparisons"):
            def arithmetic(result):
                return [{k:g[k] for k in ("base_ids","destination_ids","weighted_minimum_oneway")}
                        for g in result[field]]
            self.assertEqual(arithmetic(old),arithmetic(new),field)
        b={c["base_id"]:c for c in old["candidates"]}
        a={c["base_id"]:c for c in new["candidates"]}
        self.assertEqual(set(a),set(b))
        for base,c in a.items():
            prev=b[base]
            for field in ("weighted_minimum_oneway","minimum_comparable_destination_ids",
                          "raw_rail_evidence"):
                self.assertEqual(c[field],prev[field],(base,field))
            for d,cell in c["evidence"].items():
                if (base,d) not in KEYS:
                    self.assertEqual(cell,prev["evidence"][d],(base,d))
                    continue
                row=live["by_pair"][base,d]
                self.assertEqual(cell["rec06_reference"],row)
                self.assertEqual(cell["display_min"],row["duration_min"])
                self.assertIsNone(cell["fastest_min"])
                self.assertIs(cell["comparison_minimum_eligible"],False)
                self.assertIn(d,c["planning_only_destination_ids"])
                self.assertNotIn(d,c["missing_destination_ids"])
                self.assertIn(d,c["qualification"]["rail_ids"])

    def test_reviewed_regional_rail_and_context_reject_false_claims(self):
        evidence=json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text(encoding="utf-8"))
        live=load_rec06()["by_pair"]
        for destination in ("belfort","colmar","obernai"):
            row=live["saarbrucken",destination]
            detail=validate_composed_rail(row,evidence)
            self.assertEqual(detail["legs"][0]["service"],"TER 86381")
            self.assertEqual(detail["legs"][0]["to"],"Strasbourg")
        row=live["saarbrucken","obernai"]
        for patch_values in ({"line":"S1"},{"kind":"tram_train"},{"service_number":"87159"},
                             {"source_url":"https://example.org/not-a-timetable.pdf"}):
            bad=copy.deepcopy(evidence)
            cap=next(c for c in bad["captures"] if c["id"]=="saar-str-86381")
            cap["rail_mode_evidence"].update(patch_values)
            with self.assertRaises(ValueError):
                validate_composed_rail(row,bad)
        row=live["annecy","belfort"]
        for patch_values in ({"service_date":"2026-12-03"},{"service":"TER 0000"},
                             {"source_url":"https://example.org/forged"},
                             {"scope":"independent_confirmed"},{"relation":"independent"}):
            bad=copy.deepcopy(evidence)
            cap=next(c for c in bad["captures"] if c["id"]=="lyon-mul-9898")
            cap["supporting_observations"][0].update(patch_values)
            with self.assertRaises(ValueError):
                validate_composed_rail(row,bad)
