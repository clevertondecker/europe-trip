"""Public 39-base audit using canonical REC01/02/10/11, not a second ranking.

All public destinations have equal synthetic priority for the full-scope audit.
A separate synthetic mixed-priority fixture checks scope and weight parity.
No personal plan/wishlist is read or serialized.
"""
from collections import Counter
from copy import deepcopy
from time import perf_counter
import argparse
import json
from pathlib import Path

from base04b_candidate_evidence_model import DATES, WINDOWS, candidate_pair_index, paris_screen, indicative_bands
from base04b_research_comparison_model import CANDIDATES, research_catalog, scoped_overlay, direct_samples, _reference
from base04b_comparison_diagnostics import counts, REFERENCE_BUCKETS
from base_recommendation_evidence_model import build_recommendation_matrix
from base_recommendation_model import evaluate_matrix
from base_research_expanded_model import load_research
from comparison_destinations_model import ComparisonDestinations
from destination_identity import canonical_destination_id
from rec06_base_research_model import load_rec06
from rec11_evidence_model import classify_evidence
from trip01_supplemental_discovery import build_exploration_discovery


def synthetic_scope(discovery, priorities=None):
    ids={canonical_destination_id(r["id"]):r["id"] for r in discovery["destinations"]}
    if len(ids)!=len(discovery["destinations"]):
        raise ValueError("Duplicate canonical public destination")
    priorities=priorities or {d:"interested" for d in ids}
    entries=tuple((ids[d],p,None if p=="planned_only" else p,p=="planned_only")
                  for d,p in sorted(priorities.items()))
    return ComparisonDestinations("base04b-public-synthetic",1,entries,()), [
        d for d,p,_,_ in entries if p!="discarded"]


def compare_projection(discovery,value,ids,weights=None):
    old=load_research(include_candidates=True)
    original=build_recommendation_matrix(value,ids,discovery=discovery,research=old,
                                        projection_options={"rec06_overlay":load_rec06()})
    full=build_recommendation_matrix(value,ids,discovery=discovery,research=research_catalog(old),
                                    projection_options={"rec06_overlay":scoped_overlay()})
    old_ids=set(original["comparison"]["base_ids"])
    filtered={**full,"comparison":{**full["comparison"],
        "base_ids":original["comparison"]["base_ids"],
        "rows":[r for r in full["comparison"]["rows"] if r["base_id"] in old_ids],
        "summaries":[r for r in full["comparison"]["summaries"] if r["base_id"] in old_ids]},
        "evidence":{**full["evidence"],"cells":{k:v for k,v in full["evidence"]["cells"].items() if k[0] in old_ids}}}
    if original["evidence"]["cells"]!=filtered["evidence"]["cells"] or original["comparison"]["rows"]!=filtered["comparison"]["rows"]:
        raise ValueError("Existing 34-base input projection changed")
    before=evaluate_matrix(original,weights=weights)
    after=evaluate_matrix(filtered,weights=weights)
    if before!=after:
        raise ValueError("Existing 34-base recommendation changed")
    return full,evaluate_matrix(full,weights=weights)


def public_report():
    start=perf_counter()
    discovery=build_exploration_discovery()
    interests,ids=synthetic_scope(discovery)
    matrix,evaluated=compare_projection(discovery,interests,ids)
    overlay=scoped_overlay()
    cells=matrix["evidence"]["cells"]
    index=candidate_pair_index()
    rows={}
    canonical={d:canonical_destination_id(d) for d in ids}
    samples={}
    for cand in evaluated["candidates"]:
        b=cand["base_id"]
        q=cand["qualification"]
        quality=Counter()
        bands={k:[] for k in REFERENCE_BUCKETS}
        for d in ids:
            item=classify_evidence(cells[b,d],q,d,base04b_candidate_scope=b in CANDIDATES)
            quality[item["level"]]+=1
            kind,minutes=_reference(cells[b,d])
            bands[kind].append(minutes)
        direct={}
        paired={}
        pairs={d:index[b,d] for d in canonical.values() if (b,d) in index}
        for day in DATES:
            direct[day]={}
            for role in WINDOWS:
                times={d:direct_samples(b,d,role,day,overlay) for d in canonical.values()}
                samples[b,day,role]={d:min(v) for d,v in times.items() if v}
                v=samples[b,day,role]
                direct[day][role]={"destination_count":len(v),"bands":counts(v.values())}
            if b in CANDIDATES:
                p=[x["paired_days"][day] for x in pairs.values() if x["paired_days"][day]]
                paired[day]={"four_hours":len(p),"bands":counts([max(x["outbound"]["duration_seconds"],x["inbound"]["duration_seconds"])/60 for x in p]),
                    "indicative":{r:indicative_bands(pairs,list(canonical.values()),day=day,direction=r) for r in WINDOWS}}
        paris=next(d for d in ids if canonical[d]=="paris")
        rows[b]={"name":cand["base_name"],"research_only":b in CANDIDATES,"denominator":len(ids),
            "rec10_category_in_research_scope":q["category"],"assessed":q["assessed"],"assessed_weighted":q["assessed_weighted"],
            "quality_counts":dict(quality),"reference_bands":{k:{"count":len(v),"at_most_minutes":counts([m for m in v if m is not None])} for k,v in bands.items()},
            "direct_dated":direct,"paired_preliminary":paired,
            "paris_selected_reference":{"kind":_reference(cells[b,paris])[0],"minutes":_reference(cells[b,paris])[1]},
            "paris_preliminary":paris_screen(index[b,"paris"]) if b in CANDIDATES else None}
    # Compare exact same dated direct service category only. A count of common
    # sampled destinations is not overall superiority, even if all are faster.
    comparisons=[]
    for candidate in CANDIDATES:
        for existing in sorted(set(rows)-set(CANDIDATES)):
            common=[]
            for day in DATES:
                for role in WINDOWS:
                    a=samples[candidate,day,role];b=samples[existing,day,role]
                    for d in sorted(a.keys()&b.keys()):
                        common.append({"date":day,"direction":role,"destination_id":d,
                                       "candidate_min":a[d],"existing_min":b[d]})
            comparisons.append({"candidate":candidate,"existing":existing,
                "common_dated_destination_directions":len(common),
                "candidate_shorter":sum(x["candidate_min"]<x["existing_min"] for x in common),
                "equal":sum(x["candidate_min"]==x["existing_min"] for x in common),
                "existing_shorter":sum(x["candidate_min"]>x["existing_min"] for x in common),
                "samples":common,"overall_superiority_demonstrated":False})
    mixed,chosen=synthetic_scope(discovery,{"paris":"must_visit","colmar":"interested",
        "strasbourg":"maybe","mulhouse":"planned_only","obernai":"discarded"})
    for weights in (None,{"must_visit":7,"interested":4,"maybe":2,"planned_only":3}):
        compare_projection(discovery,mixed,chosen,weights=weights)
    result={"schema_version":1,"destination_count":len(ids),"base_count":len(rows),
            "public_priority":"interested (equal weights, synthetic)","existing_subset_parity":True,
            "mixed_priority_replays":2,"rows":rows,"pair_comparisons":comparisons,
            "direct_match_quality":"shared_operator_feed (REC11 B)",
            "limits":["No operational or ranking admission; all 68 destinations retained.",
                      "Exact dated direct samples are not frequency or general minima.",
                      "No matched preliminary coverage for the historical bases; no numerical mixing.",
                      "FIN14 housing insufficient for comparable 2027 costs; no financial ranking."],
            "elapsed_seconds":round(perf_counter()-start,3)}
    if len(rows)!=39 or len(ids)!=68 or len(comparisons)!=170:
        raise ValueError("Incomplete comparison scope")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    report=public_report()
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04B_PUBLIC_AUDIT",json.dumps({"bases":report["base_count"],"destinations":report["destination_count"],
          "matched_pairs":sum(p["common_dated_destination_directions"]>0 for p in report["pair_comparisons"]),
          "matched_observations":sum(p["common_dated_destination_directions"] for p in report["pair_comparisons"]),
          "elapsed_seconds":report["elapsed_seconds"],"existing_subset_parity":True}),flush=True)
