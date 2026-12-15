"""Review all retained direct corridor segments, not just one fastest sample.

Uses the same strict REC06 capture validation and exact service concordance
as BASE04A direct review. No production registry mutation or frequency claim.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04a_direct_review import STATIONS, PREFIX, extract, compare
from tools.base04a_gtfs_pilot import SCOPE, WINDOWS
from tools.data37_gtfs_candidates import minutes

MANIFEST=SCOPE.with_name("base04a_corridors_full_2026_12.json")


def prepare(path,meta,manifest,scope):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=meta["zip_sha256"]:
        raise ValueError("Corridor ZIP hash mismatch")
    with zipfile.ZipFile(path) as z:
        if len(z.namelist())!=1:
            raise ValueError("Unexpected artifact entries")
        data=json.loads(z.read(z.namelist()[0]))
    if (data["feed"]!=meta["feed"] or data["sha256"]!=meta["archive_sha256"]
        or data["promotion_count"]!=0 or data["valid_for_2027"] is not False
        or [d["service_date"] for d in data["days"]]!=manifest["service_dates"]):
        raise ValueError("Corridor artifact mismatch")
    bases=set(scope["base_ids"])
    dests=set(scope["destination_ids"])
    indexes={}
    for sample in data["days"]:
        raw=sample["source_rows"]
        trips={r["trip_id"]:r for r in raw["trips"]}
        routes={r["route_id"]:r for r in raw["routes"]}
        times={(r["trip_id"],r["stop_id"],int(r["stop_sequence"])):r for r in raw["stop_times"]}
        sample["roles"]={role:{"candidates":[]} for role in WINDOWS}
        for i,c in enumerate(sample["segments"]):
            a,b=c["base_id"],c["destination_id"]
            if a in bases and b in dests:
                role="outbound"
            elif a in dests and b in bases:
                role="inbound"
            else:
                continue
            if a not in STATIONS or b not in STATIONS:
                continue
            l=c["legs"][0]
            dep,arr=l["departure_seconds"],l["arrival_seconds"]
            if (not WINDOWS[role][0]<=dep<WINDOWS[role][1] or l["route_type"]!="2"
                or not all(l[k].startswith(PREFIX[data["feed"]]) for k in ("origin_stop_id","destination_stop_id"))
                or not dep<arr<86400 or dep%60 or arr%60):
                continue
            trip=trips[l["trip_id"]]
            route=routes[l["route_id"]]
            o=times[l["trip_id"],l["origin_stop_id"],l["origin_stop_sequence"]]
            d=times[l["trip_id"],l["destination_stop_id"],l["destination_stop_sequence"]]
            if (trip["route_id"]!=l["route_id"] or trip["service_id"]!=l["service_id"]
                or route["route_type"]!=l["route_type"] or minutes(o["departure_time"])!=dep
                or minutes(d["arrival_time"])!=arr or int(o["stop_sequence"])>=int(d["stop_sequence"])):
                raise ValueError("Corridor direct sample mismatch")
            idx=len(sample["roles"][role]["candidates"])
            indexes[sample["service_date"],role,idx]=i
            sample["roles"][role]["candidates"].append(c)
    records=extract(data,meta,manifest["run_id"])
    for key,observations in records.items():
        day,role,*_=key
        for o in observations:
            o["source_segment_index"]=indexes[day,role,o.pop("candidate_index")]
    return records


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sncf",type=Path,required=True)
    p.add_argument("--fluo",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    scope=json.loads(SCOPE.read_text(encoding="utf-8"))
    sources={m["feed"]:m for m in manifest["sources"]}
    left=prepare(args.sncf,sources["sncf"],manifest,scope)
    right=prepare(args.fluo,sources["fluo_integrated"],manifest,scope)
    rows=compare(left,right)
    relations=sorted({(r["base_id"],r["destination_id"],r["direction"]) for r in rows})
    result={"schema_version":1,"scope":"isolated_candidate_evidence_only",
            "observations":rows,"relations":relations,"source_run_id":manifest["run_id"],
            "qualified_count":0,"promotion_count":0,"valid_for_2027":False,"return_verified":False,
            "limitations":["Exact dated shared-operator concordance, not independent verification.",
                "Retained direct segments, not an exhaustive frequency measurement. No official admission."]}
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04A_DIRECT_CORRIDOR",json.dumps({"observations":len(rows),"relations":len(relations),
        "by_relation":relations}),flush=True)

if __name__=="__main__":
    main()
