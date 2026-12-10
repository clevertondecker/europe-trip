"""DATA51C2A: real public projection parity and focused editorial regressions."""
from copy import deepcopy
import json
from unittest import TestCase
from unittest.mock import patch
from test_data51c1_final_review import data51c1_sources

from tools.audit_data51a_decision_readiness import run_audit, encode
from tools.audit_data51c1_directed_logistics import bilateral_report, DEFAULT_LEDGER
from tools.audit_data51c2a_practical_trip_readiness import (
    audit, comparison, comparison_summary, decision_gate, direction, effort, outing, read_internal_evidence, semantics, summary,
)


def ref(a,b,minutes=90,kind="published_route_minimum",**kw):
    return {"origin_id":a,"destination_id":b,"status":"indicative",
        "minutes":minutes,"source_url":"https://example.org/route",
        "origin_station":a,"destination_station":b,"duration_kind":kind,
        "mode":"rail","scope":"station_named_in_route_page",
        "service_date":"2026-12-08","valid_for_2027":False,
        "return_verified":False, **kw}


def cell(go,back,dest="b"):
    return {"destination_id":dest,"local":False,"mandatory":True,
            "outbound":go,"inbound":back,"bilateral":True,
            "semantic_blockers":["service_dates_not_aligned"]}


class PracticalEffortTests(TestCase):
    def test_thresholds_and_directional_states(self):
        self.assertEqual([effort(v) for v in (90,91,150,151,210,211)],
                         ["low","moderate","moderate","high","high","consider_overnight"])
        a,b=ref("a","b"),ref("b","a",150)
        both=outing(cell(a,{**b,"service_date":"2026-12-09"}),{}, {})
        self.assertEqual(both["state"],"bilateral_approximate")
        self.assertEqual(both["effort"],"moderate")
        self.assertEqual(both["total_reference"]["kind"],"sum_of_published_minima")
        self.assertEqual(both["total_reference"]["minutes"],240)
        for go,back,expected in ((a,{**b,"status":"unknown"},"outbound_only"),
                                 ({**a,"status":"unknown"},b,"inbound_only")):
            result=outing(cell(go,back),{}, {})
            self.assertEqual(result["state"],expected)
            self.assertIsNone(result["effort"])
            self.assertIsNone(result["total_reference"])
        mixed=outing(cell(a,{**b,"duration_kind":"service_duration"}),{}, {})
        self.assertIsNone(mixed["total_reference"])
        self.assertIn("mixed_duration_semantics_no_sum",mixed["alerts"])
        self.assertIsNone(mixed["effort"])
        missing=outing(cell({**a,"status":"unknown"},{**b,"status":"unknown"}),{}, {})
        self.assertEqual(missing["state"],"unknown")

    def test_station_and_partial_journey_guards(self):
        a=ref("a","interlaken",120,destination_station="Interlaken West")
        b=ref("interlaken","a",130,origin_station="Interlaken Ost")
        result=outing(cell(a,b,"interlaken"),{}, {})
        self.assertEqual(result["state"],"two_directions_incompatible")
        self.assertIsNone(result["total_reference"])
        self.assertEqual(direction(ref("a","vianden",60))["state"],"context_insufficient")
        self.assertEqual(direction(ref("a","b",60,status="corridor_context"))["state"],"context_insufficient")
        local=outing({"destination_id":"a","mandatory":True,"local":True},{},{})
        self.assertEqual(local["state"],"local")
        self.assertIsNone(local["effort"])

    def test_comparison_does_not_reward_missing_direction(self):
        a=outing(cell(ref("a","b"),ref("b","a")),{}, {})
        c=outing(cell(ref("c","b",150),ref("b","c",150,status="unknown")),{}, {})
        x=comparison({"base_id":"a","destinations":[a]},{"base_id":"c","destinations":[c]})
        self.assertEqual([d["role"] for d in x["common"][0]["directions"]],["outbound"])
        self.assertEqual(x["not_comparable"][0]["missing_roles"],["inbound"])

    def test_real_context_is_not_promoted(self):
        selected,contexts=read_internal_evidence()
        key=("thionville","freiburg")
        original=selected[key]
        self.assertEqual(original["duration_min"],168)
        self.assertEqual(original["source_crosscheck"]["status"],"pending")
        self.assertEqual(contexts[key][0]["record"]["duration_min"],262)
        result=direction(ref(*key,168,status="unusable_reference",evidence_present=True),
                         original,contexts[key])
        self.assertEqual(result["state"],"context_insufficient")
        self.assertIsNone(result["minutes"])
        self.assertIn("material_context_divergence",result["alerts"])
        self.assertFalse(result["context"][0]["counts_as_selected"])

    def test_material_difference_inside_class_and_qualitative_comparison(self):
        a=outing(cell(ref("a","b",100),ref("b","a",100)),{}, {})
        b=outing(cell(ref("c","b",145),ref("b","c",145)),{}, {})
        left={"base_id":"a","destinations":[a]}
        right={"base_id":"c","destinations":[b]}
        result=comparison_summary(comparison(left,right))
        self.assertEqual(len(result["left_advantages"]),2)
        self.assertEqual(result["left_advantages"][0]["delta_minutes"],-45)
        c=outing(cell(ref("c","b",200,destination_station=None),
                      ref("b","c",200,origin_station=None)),{}, {})
        result=comparison_summary(comparison(left,{"base_id":"c","destinations":[c]}))
        self.assertEqual(result["quantitative_directions"],0)
        self.assertEqual(result["qualitative_directions"],2)
        self.assertEqual(len(result["qualitative_contrasts"]),2)
        self.assertEqual(result["left_advantages"],[])
        self.assertIsNone(result["qualitative_contrasts"][0]["delta_minutes"])

    def test_legacy_semantics_are_bound_to_producer_scope(self):
        for kind in ("historical","operator_published_2026","secondary_timetable_reference_2026"):
            self.assertEqual(semantics(kind,"historical_station_to_station"),"minimum")
            self.assertEqual(semantics(kind,"unknown"),"unknown")
        self.assertEqual(semantics("dated_weekday_service_2026"),"sample")

    def test_decision_is_derived_not_fixed(self):
        rows=[{"base_id":x,"group":"A"} for x in ("a","b")]
        comparison={"left":"a","right":"b","mandatory_comparable_ids":["paris","obernai"],
                    "mandatory_quantitative_ids":["paris"]}
        stable=[{"left":"a","right":"b","stable_duration_advantages":[]}]
        self.assertEqual(decision_gate(rows,[comparison],stable,[])["status"],"go_comparison")
        incomplete={**comparison,"mandatory_comparable_ids":["paris"]}
        self.assertEqual(decision_gate(rows,[incomplete],stable,[])["status"],"inconclusive")
        gap={"new_strategy_verified":True,"decision_effect_supported":True}
        result=decision_gate(rows,[incomplete],stable,[gap])
        self.assertEqual(result["status"],"go_conditioned_c2b")
        self.assertFalse(result["pilot_authorized"])

    def test_live_scope_and_report(self):
        selected,contexts=read_internal_evidence()
        ledger=json.loads(DEFAULT_LEDGER.read_text(encoding="utf-8"))
        # This is the historical DATA51C2A checkpoint; DATA52 tests measure live deltas.
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=data51c1_sources):
            source=run_audit(revision="data51c2a",paris_mandatory=True)
        selected = {key: row for key, row in selected.items()
                    if not (key in {("obernai", "strasbourg"), ("strasbourg", "mulhouse"),
                                    ("riquewihr", "mulhouse"), ("riquewihr", "strasbourg"),
                ("lauterbrunnen", "mulhouse"), ("lauterbrunnen", "strasbourg"),
                ("amsterdam", "mulhouse"), ("amsterdam", "strasbourg"),
                ("haut_koenigsbourg", "mulhouse"), ("haut_koenigsbourg", "strasbourg"),
                ("vianden", "mulhouse"), ("vianden", "strasbourg")}
                            and row.get("notes", "").startswith("DATA52:"))}
        before=encode(source)
        report=audit(source,selected=selected,contexts=contexts,ledger=ledger)
        self.assertEqual(encode(source),before)
        self.assertEqual(encode(report),encode(audit(source,selected=selected,contexts=contexts,ledger=ledger)))
        base_rows=bilateral_report(source)
        self.assertEqual([(r["base_id"],r["group"]) for r in base_rows],
                         [(r["base_id"],r["group"]) for r in report["rows"]])
        self.assertEqual(len(report["rows"]),34)
        self.assertEqual(report["coverage"]["total"],442)
        self.assertEqual(report["coverage"]["nonlocal"],438)
        self.assertEqual(report["coverage"]["documentary_bilateral"],127)
        for row,original in zip(report["rows"],base_rows):
            self.assertEqual(row["coverage"]["nonlocal"],original["nonlocal"])
            self.assertEqual(sum(row["coverage"]["states"].values()),13)
            self.assertEqual(row["coverage"]["documentary_bilateral"],original["bilateral_qualified"])
            for c,o in zip(row["destinations"],original["destinations"]):
                self.assertEqual(c["destination_id"],o["destination_id"])
                if c["state"]=="local":
                    continue
                for role in ("outbound","inbound"):
                    self.assertEqual(c[role]["reference"],o[role])
                    self.assertFalse(c[role]["valid_for_2027"])
                    if c[role]["state"]=="classified":
                        self.assertTrue(c[role]["reference"]["source_url"])
                        self.assertEqual(c[role]["minutes"],o[role]["minutes"])
                if c["state"]!="bilateral_approximate":
                    self.assertIsNone(c["effort"])
                    self.assertIsNone(c["total_reference"])
        self.assertFalse(source["rec12d2_gate"]["implementation_authorized"])
        self.assertEqual(report["decision"]["research_candidates"],[])
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=data51c1_sources):
            original=run_audit(revision="data51c2a")
        other=audit(original,selected=selected,contexts=contexts,ledger=ledger)
        self.assertEqual(other["coverage"]["total"],report["coverage"]["total"])
        self.assertEqual(report["priorities"]["paris"],"must_visit")
        self.assertEqual(other["priorities"]["paris"],"interested")
        self.assertEqual(report["coverage"]["bilateral_approximate"],112)
        self.assertEqual(report["coverage"]["bilateral_effort"]["joint_class_indeterminate"],94)
        from tools.audit_data51c3_logistics_comparison import public_report
        c3=public_report(report)
        self.assertEqual(len(c3["profiles"]),34)
        self.assertEqual(c3["coverage"],report["coverage"])
        self.assertFalse(c3["decision"]["new_research_authorized"])
        self.assertEqual(c3["decision"]["peer_pairs"],28)
        self.assertEqual(set(c3["decision"]["evidence_by_base"]),set(c3["recommended_bases"]))
        self.assertEqual(c3["decision"]["pairs_with_advantages_both_ways"],
                         sum(bool(p["left_advantages"] and p["right_advantages"]) for p in c3["peer_tradeoffs"]))
        self.assertEqual(c3["decision"]["pairs_with_mandatory_gaps"],
                         sum(bool(p["mandatory_without_quantitative"]) for p in c3["peer_tradeoffs"]))
        print("DATA51C2A_RESULT "+encode(summary(report)),flush=True)
        print("DATA51C3_RESULT "+encode(c3),flush=True)
