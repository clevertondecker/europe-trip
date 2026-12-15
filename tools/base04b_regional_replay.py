"""Homogeneous offline replay of ten regional bases over the same retained graph.

Not a new provider collection or an exhaustive route search. The original
BASE04A corridor design gives different stop/edge coverage to different bases.
All ten use one base per invocation, the same dates, windows and search caps.
"""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter
import zipfile

from tools.base04a_corridor_compose import compose_day, load_reports, merge_villages, MANIFEST
from tools.base04a_consolidate import observation
from base04b_candidate_evidence_model import SCOPE, DATES, WINDOWS, BANDS, BLOCKERS, same_terminal

BASES=("colmar","selestat","strasbourg","mulhouse","saverne",
       "barr","benfeld","brumath","rouffach","chatenois")


def bands(values):
    return {str(m):sum(v<=m*60 for v in values) for m in BANDS}


def load_graph(inputs):
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    reports=load_reports(inputs,manifest)
    meta=json.loads(SCOPE.with_name("base04a_supplemental_2026_12.json").read_text(encoding="utf-8"))
    merge_villages(reports["fluo_integrated"],inputs/"villages.zip",meta["villages"])
    nl_meta=json.loads(SCOPE.with_name("base04a_nl_extended_2026_12.json").read_text(encoding="utf-8"))
    p=inputs/"dutch.zip"
    if hashlib.sha256(p.read_bytes()).hexdigest()!=nl_meta["zip_sha256"]:
        raise ValueError("Dutch artifact hash mismatch")
    with zipfile.ZipFile(p) as z:
        if len(z.namelist())!=1:
            raise ValueError("Unexpected Dutch archive")
        nl=json.loads(z.read(z.namelist()[0]))
    if (nl["feed"]!="ovapi_nl" or nl["sha256"]!=nl_meta["archive_sha256"]
        or [d["service_date"] for d in nl["days"]]!=list(DATES)
        or [d["utc_offset_seconds"] for d in nl["days"]]!=nl_meta["utc_offsets_seconds"]
        or nl["promotion_count"]!=0 or nl["valid_for_2027"] is not False):
        raise ValueError("Unexpected Dutch scope")
    reports["ovapi_nl"]=nl
    return reports,manifest,nl_meta,meta


def evaluate_base(reports,scope,b):
    ds=scope["destination_ids"]
    dests=[d for d in ds if d!=b]
    days={}
    for day in DATES:
        sample=compose_day(reports,{"base_ids":[b],"destination_ids":dests},day,max_legs=4)
        expected={(b,d,r) for d in dests for r in WINDOWS}
        found={(c["base_id"],c["destination_id"],c["direction"]) for c in sample["candidates"]}
        missing={(c["base_id"],c["destination_id"],c["direction"]) for c in sample["unresolved"]}
        if found&missing or found|missing!=expected or len(found)!=len(sample["candidates"]):
            raise ValueError("Incomplete replay scope")
        rows={}
        for i,c in enumerate(sample["candidates"]):
            # 0 is internal only: the resulting report has its own source
            # index and is not an original BASE04A observation artifact.
            o=observation(c,c["direction"],day,0,None,i)
            del o["artifact_id"]
            if not BLOCKERS.intersection(o["flags"]):
                rows[c["destination_id"],c["direction"]]=o
        pairs=[]
        for d in dests:
            a,z=rows.get((d,"outbound")),rows.get((d,"inbound"))
            if a and z and same_terminal(a,z) and z["departure_seconds"]-a["arrival_seconds"]>=14400 and z["arrival_seconds"]<86400:
                pairs.append({"destination_id":d,"outbound":a,"inbound":z,
                              "stay_seconds":z["departure_seconds"]-a["arrival_seconds"]})
        by_role={}
        for role in WINDOWS:
            vals={d:o for (d,r),o in rows.items() if r==role}
            by_role[role]={"denominator":len(ds),"local_count":int(b in ds),
                "sampled":len(vals),"unknown":len(dests)-len(vals),
                "bands":bands([o["duration_seconds"] for o in vals.values()]),
                "mode_counts":dict(Counter("rail_only" if o["modes"]==["rail"] else "road_or_multimodal" for o in vals.values())),
                "destination_samples":vals}
        days[day]={"directions":by_role,"paired_four_hours":len(pairs),
            "paired_bands":bands([max(p["outbound"]["duration_seconds"],p["inbound"]["duration_seconds"]) for p in pairs]),
            "paired_samples":pairs,"candidates":sample["candidates"],"diagnostics":sample["diagnostics"]}
    return days


def run(inputs):
    scope=json.loads(SCOPE.read_text(encoding="utf-8"))
    if not set(BASES)<=set(scope["existing_base_ids"]+scope["base_ids"]):
        raise ValueError("Unexpected comparison base")
    reports,manifest,nl,meta=load_graph(inputs)
    results={}
    for b in BASES:
        results[b]=evaluate_base(reports,scope,b)
        print("BASE04B_REGIONAL",b,json.dumps({d:{"out":v["directions"]["outbound"]["sampled"],
            "in":v["directions"]["inbound"]["sampled"],"pairs":v["paired_four_hours"],"pairs90":v["paired_bands"]["90"]}
            for d,v in results[b].items()}),flush=True)
    return {"schema_version":1,"base_ids":list(BASES),"destination_ids":scope["destination_ids"],
        "service_dates":list(DATES),"windows":{k:list(v) for k,v in WINDOWS.items()},"max_legs":4,
        "source_artifacts":[{"artifact_id":m["artifact_id"],"zip_sha256":m["zip_sha256"]} for m in manifest["sources"]]+[
            {"artifact_id":m["artifact_id"],"zip_sha256":m["zip_sha256"]} for m in (nl,meta["villages"])],
        "results":results,"qualified_count":0,"valid_for_2027":False,"return_verified":False,
        "limitations":["Same bounded method on retained graph only; original graph coverage differs by base.",
            "Single best sample per direction can miss a feasible same-day pair.",
            "Local destination is excluded from time arithmetic, never a zero-minute train.",
            "No metropolitan transfer estimate, frequency, fare, operational or ranking admission."]}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    a.output.write_text(json.dumps(run(a.inputs),ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
