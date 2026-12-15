"""Compare exact public production output using the code in each checkout."""
import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path

from base_recommendation_evidence_model import build_recommendation_matrix
from base_recommendation_model import evaluate_matrix
from base_research_expanded_model import load_research
from comparison_destinations_model import ComparisonDestinations
from destination_identity import canonical_destination_id
from rec04_candidate_capabilities import candidate_capabilities
from rec06_base_research_model import load_rec06
from rec11_evidence_model import classify_evidence
from trip01_supplemental_discovery import build_exploration_discovery


def stable(value):
    if isinstance(value,dict):
        return {"map":[[stable(k),stable(v)] for k,v in sorted(value.items(),key=lambda x:repr(x[0]))]}
    if isinstance(value,(set,frozenset)):
        return {"set":sorted((stable(v) for v in value),key=lambda x:json.dumps(x,sort_keys=True))}
    if isinstance(value,(list,tuple)):
        return [stable(v) for v in value]
    if isinstance(value,Fraction):
        return {"fraction":[value.numerator,value.denominator]}
    if value is None or isinstance(value,(str,int,float,bool)):
        return value
    raise TypeError(type(value).__name__)


def digest(value):
    return hashlib.sha256(json.dumps(stable(value),ensure_ascii=False,separators=(",",":"),sort_keys=True).encode()).hexdigest()


def snapshot():
    discovery=build_exploration_discovery()
    research=load_research(include_candidates=True)
    overlay=load_rec06()
    ids={canonical_destination_id(d["id"]):d["id"] for d in discovery["destinations"]}
    if len(ids)!=len(discovery["destinations"]) or len(ids)!=68 or len(research["cities"])!=34:
        raise ValueError("Production scope changed")
    cases={}
    all_priorities={d:"interested" for d in ids}
    mixed={"paris":"must_visit","colmar":"interested","strasbourg":"maybe","mulhouse":"planned_only","obernai":"discarded"}
    for label,priorities,weights in (("public",all_priorities,None),("mixed_default",mixed,None),
                                    ("mixed_weighted",mixed,{"must_visit":7,"interested":4,"maybe":2,"planned_only":3})):
        entries=tuple((ids[d],p,None if p=="planned_only" else p,p=="planned_only") for d,p in sorted(priorities.items()))
        interests=ComparisonDestinations("base04b-baseline-synthetic",1,entries,())
        chosen=[d for d,p,_,_ in entries if p!="discarded"]
        matrix=build_recommendation_matrix(interests,chosen,discovery=discovery,research=research,
                                           projection_options={"rec06_overlay":overlay})
        result=evaluate_matrix(matrix,weights=weights)
        quality={}
        for c in result["candidates"]:
            b=c["base_id"]
            for dest in chosen:
                quality[b,dest]=classify_evidence(matrix["evidence"]["cells"][b,dest],c["qualification"],dest)
        cases[label]={"destinations":chosen,"weights":weights,"matrix":digest(matrix),
                      "recommendation":digest(result),"rec11":digest(quality),"cells":len(quality)}
    return {"base_ids":[r["id"] for r in research["cities"]],"destination_ids":sorted(ids),
            "production_research":digest(research),"rec06":digest(overlay),
            "capabilities":digest(candidate_capabilities()),"cases":cases}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    args.output.write_text(json.dumps(snapshot(),ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
