"""DATA51C1: research budget and real public-scope baseline, no network."""
from copy import deepcopy
import unittest
import subprocess
from pathlib import Path
from time import perf_counter

from tools.audit_data51a_decision_readiness import run_audit, encode
from tools.audit_data51c1_directed_logistics import (
    audit, bilateral_report, common_scopes, ledger_state, next_round,
    pair, qualified, research_candidates, semantic_blockers, summary,
    MANDATORY, MAX_PAIRS, MAX_PER_ROUND, admission_path, admission_catalog,
)


def ref(a,b,status="indicative",**kwargs):
    return {"origin_id":a,"destination_id":b,"internal_context_allowed":False,
            "status":status,"minutes":60 if status in ("indicative","recovered_reference") else None,
            "source_url":"https://example.org/timetable" if status in ("indicative","recovered_reference") else None,
            "projection_qualified":status=="recovered_reference",
            "origin_station":a+" station","destination_station":b+" station",
            "duration_kind":"service_duration","mode":"rail","scope":"station_to_station",
            "comparability":"station_to_station","service_date":"2026-12-06",
            "valid_for_2027":False,"return_verified":False,**kwargs}


def task(a,b):
    return {"origin_id":a,"destination_id":b}


def attempt(a,b,round_no=1,strategy="operator",outcome="no_evidence"):
    return {**task(a,b),"round":round_no,"strategy":strategy,"outcome":outcome,
            "sources":["https://example.org/timetable"],"notes":"No eligible sample."}


class DirectedCoverageTests(unittest.TestCase):
    def test_qualification_and_semantics_are_separate(self):
        out=ref("a","b")
        back=ref("b","a","recovered_reference")
        self.assertTrue(qualified(out))
        self.assertTrue(qualified(back))
        self.assertEqual(semantic_blockers(out,back),[])
        for changes in ({"status":"corridor_context"},{"status":"unusable_reference"},
                        {"projection_qualified":False},{"minutes":0},{"source_url":None}):
            self.assertFalse(qualified({**back,**changes}))
        for field,value in (("origin_station","Other station"),("duration_kind","published_route_minimum"),
                            ("mode","bus"),("scope","unknown"),("service_date","2026-12-07")):
            altered={**back,field:value}
            self.assertTrue(qualified(altered))
            self.assertTrue(semantic_blockers(out,altered))

    def test_queue_deduplicates_ordered_pairs_and_preserves_roles(self):
        def row(base,dest,group,out_status,back_status,core=True,mandatory=True):
            return {"base_id":base,"group":group,"destinations":[{"destination_id":dest,
                "local":False,"core":core,"mandatory":mandatory,
                "outbound":ref(base,dest,out_status),"inbound":ref(dest,base,back_status)}]}
        rows=[row("luxembourg_city","paris","A","unknown","indicative"),
              row("paris","luxembourg","B","indicative","unknown"),
              row("b","paris","uniform","unknown","unknown",True,True),
              row("c","paris","uniform","unknown","unknown",False,False),
              row("d","paris","C","unknown","unknown",False,False)]
        before=deepcopy(rows)
        tasks=research_candidates(rows)
        self.assertEqual({pair(t["origin_id"],t["destination_id"]) for t in tasks},
                         {("luxembourg","paris"),("b","paris")})
        linked=next(t for t in tasks if t["origin_id"]=="luxembourg")
        self.assertEqual(len(linked["occurrences"]),2)
        self.assertEqual({o["role"] for o in linked["occurrences"]},{"outbound","return"})
        self.assertTrue(linked["mandatory"])
        self.assertEqual(rows,before)
        self.assertEqual(tasks,research_candidates(rows))

    def test_inherited_gate_group_priority_and_admission_path(self):
        def row(base,group):
            return {"base_id":base,"group":group,"destinations":[{
                "destination_id":"paris","local":False,"core":False,"mandatory":True,
                "outbound":ref(base,"paris"),"inbound":ref("paris",base,"unknown")}]}
        rows=[row("baden_baden","B"),row("colmar","A"),row("angers","C")]
        catalog=({x:x for x in ("baden_baden","colmar","angers")},{"paris":"paris"})
        queue={"conditional_directed_batches":[{
            "origin_id":"paris","destination_id":base,"editorial_priority":"P3",
            "canonical_route_deferred":False,"dependency":"Deferred."}
            for base in ("baden_baden","colmar","angers")]}
        tasks=research_candidates(rows,queue=queue,catalog=catalog)
        self.assertEqual([x["destination_id"] for x in tasks],["colmar","baden_baden","angers"])
        self.assertEqual(tasks[0]["data51a"]["status"],"conditional")
        self.assertEqual(tasks[0]["reactivation_reasons"],["mandatory_focused"])
        self.assertEqual(tasks[0]["admission"]["role"],"destination_to_base")
        self.assertEqual(tasks[-1]["execution_status"],"conditional")
        self.assertEqual(len(next_round(tasks)["planned_pairs"]),2)
        self.assertEqual(admission_path(("unknown","colmar"),catalog)["role"],"contract_blocked")

    def test_budget_counts_failures_and_never_repeats_automatically(self):
        tasks=[task("a",f"d{i}") for i in range(150)]
        first=next_round(tasks)
        self.assertEqual(first["round"],1)
        self.assertEqual(len(first["planned_pairs"]),40)
        ledger=[attempt(t["origin_id"],t["destination_id"]) for t in first["planned_pairs"]]
        partial=next_round(tasks,ledger[:1])
        self.assertEqual(partial["round"],1)
        self.assertEqual(len(partial["planned_pairs"]),39)
        self.assertEqual(partial["open_round_remaining_slots"],39)
        self.assertEqual(next_round(tasks,ledger)["round"],1)
        second=next_round(tasks,{"attempts":ledger,"closed_rounds":[1]})
        self.assertEqual(second["round"],2)
        self.assertEqual(second["remaining_unique_budget"],80)
        self.assertEqual(len(second["planned_pairs"]),40)
        self.assertEqual(len(second["retry_candidates"]),40)
        self.assertFalse(set(t["destination_id"] for t in first["planned_pairs"])&
                         set(t["destination_id"] for t in second["planned_pairs"]))
        ledger.extend(attempt(t["origin_id"],t["destination_id"],2) for t in second["planned_pairs"])
        third=next_round(tasks,{"attempts":ledger,"closed_rounds":[1,2]})
        ledger.extend(attempt(t["origin_id"],t["destination_id"],3) for t in third["planned_pairs"])
        finished=next_round(tasks,{"attempts":ledger,"closed_rounds":[1,2,3]})
        self.assertEqual(finished["attempted_unique_pairs"],120)
        self.assertEqual(finished["planned_pairs"],[])
        self.assertEqual(finished["stop_reason"],"round_limit")

    def test_ledger_rejects_excess_and_alias_duplicates(self):
        for ledger in ([attempt("a",str(i)) for i in range(41)],
                       [attempt("a","b",2)],
                       [attempt("a","b"),attempt("a","b",2)],
                       [attempt("luxembourg_city","paris"),attempt("luxembourg","paris")],
                       [attempt("a","b"),attempt("a","b",2,"gtfs"),attempt("a","b",3,"secondary")],
                       [attempt("a","b",4)],
                       [{**attempt("a","b"),"sources":[]}]):
            with self.subTest(ledger=ledger[:2]),self.assertRaises(ValueError):
                ledger_state(ledger)
        by_round,by_pair=ledger_state({"attempts":[attempt("a","b"),attempt("a","b",2,"gtfs")],"closed_rounds":[1]})
        self.assertEqual(len(by_pair),1)
        self.assertEqual(len(by_pair[("a","b")]),2)
        self.assertEqual(len(by_round),2)
        partial=next_round([task("a","b"),task("a","c")],{"attempts":[attempt("a","b")],"closed_rounds":[1]})
        self.assertEqual(partial["remaining_round_slots"],80)
        self.assertEqual(partial["optimistic_remaining_pair_capacity"],2)
        self.assertEqual(next_round([task("a","b"),task("a","c")],[attempt("a","b")])["optimistic_remaining_pair_capacity"],2)
        with self.assertRaises(ValueError):
            ledger_state({"attempts":[],"closed_rounds":[1]})


class Data51c1IntegratedTest(unittest.TestCase):
    def test_public_bilateral_baseline_and_bounded_round_one(self):
        revision=subprocess.check_output(["git","rev-parse","HEAD"],
            cwd=Path(__file__).resolve().parents[1],text=True).strip()
        started=perf_counter()
        source=run_audit(revision=revision,paris_mandatory=True)
        before=encode(source)
        result=audit(source)
        elapsed=perf_counter()-started
        self.assertEqual(encode(source),before)
        self.assertEqual(encode(result),encode(audit(source)))
        rows=result["rows"]
        self.assertEqual(len(rows),34)
        self.assertEqual(sum(r["nonlocal"]+r["local"] for r in rows),442)
        self.assertEqual(sum(r["nonlocal"] for r in rows),
                         sum(c["nonlocal"] for c in result["coverage"].values()))
        self.assertEqual({r["base_id"]:r["category"] for r in rows},
                         {r["base_id"]:r["rec10_category"] for r in source["screening"]["bases"]})
        self.assertEqual({d for d,p in source["scope"]["priorities"].items() if p=="must_visit"},MANDATORY)
        for r in rows:
            self.assertLessEqual(r["bilateral_qualified"],min(r["outbound_qualified"],r["inbound_qualified"]))
            self.assertLessEqual(r["mandatory_bilateral"],r["mandatory_nonlocal"])
            self.assertEqual(len(r["destinations"]),13)
            if r["group"] in ("A","B"):
                self.assertEqual(r["target"],((85 if r["group"]=="A" else 75)*r["nonlocal"]+99)//100)
            for d in r["destinations"]:
                self.assertEqual(d["bilateral"],not d["local"] and qualified(d["outbound"]) and qualified(d["inbound"]))
                self.assertFalse(d["outbound"]["valid_for_2027"])
                self.assertFalse(d["inbound"]["valid_for_2027"])
        plan=result["next_round"]
        self.assertEqual(plan["attempted_unique_pairs"],0)
        self.assertEqual(plan["remaining_unique_budget"],MAX_PAIRS)
        self.assertLessEqual(len(plan["planned_pairs"]),MAX_PER_ROUND)
        tasks=result["research_candidates"]
        keys=[pair(t["origin_id"],t["destination_id"]) for t in tasks]
        self.assertEqual(len(set(keys)),len(keys))
        self.assertTrue(all(o["role"] in ("outbound","return") for t in tasks for o in t["occurrences"]))
        self.assertTrue(all(pair(r["base_id"],d) in keys for r in rows for d in r["core_outbound_pending"]))
        self.assertFalse(result["rec12d2_gate"]["implementation_authorized"])
        print("DATA51C1_BASELINE "+encode(summary(result)),flush=True)
        print(f"DATA51C1_RUNTIME {elapsed:.3f}s",flush=True)
        # Preserve original scope independently, including historical baseline.
        original=run_audit(revision=revision)
        historic=audit(original)
        self.assertEqual(set(original["scope"]["priorities"]),set(source["scope"]["priorities"]))
        self.assertEqual(sum(r["mandatory_nonlocal"] for r in rows)-sum(r["mandatory_nonlocal"] for r in historic["rows"]),34)
        self.assertTrue(all(not d["mandatory"] for r in historic["rows"] for d in r["destinations"] if d["destination_id"]=="paris"))
        self.assertTrue(all(p["admission"]["eligible_for_research"] for p in plan["planned_pairs"]))
        self.assertGreaterEqual(result["budget"]["optimistic_missing_direction_lower_bound"],result["budget"]["focused_missing_occurrences"]-result["budget"]["possible_shared_occurrences"])
        self.assertTrue(all(p["execution_status"]=="research_now" for p in plan["planned_pairs"]))
        self.assertEqual(original["historical_baseline_comparison"]["status"],"documented_aggregate_same_public_scope")
        print("DATA51C1_ORIGINAL "+encode({"coverage":historic["coverage"],"budget":historic["budget"],
                 "cities":len(historic["rows"]),"historical":original["historical_baseline_comparison"]}),flush=True)
