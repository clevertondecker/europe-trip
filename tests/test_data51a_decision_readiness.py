"""DATA51A: verify conservation and run the real public audit in normal CI."""
import json
import subprocess
from copy import deepcopy
from pathlib import Path
from time import perf_counter
import unittest
from unittest.mock import patch

from tools.audit_data51a_decision_readiness import (
    baseline_summary, consolidate, encode, historical_comparison, markdown,
    public_scope, rec12d2_gate, research_queue, run_audit, summary, HISTORICAL_BASELINE,
)
from tools.audit_rec12_recommendations import MUST, INTERESTED
from tools.candidate_coverage_audit import CORE_DESTINATIONS
from trip01_supplemental_discovery import build_exploration_discovery
from data47d_decision_sufficiency_model import project_decision_sufficiency
from test_data47d_decision_sufficiency import sample_report


def directed_gap(a,b,*,competitive=(),mandatory=False):
    return {"origin_id":a,"destination_id":b,"affected_bases":["b"],
            "competitive_bases":list(competitive),"affected_occurrences":1,
            "includes_imperdível":mandatory,
            "occurrences":[{"base_id":"b","strategy":"individual","group":None,"role":"entry"}]}


class Data51aUnitTests(unittest.TestCase):
    def test_directed_overlap_preserves_original_queue_and_reverse(self):
        screening = sample_report()
        screening["decision_sufficiency"] = project_decision_sufficiency(screening)
        gaps = [directed_gap("b","paris",mandatory=True),
                directed_gap("paris","b",competitive=("b",),mandatory=True),
                directed_gap("b","bern")]
        # Same pair has two semantics; preserve both without duplicating the task.
        refs = [{"origin_id":g["origin_id"],"destination_id":g["destination_id"],
                 "status":"unusable_reference","internal_context_allowed":False,
                 "documentary_sources":["https://example.org/route"]} for g in gaps]
        refs.append({**refs[0],"status":"corridor_context","internal_context_allowed":True,
                     "source_url":"https://example.org/context"})
        directed = {"research_gaps":gaps,"references":refs}
        before = deepcopy((screening,directed))
        result = research_queue(screening,directed)
        self.assertEqual(result["canonical_items"],screening["decision_sufficiency"]["gap_counts"]["research_now"])
        self.assertEqual(result["linked_directed_pairs"],1)
        self.assertEqual(result["unlinked_directed_pairs"],2)
        self.assertEqual(result["directed_pairs"],3)
        for old,new in zip(screening["decision_sufficiency"]["research_batches"], result["canonical_batches"]):
            self.assertEqual({k:new[k] for k in old},old)
        linked = next(b for b in result["canonical_batches"] if b["directed_context"])["directed_context"][0]
        self.assertEqual(len(linked["reference_statuses"]),2)
        self.assertEqual(linked["sources"],["https://example.org/context","https://example.org/route"])
        reverse, = result["directed_only_batches"]
        deferred, = result["conditional_directed_batches"]
        self.assertEqual(deferred["execution_status"],"conditional")
        self.assertEqual((reverse["origin_id"],reverse["destination_id"]),("paris","b"))
        self.assertEqual(reverse["editorial_priority"],"P1")
        self.assertTrue(deferred["canonical_route_deferred"])
        self.assertEqual((screening,directed),before)
        self.assertEqual(result,research_queue(screening,directed))

    def test_alias_join_preserves_canonical_task_and_direction(self):
        screening=sample_report()
        for row in screening["bases"]:
            if row["base_id"]=="b":
                row["base_id"]="luxembourg_city"
        for task in screening["minimum_screening"]["research_tasks"]:
            if task["base_id"]=="b":
                task["base_id"]="luxembourg_city"
        screening["decision_sufficiency"]=project_decision_sufficiency(screening)
        gaps=[directed_gap("luxembourg","paris",mandatory=True),
              directed_gap("paris","luxembourg",mandatory=True)]
        refs=[{"origin_id":g["origin_id"],"destination_id":g["destination_id"],
               "internal_context_allowed":False,"status":"unknown"} for g in gaps]
        queue=research_queue(screening,{"research_gaps":gaps,"references":refs})
        self.assertEqual(queue["linked_directed_pairs"],1)
        linked=next(b for b in queue["canonical_batches"] if b["directed_context"])
        self.assertEqual(linked["items"][0]["base_id"],"luxembourg_city")
        self.assertEqual(linked["directed_context"][0]["origin_id"],"luxembourg")
        self.assertEqual(queue["directed_only_batches"][0]["origin_id"],"paris")

    def test_historical_cohort_and_denominators_are_exact(self):
        old=HISTORICAL_BASELINE
        priorities={d:"must_visit" if d in old["must_ids"] else "interested" for d in old["scope_ids"]}
        baseline={"base_count":34,"base_ids":sorted(old["base_ids"]),
                  "core_destination_ids":old["core_ids"],"requirements_total":340,
                  "core_pairs_total":238,"scope_occurrences":442,
                  "pending_by_kind":old["missing"],"requirements_pending":70,
                  "baseline_complete_ids":["colmar"]}
        self.assertEqual(historical_comparison(baseline,priorities)["status"],"documented_aggregate_same_public_scope")
        for changed in ({"base_ids":sorted(["fake",*baseline["base_ids"][1:]])},
                        {"requirements_total":341},{"core_pairs_total":239},{"scope_occurrences":441},
                        {"pending_by_kind":{"core_route":36}}):
            self.assertEqual(historical_comparison({**baseline,**changed},priorities)["status"],"not_equivalent_scope")

    def test_duplicate_rejected_and_empty_queue(self):
        screening = sample_report()
        screening["decision_sufficiency"] = project_decision_sufficiency(screening)
        gap=directed_gap("b","paris")
        with self.assertRaises(ValueError):
            research_queue(screening,{"research_gaps":[gap,gap],"references":[]})
        screening["decision_sufficiency"]={"research_batches":[],"gap_counts":{"research_now":0}}
        result=research_queue(screening,{"research_gaps":[],"references":[]})
        self.assertEqual(result["canonical_items"],0)
        self.assertEqual(result["directed_pairs"],0)

    def test_gate_never_approves_semantic_totals(self):
        for status,decision in (("missing_or_unusable","defer_targeted_research"),
                                ("local_access_unknown","defer_targeted_research"),
                                ("context_only","defer_targeted_research"),
                                ("semantic_review_required","semantic_pilot_only")):
            group={"base_id":"a","group":"g","strategy":"grouped","destination_ids":["x","y"],
                   "statuses":{"indicative":3},"individual_statuses":{"indicative":4},
                   "comparison_gate":status,"individual_comparison_gate":"semantic_review_required"}
            d={"groups":[group],
               "groups_without_missing_documentation":1,
               "groups_with_all_selected_or_recovered":1,
               "comparison_assessment":"not_performed"}
            gate=rec12d2_gate(d)
            self.assertEqual(gate["recommendation"],decision)
            self.assertFalse(gate["implementation_authorized"])
            group["individual_comparison_gate"]="missing_or_unusable"
            self.assertEqual(rec12d2_gate(d)["recommendation"],"defer_targeted_research")
            self.assertEqual(rec12d2_gate(d)["hypothesis_diagnostics"][0]["base_id"],"a")

    def test_paris_sensitivity_changes_priority_not_membership(self):
        discovery=build_exploration_discovery()
        original,scope=public_scope(discovery)
        changed,other=public_scope(discovery,True)
        self.assertEqual(scope["destination_ids"],other["destination_ids"])
        old=dict(scope["snapshot"]["items"])
        new=dict(other["snapshot"]["items"])
        self.assertEqual({k for k in old if old[k]!=new[k]},{"paris"})
        self.assertEqual(new["paris"],"must_visit")
        self.assertEqual(dict((d,p) for d,p,_,_ in original.entries),old)
        self.assertNotEqual(original,changed)
        self.assertEqual(historical_comparison({"base_count":34},new)["status"],"not_equivalent_scope")


class Data51aIntegratedTest(unittest.TestCase):
    def test_current_public_audit_conserves_all_producers(self):
        from base_research_expanded_model import load_research
        from rec08_economic_comparison_model import load_economic_sources
        import tools.audit_data51a_decision_readiness as module
        revision=subprocess.check_output(["git","rev-parse","HEAD"],
            cwd=Path(__file__).resolve().parents[1],text=True).strip()
        source=load_economic_sources(load_research(include_candidates=True))
        before=deepcopy(source)
        started=perf_counter()
        with patch.object(module,"load_economic_sources",return_value=source) as loader, \
             patch.object(module,"recommend_bases",wraps=module.recommend_bases) as recommend, \
             patch.object(module,"audit_candidates",wraps=module.audit_candidates) as screen, \
             patch.object(module,"audit_directed",wraps=module.audit_directed) as directed:
            report=run_audit(revision=revision)
        elapsed=perf_counter()-started
        for called in (loader,recommend,screen,directed):
            self.assertEqual(called.call_count,1)
        self.assertEqual(source,before)
        baseline=report["baseline"]
        screening=report["screening"]
        d=report["directed"]
        queue=report["queue"]
        rows=screening["bases"]
        ids={r["base_id"] for r in rows}
        self.assertEqual(len(ids),34)
        self.assertEqual(set(report["scope"]["priorities"]),set(MUST)|set(INTERESTED))
        self.assertEqual(set(baseline["core_destination_ids"]),set(CORE_DESTINATIONS)|set(MUST))
        self.assertEqual(baseline["scope_occurrences"],34*13)
        self.assertEqual(baseline["requirements_total"],34*10)
        self.assertEqual(baseline["requirements_met"]+baseline["requirements_pending"],baseline["requirements_total"])
        self.assertEqual(sum(baseline["pending_by_kind"].values()),baseline["requirements_pending"])
        self.assertEqual(set(baseline["baseline_complete_ids"])|set(baseline["baseline_pending_ids"]),ids)
        self.assertFalse(set(baseline["baseline_complete_ids"])&set(baseline["baseline_pending_ids"]))
        self.assertEqual({r["base_id"] for r in report["base_diagnostics"]},ids)
        for row in rows:
            self.assertFalse(row["excluded"])
            self.assertFalse(row["operationally_confirmed"])
            self.assertTrue(set(row["must_pending_ids"])<=set(row["minimum_screening"]["missing_core_destination_ids"]))
            self.assertFalse(row["economics_and_stay"]["two_person_remote_work_verified"])
            self.assertFalse(row["economics_and_stay"]["booking_confirmed"])
            self.assertIn("stay_details",row["economics_and_stay"])
        self.assertEqual(baseline,baseline_summary(screening))
        self.assertEqual(queue,research_queue(screening,d))
        self.assertEqual(queue["directed_pairs"],len(d["research_gaps"]))
        self.assertEqual(queue["canonical_items"],screening["decision_sufficiency"]["gap_counts"]["research_now"])
        self.assertEqual(queue["directed_pairs"],queue["linked_directed_pairs"]+queue["unlinked_directed_pairs"])
        self.assertEqual(queue["unlinked_directed_pairs"],queue["executable_directed_pairs"]+queue["conditional_directed_pairs"])
        self.assertTrue(all(not g["canonical_route_deferred"] for g in queue["directed_only_batches"]))
        lux=next(r for r in report["base_diagnostics"] if r["base_id"]=="luxembourg_city")
        self.assertEqual(lux["directed_base_id"],"luxembourg")
        self.assertEqual({r["strategy"] for r in lux["directed_strategies"]},{"individual","grouped","reverse"})
        for group in d["groups"]:
            self.assertEqual(sum(group["individual_statuses"].values()),2*len(group["destination_ids"]))
        self.assertEqual(d["base_count"],34)
        self.assertEqual(len(d["rows"]),102)
        self.assertFalse(report["ranking_modified"])
        self.assertFalse(report["finalists_selected"])
        self.assertFalse(report["official_plan_modified"])
        self.assertFalse(report["rec12d2_gate"]["implementation_authorized"])
        self.assertEqual(report["historical_baseline_comparison"]["status"],"documented_aggregate_same_public_scope")
        payload=encode(report)
        self.assertEqual(payload,encode(report))
        self.assertEqual(json.loads(payload)["baseline"],baseline)
        for heading in ("Gate REC12D2","Onde aprofundar","Comparabilidade econômica e bloqueios","próximos lotes DATA51B","próximos lotes DATA51C","Investigações condicionadas"):
            self.assertIn(heading,markdown(report))
        # Independent run checks data/order determinism, not just re-encoding.
        self.assertEqual(payload,encode(run_audit(revision=revision)))
        print("DATA51A_SUMMARY "+encode(summary(report)),flush=True)
        print(f"DATA51A_RUNTIME {elapsed:.3f}s; json_bytes={len(payload.encode())}",flush=True)

    def test_full_paris_mandatory_scenario(self):
        report=run_audit(revision="public-paris-sensitivity",paris_mandatory=True)
        self.assertEqual(report["scope"]["priorities"]["paris"],"must_visit")
        self.assertEqual(report["baseline"]["requirements_total"],340)
        self.assertEqual(report["baseline"]["scope_occurrences"],442)
        self.assertEqual(report["historical_baseline_comparison"]["status"],"not_equivalent_scope")
        self.assertFalse(report["finalists_selected"])
        self.assertFalse(report["rec12d2_gate"]["implementation_authorized"])
        self.assertEqual(len(report["screening"]["bases"]),34)
        print("DATA51A_PARIS_SUMMARY "+encode(summary(report)),flush=True)
