"""Measure BASE04E real REC10 delta against the frozen BASE04B public overlay.

No private state, no extra routing query, no change to recommendation policy.
"""
import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from base04b_research_comparison_model import CANDIDATES, scoped_overlay
from base04d_evaluation_model import evaluation_catalog, evaluation_projection_options
from base_recommendation_evidence_model import build_recommendation_matrix
from base_recommendation_model import evaluate_matrix
from base_research_expanded_model import load_research
from rec06_base_research_model import load_rec06
from rec06_base04e_weekly import candidate_research
from destination_identity import canonical_destination_id
from tools.base04b_public_comparison_audit import synthetic_scope
from tools.base04e_gap_inventory import BASELINE, PRIORITY
from trip01_supplemental_discovery import build_exploration_discovery


def require(ok, message):
    if not ok:
        raise ValueError(message)


def subset(matrix, ids):
    raw=matrix["comparison"]
    return {**matrix,"comparison":{**raw,"base_ids":[b for b in raw["base_ids"] if b in ids],
        "rows":[r for r in raw["rows"] if r["base_id"] in ids],
        "summaries":[r for r in raw["summaries"] if r["base_id"] in ids]},
        "evidence":{**matrix["evidence"],"cells":{k:v for k,v in matrix["evidence"]["cells"].items() if k[0] in ids}}}


def qualified_ids(q):
    return {canonical_destination_id(d) for d in
            set(q["rail_ids"])|set(q["local_ids"])|set(q["integral_other_minutes"])}


def view(candidate):
    q=candidate["qualification"]
    return {k:q[k] for k in ("category","assessed","assessed_weighted","must_assessed",
            "must_pending_ids","must_long_ids","near_scope","proximity_scope","practical_bands")}


def compare(discovery, interests, ids, weights=None, rounds=1):
    research=load_research(include_candidates=True)
    catalog=evaluation_catalog(research)
    old_overlay=scoped_overlay()
    options=evaluation_projection_options()
    weekly=candidate_research()["by_pair"]
    require(not set(old_overlay["by_pair"]) & set(weekly),"Historic overlap")
    require(all(options["rec06_overlay"]["by_pair"][k]==v for k,v in old_overlay["by_pair"].items()),"Historic evidence changed")
    require(len(options["rec06_overlay"]["by_pair"])==len(old_overlay["by_pair"])+len(weekly),"Wrong addition count")
    timings={"historical_39":[],"current_39":[]}
    for _ in range(rounds):
        start=perf_counter()
        historical=build_recommendation_matrix(interests,ids,discovery=discovery,research=catalog,
                projection_options={"rec06_overlay":old_overlay})
        before=evaluate_matrix(historical,weights=weights)
        timings["historical_39"].append(perf_counter()-start)
        start=perf_counter()
        current=build_recommendation_matrix(interests,ids,discovery=discovery)
        after=evaluate_matrix(current,weights=weights)
        timings["current_39"].append(perf_counter()-start)
    explicit=build_recommendation_matrix(interests,ids,discovery=discovery,research=catalog,projection_options=options)
    require(current==explicit,"Default differs from explicit candidate overlay")
    traditional=build_recommendation_matrix(interests,ids,discovery=discovery,research=research,
                projection_options={"rec06_overlay":load_rec06()})
    old_ids=set(traditional["comparison"]["base_ids"])
    require(len(old_ids)==34 and len(current["comparison"]["base_ids"])==39,"Unexpected base scope")
    for m in (historical,current):
        restricted=subset(m,old_ids)
        require(traditional["comparison"]["rows"]==restricted["comparison"]["rows"],"Traditional rows changed")
        require(traditional["evidence"]["cells"]==restricted["evidence"]["cells"],"Traditional cells changed")
        require(evaluate_matrix(traditional,weights=weights)==evaluate_matrix(restricted,weights=weights),"Traditional REC10 changed")
    a={c["base_id"]:c for c in before["candidates"]}
    b={c["base_id"]:c for c in after["candidates"]}
    result={}
    for base in sorted(CANDIDATES):
        pre,post=a[base]["qualification"],b[base]["qualification"]
        old,new=qualified_ids(pre),qualified_ids(post)
        require(old<=new,"Previously assessed destination lost")
        canonical={canonical_destination_id(d):d for d in ids}
        paris=canonical.get("paris")
        cell=current["evidence"]["cells"].get((base,paris),{})
        result[base]={"before":view(a[base]),"after":view(b[base]),
            "new_assessed_ids":sorted(new-old),
            "remaining_unassessed_ids":sorted(set(canonical)-new),
            "paris":{"display_min":cell.get("display_min"),"category":cell.get("category"),
                     "status":cell.get("status")} if paris else None}
    return {"destinations":len(ids),"existing_subset_parity":True,"rows":result,
            "benchmark_ms":{k:round(median(v)*1000,2) for k,v in timings.items()},
            "official_plan_modified":False}


def report():
    discovery=build_exploration_discovery()
    v,ids=synthetic_scope(discovery)
    full=compare(discovery,v,ids,rounds=3)
    require(full["destinations"]==68,"Unexpected full scope")
    for b,n in BASELINE.items():
        require(full["rows"][b]["before"]["assessed"]["numerator"]==n,"Unexpected historical baseline")
    v,ids=synthetic_scope(discovery,{d:"interested" for d in PRIORITY})
    priority=compare(discovery,v,ids)
    require(priority["destinations"]==30,"Unexpected priority scope")
    priorities={d:("must_visit" if d in ("paris","strasbourg","interlaken") else
                    "maybe" if d in ("titisee","triberg") else "interested") for d in PRIORITY}
    v,ids=synthetic_scope(discovery,priorities)
    weighted=compare(discovery,v,ids,weights={"must_visit":7,"interested":4,"maybe":2,"planned_only":3})
    return {"schema_version":1,"scope":"public_synthetic_only","full":full,"priority":priority,
            "weighted_priority":weighted,"new_directional_records":len(candidate_research()["by_pair"]),
            "new_queries":0,"operationally_confirmed":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    data=report()
    a.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04E_REC10_DELTA",json.dumps({k:{"destinations":data[k]["destinations"],
        "benchmark_ms":data[k]["benchmark_ms"],"rows":{b:{"before":r["before"]["assessed"],
        "after":r["after"]["assessed"],"category":r["after"]["category"],"new":r["new_assessed_ids"],
        "paris":r["paris"]} for b,r in data[k]["rows"].items()}}
        for k in ("full","priority","weighted_priority")},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
