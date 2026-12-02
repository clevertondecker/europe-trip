"""DATA44B batch: actual REC06/REC10/REC11 coverage delta, no unrelated changes."""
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

RAIL_KEYS = {
    ("lorrach", "interlaken"),
    ("lorrach", "belfort"),
    ("lorrach", "obernai"),
    ("luxembourg_city", "interlaken"),
    ("thionville", "interlaken"),
    ("saarbrucken", "interlaken"),
    ("saverne", "interlaken"),
    ("angers", "interlaken"),
    ("le_mans", "interlaken"),
    ("rennes", "interlaken"),
    ("annecy", "interlaken"),
}
SECONDARY_KEYS = {
    ("dijon", "riquewihr"),
    ("besancon", "riquewihr"),
    ("luxembourg_city", "riquewihr"),
    ("saarbrucken", "riquewihr"),
    ("annecy", "riquewihr"),
    ("liege", "riquewihr"),
    ("karlsruhe", "vianden"),
    ("mulhouse", "vianden"),
    ("thionville", "vianden"),
}
KEYS = RAIL_KEYS | SECONDARY_KEYS


class Data44bAdmissionsTest(unittest.TestCase):
    def test_priority_delta_and_preservation(self):
        after_overlay=load_rec06()
        before_overlay=copy.deepcopy(after_overlay)
        for k in KEYS:
            r=before_overlay["by_pair"].pop(k)
            if k in RAIL_KEYS:
                self.assertEqual(r["kind"],COMPOSED_KIND)
                self.assertEqual(r["duration_kind"],COMPOSED_DURATION)
                detail=composed_rail_detail(r)
                self.assertEqual(len(detail["legs"])-1,r["service_sample"]["transfers"])
                self.assertTrue(all(c["wait_min"]>=15 and not c["operation_verified"] for c in detail["connections"]))
            else:
                self.assertEqual(r["kind"],"secondary_complete_option")
                self.assertEqual(r["mode"],"multimodal")
                self.assertEqual(r["duration_kind"],"published_option_duration")
                self.assertIsNone(r["service_date"])
                self.assertIsNone(r["service_sample"])
                self.assertFalse(r["return_verified"])
                self.assertFalse(r["valid_for_2027"])
        with patch("tools.audit_data40a_catalog.current_projection_options",return_value={"rec06_overlay":before_overlay}):
            before=measure()
        with patch("tools.audit_data40a_catalog.current_projection_options",return_value={"rec06_overlay":after_overlay}):
            after=measure()
        b={(r["base_id"],r["destination_id"]):r for r in before["pairs"]}
        a={(r["base_id"],r["destination_id"]):r for r in after["pairs"]}
        self.assertEqual(set(a),set(b))
        self.assertEqual(a["nancy","interlaken"],b["nancy","interlaken"])
        self.assertEqual({k for k in a if a[k]!=b[k]},KEYS)
        for k in KEYS:
            self.assertFalse(b[k]["usable"])
            self.assertTrue(a[k]["usable"])
            self.assertEqual(a[k]["level"],"C")
        for scope in ("priority_destinations","global"):
            self.assertEqual(after[scope]["usable"]-before[scope]["usable"],len(KEYS))
        print("DATA44B_COVERAGE",json.dumps({"priority_before":before["priority_destinations"],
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
                self.assertIsNone(cell["fastest_min"])
                if (base,d) in RAIL_KEYS:
                    self.assertEqual(cell["display_min"],row["duration_min"])
                    self.assertIs(cell["comparison_minimum_eligible"],False)
                    self.assertIn(d,c["planning_only_destination_ids"])
                    self.assertNotIn(d,c["missing_destination_ids"])
                    self.assertIn(d,c["qualification"]["rail_ids"])
                else:
                    self.assertEqual(cell["category"],"no_time")
                    self.assertEqual(cell["display_min"],prev["evidence"][d]["display_min"])
                    self.assertEqual(c["qualification"]["integral_other_minutes"][d],row["duration_min"])
                    self.assertNotIn(d,c["qualification"]["rail_ids"])

    def test_annual_capture_is_date_and_cell_specific(self):
        evidence=json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text(encoding="utf-8"))
        row=load_rec06()["by_pair"]["lorrach","interlaken"]
        detail=composed_rail_detail(row)
        self.assertEqual(len(detail["legs"]),2)
        self.assertEqual(detail["legs"][1]["annual_sections"][0]["to"],"Bern")
        self.assertEqual(detail["legs"][1]["annual_sections"][1]["from"],"Bern")
        self.assertEqual(detail["legs"][1]["to"],"Interlaken West")
        self.assertIsNone(detail["legs"][1]["opened_table_date"])
        self.assertTrue(detail["legs"][1]["operation_notice_url"].startswith("https://www.bls.ch/"))
        mutations=[
            lambda cap: cap["annual_calendar"].update(reviewed_service_date="2026-12-04"),
            lambda cap: cap["annual_calendar"].update(valid_until="2027-12-31"),
            lambda cap: cap["annual_sections"][1].update(service="IC61 619"),
            lambda cap: cap["annual_sections"][1].update(page=99),
            lambda cap: cap["annual_sections"][1].update(to="Interlaken Ost"),
            lambda cap: cap["annual_sections"][1].update(departure="10:20"),
            lambda cap: cap.update(opened_table_date="2026-12-03"),
            lambda cap: cap.update(raw_source_archived=True),
            lambda cap: cap.update(source_relation="independent_confirmed"),
            lambda cap: cap.update(operation_notice_url="https://example.org/fake"),
        ]
        for mutate in mutations:
            bad=copy.deepcopy(evidence)
            capture=next(c for c in bad["captures"] if c["id"]=="data44b-ic61-615")
            mutate(capture)
            with self.assertRaises(ValueError):
                validate_composed_rail(row,bad)
        bad=copy.deepcopy(evidence)
        capture=next(c for c in bad["captures"] if c["id"]=="data44b-s6-87813")
        capture["annual_sections"][0]["departure"]="08:29"
        with self.assertRaises(ValueError):
            validate_composed_rail(row,bad)

    def test_second_batch_published_options_match_review_manifest(self):
        from pathlib import Path
        manifest=json.loads((Path(__file__).resolve().parents[1]/"docs/audits/data44b_corridor_admissions_2026_12.json").read_text(encoding="utf-8"))
        live=load_rec06()["by_pair"]
        refs=manifest["secondary_admissions"]
        self.assertEqual({(r["base_id"],r["destination_id"]) for r in refs},SECONDARY_KEYS)
        self.assertEqual(len(refs),len(SECONDARY_KEYS))
        self.assertNotIn(("nancy","interlaken"),live)
        for entry in refs:
            row=live[entry["base_id"],entry["destination_id"]]
            for field in ("source_url","duration_min","origin_station","destination_station","service_date","kind"):
                self.assertEqual(row[field],entry[field])
            self.assertEqual(entry["official_context"]["scope"],"last_leg_corridor_context_only")
            self.assertFalse(entry["independent_duration_confirmed"])
            self.assertFalse(entry["operation_verified"])
