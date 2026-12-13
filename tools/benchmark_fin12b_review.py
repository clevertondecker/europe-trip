"""Measure the actual FIN12B review interaction with public fixtures, no network.

Run from the repository root: python -m tools.benchmark_fin12b_review
Timing is descriptive; exact projection/read/commit counts are hard gates.
The baseline is the direct canonical producer review on the same fixture,
not an invented UI that did not exist on main.
"""
import argparse
from copy import deepcopy
import json
import platform
from pathlib import Path
from statistics import median
from time import perf_counter
from unittest.mock import patch
import streamlit as st

import itinerary_financial_review_ui as ui
import planning_session
import route_budget_model as budget
import quote_research_ui as quotes
from attractions_model import load_attractions
from data_model import load_data
from financial_adoption_model import adopt_private_quote, decisions
from financial_comparison_model import review_itinerary_change
from quote_research_model import empty_collection, new_quote, upsert_quote
from tests.test_fin08_reserve_replay import fixture
from ux45_outing_contract import remove_outing


def measure(repeats):
    data,catalog=load_data(),load_attractions()
    plan=fixture()
    dated={**plan,"assignments":{"2027-10-09":"basel"}}
    quote=new_quote(dated["plan_id"],"Synthetic Basel admission","ticket","12.50","CHF","person",
        city_id="basel",quantity=2,travelers=2,start_date="2027-10-09",end_date="2027-10-09",
        source_url="https://example.org/ticket",researched_at="2026-11-16",
        binding={"destination_id":"basel","attraction_id":"basel_munster",
            "documented_free":False,"conditions":"Synthetic adult admission"})
    collection=upsert_quote(empty_collection(),quote)
    quote=collection["quotes"][0]
    samples={}

    def record(name,operation,project,read,commit,expected):
        counts=(project.call_count,read.call_count,commit.call_count)
        start=perf_counter()
        result=operation()
        elapsed=(perf_counter()-start)*1000
        actual=tuple(now-old for now,old in zip(
            (project.call_count,read.call_count,commit.call_count),counts))
        if actual!=expected:
            raise AssertionError(f"{name}: expected {expected}, got {actual}")
        samples.setdefault(name,[]).append({"wall_ms":round(elapsed,3),
            "projections":actual[0],"private_reads":actual[1],"commits":actual[2]})
        return result

    for _ in range(repeats):
        state={"advisor_plan":deepcopy(plan),"rec03a_identity":"synthetic-benchmark",
               ui.CONTEXT:{"data":data,"source_live":False}}
        with patch.object(st,"session_state",state), \
                patch.object(planning_session,"bootstrap",side_effect=lambda:state["advisor_plan"]), \
                patch.object(planning_session,"sync_legacy_view"), \
                patch.object(ui,"render_impact"), \
                patch.object(budget,"grounded_itinerary_projection",wraps=budget.grounded_itinerary_projection) as project, \
                patch.object(quotes,"read_current_private_quotes",return_value=None) as read, \
                patch.object(planning_session,"_commit",wraps=planning_session._commit) as commit:
            def timed(name,fn,counts):
                return record(name,fn,project,read,commit,counts)

            def prepare(dest):
                return ui.start_review(key="remove",signature=dest,
                    prepare=lambda:ui.outing_candidate(catalog,dest,[],remove=True))

            def reject(dest):
                try:
                    ui.commit_pending("remove",dest)
                except ValueError:
                    return
                raise AssertionError("Obsolete review was applied")

            def baseline():
                candidate,_=remove_outing(plan,catalog,"basel",confirmed=True)
                return review_itinerary_change(data,False,plan,candidate,
                    identity=state["rec03a_identity"])

            direct=timed("canonical_review_baseline",baseline,(2,0,0))
            prepared=timed("prepare",lambda:prepare("basel"),(2,0,0))
            assert prepared["review"]["before"]==direct["before"]
            assert prepared["review"]["after"]==direct["after"]
            assert state["advisor_plan"]==plan and not state.get("ux36_cloud_dirty")
            timed("unchanged_rerun",lambda:ui.render_existing_review("remove","basel"),(0,0,0))
            timed("reject_changed_candidate",lambda:reject("interlaken"),(0,0,0))
            assert state["advisor_plan"]==plan and ui.KEY not in state
            timed("prepare_switch",lambda:prepare("interlaken"),(2,0,0))
            timed("cancel",lambda:ui.discard_review("remove"),(0,0,0))
            assert state["advisor_plan"]==plan
            prepare("basel")
            timed("confirm",lambda:ui.commit_pending("remove","basel"),(2,0,1))
            assert state["advisor_plan"]!=plan and ui.KEY not in state
            # New isolated synthetic state with one valid private pointer.
            state.clear()
            state.update(advisor_plan=deepcopy(dated),rec03a_identity="synthetic-benchmark")
            state[ui.CONTEXT]={"data":data,"source_live":False}
            adopt_private_quote(state,dated,catalog,collection,quote["id"],
                                quote["binding_revision"],confirmed=True)
            records=deepcopy(decisions(state,dated))
            unavailable=timed("prepare_authority_unavailable",lambda:prepare("basel"),(2,1,0))
            assert unavailable["review"]["before"]["private_quote_status"][quote["id"]]["state"]=="review"
            read.return_value=collection
            timed("reject_restored_authority",lambda:reject("basel"),(2,1,0))
            assert state["advisor_plan"]==dated and decisions(state,dated)==records
            assert ui.KEY not in state
            timed("prepare_authority_available",lambda:prepare("basel"),(2,1,0))
            timed("confirm_authority_available",lambda:ui.commit_pending("remove","basel"),(2,1,1))

    return {"fixture":"FIN08 public replay; synthetic dated Basel ticket", "repeats":repeats,
        "environment":{"python":platform.python_version(),"platform":platform.platform(),
                       "processor":platform.processor(),"streamlit":st.__version__},
        "scope":"same runner; authoritative storage response mocked; no real GCS latency",
        "operations":{name:{"wall_ms":{"median":round(median(v["wall_ms"] for v in values),3),
            "min":min(v["wall_ms"] for v in values),"max":max(v["wall_ms"] for v in values)},
            "samples":values} for name,values in samples.items()}}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--repeats",type=int,default=5)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.repeats<3:
        parser.error("Use at least three repetitions")
    result=measure(args.repeats)
    args.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({name:op["wall_ms"] for name,op in result["operations"].items()},indent=2))
