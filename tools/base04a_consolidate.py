"""Consolidate BASE04A attempts without admitting unqualified logistics.

Retain directional sample references, dated minima (not route minima), mode
conflicts, missing evidence, and independent-corroboration blockers.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04a_corridor_compose import effective_rail
from tools.base04a_gtfs_pilot import WINDOWS, SCOPE
from tools.data37_gtfs_candidates import public_route_type

AUDITS=SCOPE.parent
DAYS=("2026-12-19","2026-12-20","2026-12-22")
ARTIFACTS={
    16825972002:"d95ea702e174e7b18cdfa6a00e0b0b561edf05d1ff011a64fb0695f852923733",
    16826712079:"cb92030fcd67b1eb59c01737642a9f837bfdba12903dd9cee35eabaa7204897e",
    16827676092:"5fa5338baa9b885560164b3415c108738d679e5afa822aea501a0453a5f88ae1",
    16825972732:"e5160a69a861bc5ff993aa8f6a4fdf4aa5a388f3edf930e16c07f15c5198b6e7",
}


def load_zip(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Artifact SHA256 mismatch")
    with zipfile.ZipFile(path) as z:
        if len(z.namelist())!=1:
            raise ValueError("Unexpected ZIP entries")
        d=json.loads(z.read(z.namelist()[0]))
    if d["promotion_count"]!=0 or d["valid_for_2027"] is not False:
        raise ValueError("Unexpected promotion")
    if tuple(s["service_date"] for s in d["days"])!=DAYS:
        raise ValueError("Sample date mismatch")
    return d


def mode_conflict(leg):
    kind=leg["route_type"]
    return (kind=="2" or (kind.isdigit() and 100<=int(kind)<=117)) and not effective_rail(leg)


def flags(c):
    out=set()
    legs=c["legs"]
    if any(mode_conflict(l) for l in legs):
        out.add("published_mode_conflict")
    if c.get("last_mile_unresolved"):
        out.add("last_mile_unresolved")
    path=[]
    for l in legs:
        for hub in l.get("reviewed_hub_path",[]):
            if path and path[-1]==hub:
                continue
            if hub in path:
                out.add("interior_station_revisit")
            path.append(hub)
    for left,right in zip(legs,legs[1:]):
        if right["departure_seconds"]<left["arrival_seconds"]:
            raise ValueError("Negative connection interval")
    for idx,conn in enumerate(c.get("connections",[])):
        kind=conn.get("status")
        if kind in ("cross_feed_rail_station_hypothesis","same_station_rail_hypothesis"):
            out.add("station_interchange_hypothesis")
            if not effective_rail(legs[idx]) or not effective_rail(legs[idx+1]):
                out.add("rail_interchange_mode_conflict")
        if kind=="documented_physical_interchange_hypothesis":
            out.add("physical_interchange_not_published_rule")
        if kind=="same_stop_hypothesis":
            out.add("same_stop_transfer_hypothesis")
        if kind=="published_directed_transfer_hypothesis":
            out.add("published_transfer_not_operational_guarantee")
    return sorted(out)


def key_of(c, role, composed):
    a,b=c["base_id"],c["destination_id"]
    return (a,b,role) if composed or role=="outbound" else (b,a,role)


def observation(c,role,date,artifact,feed,idx,*,departure_window=None):
    window=WINDOWS[role] if departure_window is None else departure_window
    legs=c["legs"]
    if (not legs or c["service_date"]!=date
        or c.get("status")!="candidate_only" or c.get("valid_for_2027") is not False
        or c.get("return_verified") is not False
        or any(not public_route_type(l["route_type"]) for l in legs)):
        raise ValueError("Invalid candidate")
    dep,arr=legs[0]["departure_seconds"],legs[-1]["arrival_seconds"]
    if not window[0]<=dep<window[1] or arr-dep!=c["duration_seconds"]:
        raise ValueError("Candidate clock mismatch")
    return {"artifact_id":artifact,"service_date":date,"candidate_index":idx,
        "duration_seconds":arr-dep,"departure_seconds":dep,"arrival_seconds":arr,
        "departure_window_seconds":list(window),
        "origin_stop_id":legs[0]["origin_stop_id"],"destination_stop_id":legs[-1]["destination_stop_id"],
        "origin_feed":legs[0].get("feed",feed),"destination_feed":legs[-1].get("feed",feed),
        "transfers":len(legs)-1,
        "feeds":sorted({l.get("feed",feed) for l in legs}),
        "modes":sorted({"rail" if effective_rail(l) else "multimodal_or_road" for l in legs}),
        "flags":flags(c)}


def build(scope,reports,composed,composition_id,leads,previous=()):
    keys={(b,d,r) for b in scope["base_ids"] for d in scope["destination_ids"] for r in scope["directions"]}
    obs=defaultdict(list)
    mapped=defaultdict(set)
    source_leads=defaultdict(list)
    for lead in leads:
        key=lead["base_id"],lead["destination_id"],lead["direction"]
        if key in keys:
            source_leads[key].append(lead)
    for artifact,data in reports.items():
        for sample in data["days"]:
            day=sample["service_date"]
            for role,entry in sample["roles"].items():
                for a,b in entry["mapped"]:
                    key=(a,b,role) if role=="outbound" else (b,a,role)
                    if key in keys:
                        mapped[key].add((artifact,day))
                for idx,c in enumerate(entry["candidates"]):
                    key=key_of(c,role,False)
                    if key not in keys:
                        raise ValueError("Unexpected candidate relation")
                    obs[key].append(observation(c,role,day,artifact,data["feed"],idx))
    for artifact,composition in [*previous,(composition_id,composed)]:
        for day in composition["days"]:
            date=day["service_date"]
            seen=set()
            for idx,c in enumerate(day["candidates"]):
                role=c["direction"]
                key=key_of(c,role,True)
                if key not in keys or key in seen:
                    raise ValueError("Unexpected composed relation")
                seen.add(key)
                obs[key].append(observation(c,role,date,artifact,None,idx))
            unresolved={(r["base_id"],r["destination_id"],r["direction"]) for r in day["unresolved"]}
            if seen & unresolved or seen | unresolved != keys:
                raise ValueError("Incomplete daily composition attempt")
    rows=[]
    for key in sorted(keys):
        b,d,r=key
        observations=obs[key]
        conflicts={"published_mode_conflict","rail_interchange_mode_conflict","interior_station_revisit"}
        clean=[o for o in observations if not conflicts.intersection(o["flags"])]
        usable=[o for o in clean if "last_mile_unresolved" not in o["flags"]]
        if b==d:
            status="local"
        elif usable:
            status="preliminary"
        elif clean:
            status="preliminary_terminal_only"
        elif observations:
            status="conflicting"
        elif source_leads[key]:
            status="documentary_only"
        else:
            status="no_evidence_in_bounded_search"
        daily={}
        for date in DAYS:
            day=[o for o in usable if o["service_date"]==date]
            daily[date]={"observations":sum(o["service_date"]==date for o in observations),
                "best_sample_seconds":min((o["duration_seconds"] for o in day),default=None)}
        blockers=["independent_exact_service_or_reviewed_chain_not_established"]
        if status=="conflicting":
            blockers.append("resolve_published_mode_or_path_conflict")
        if status=="preliminary_terminal_only":
            blockers.append("last_mile_missing")
        if not observations:
            blockers.append("complete_dated_journey_not_found")
        rows.append({"base_id":b,"destination_id":d,"direction":r,"status":status,
            "days":daily,"source_observations":observations,"documentary_leads":source_leads[key],
            "mapped_attempts":[{"artifact_id":a,"service_date":dt} for a,dt in sorted(mapped[key])],
            "composition_attempted_dates":list(DAYS),"qualification_blockers":blockers,
            "qualified":False,"return_verified":False,"valid_for_2027":False})
    stats=Counter(r["status"] for r in rows)
    return {"schema_version":1,"scope":scope,"composition_artifact_id":composition_id,
        "previous_composition_artifact_ids":[i for i,_ in previous],
        "relation_count":len(rows),"status_counts":dict(stats),
        "candidate_relations":sum(bool(r["source_observations"]) for r in rows),
        "qualified_count":0,"promotion_count":0,"valid_for_2027":False,
        "rows":rows}


def attach_direct_review(result,path):
    """Bind validated direct captures to the isolated ledger, not REC06 admission."""
    expected="03cd8a9260e744332fbbeb6157eaabf7d6d1538c61cbb8bd37baad0e68b56921"
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError("Direct review artifact hash mismatch")
    with zipfile.ZipFile(path) as z:
        review=json.loads(z.read("base04a-direct-review.json"))
    if review["qualified_count"]!=0 or review["promotion_count"]!=0:
        raise ValueError("Unexpected direct review admission")
    rows={(r["base_id"],r["destination_id"],r["direction"]):r for r in result["rows"]}
    found=set()
    for idx,entry in enumerate(review["observations"]):
        key=entry["base_id"],entry["destination_id"],entry["direction"]
        row=rows[key]
        if row["status"]!="preliminary" or entry["agreement_kind"]!="exact_dated_service" or entry["independent_corroboration"] is not False or entry["qualified"] is not False:
            raise ValueError("Unexpected direct review scope or status")
        for o in entry["observations"]:
            capture=o["capture"]
            matches=[s for s in row["source_observations"]
                     if s["artifact_id"]==capture["artifact_id"]
                     and s["candidate_index"]==o["candidate_index"]
                     and s["service_date"]==entry["service_date"]
                     and s["origin_stop_id"]==capture["origin"][0]
                     and s["destination_stop_id"]==capture["destination"][0]
                     and s["departure_seconds"]==entry["departure_seconds"]
                     and s["arrival_seconds"]==entry["arrival_seconds"]
                     and s["transfers"]==0 and not s["flags"]]
            if len(matches)!=1:
                raise ValueError("Direct capture does not match original ledger observation")
        row.setdefault("direct_capture_review",[]).append({"artifact_id":16828649218,
             "observation_index":idx,"service_date":entry["service_date"],
             "agreement_kind":"exact_dated_service","concordance":"same_duration_shared_operator_feed",
             "independent_corroboration":False,"qualified":False})
        row["qualification_blockers"]=["explicit_REC06_registry_and_candidate_base_scope_review_pending"]
        found.add(key)
    if found!=set(map(tuple,review["relations"])):
        raise ValueError("Direct review relation mismatch")
    result["direct_capture_review_relations"]=len(found)
    result["direct_capture_review_observations"]=len(review["observations"])


def attach_daytime_returns(result,path):
    """Retain morning returns separately from the standard evening window."""
    source=load_zip(path,"fd013615870d959d2020e6d7168bf874be8bc4069701c153c1cbf085954dd7e1")
    if source["sample_purpose"]!="morning_return_for_multiday_trip_only":
        raise ValueError("Unexpected daytime return purpose")
    rows={(r["base_id"],r["destination_id"],r["direction"]):r for r in result["rows"]}
    found=set()
    clean=set()
    for day in source["days"]:
        date=day["service_date"]
        seen=set()
        for idx,c in enumerate(day["candidates"]):
            key=c["base_id"],c["destination_id"],c["direction"]
            if key in seen or key[2]!="inbound" or rows[key]["status"]!="no_evidence_in_bounded_search":
                raise ValueError("Unexpected daytime return scope")
            if c.get("departure_window_seconds")!=[21600,54000]:
                raise ValueError("Unexpected daytime departure window")
            o=observation(c,"inbound",date,16830222790,None,idx,departure_window=(21600,54000))
            rows[key].setdefault("daytime_return_observations",[]).append(o)
            seen.add(key);found.add(key)
            if not {"published_mode_conflict","rail_interchange_mode_conflict","interior_station_revisit","last_mile_unresolved"}.intersection(o["flags"]):
                clean.add(key)
        unresolved={(r["base_id"],r["destination_id"],r["direction"]) for r in day["unresolved"]}
        if seen & unresolved or seen | unresolved != set(rows):
            raise ValueError("Incomplete daytime supplement scope")
    for key in found:
        rows[key]["daytime_return_status"]="preliminary_multiday_only" if key in clean else "conflicting_or_terminal_only"
    result["daytime_return_relations"]=len(found)
    result["daytime_return_complete_preliminary_relations"]=len(clean)
    result["any_window_candidate_relations"]=result["candidate_relations"]+len(found)
    result["any_window_without_candidate_relations"]=result["relation_count"]-result["any_window_candidate_relations"]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--composition-id",type=int,required=True)
    p.add_argument("--composition-sha256",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--previous-composition",action="append",nargs=2,default=[],metavar=("ID","SHA256"))
    p.add_argument("--direct-review",type=Path)
    p.add_argument("--daytime-returns",type=Path)
    args=p.parse_args()
    scope=json.loads(SCOPE.read_text(encoding="utf-8"))
    leads=json.loads((AUDITS/"base04a_initial_sources_2026_12.json").read_text(encoding="utf-8"))["observations"]
    reports={i:load_zip(args.inputs/f"{i}.zip",digest) for i,digest in ARTIFACTS.items()}
    composed=load_zip(args.inputs/f"{args.composition_id}.zip",args.composition_sha256)
    previous=[(int(i),load_zip(args.inputs/f"{i}.zip",digest)) for i,digest in args.previous_composition]
    if len({i for i,_ in previous}|{args.composition_id})!=len(previous)+1:
        raise ValueError("Duplicate composition artifact")
    result=build(scope,reports,composed,args.composition_id,leads,previous)
    if args.direct_review:
        attach_direct_review(result,args.direct_review)
    if args.daytime_returns:
        attach_daytime_returns(result,args.daytime_returns)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    keys=("relation_count","status_counts","candidate_relations","qualified_count","direct_capture_review_relations","direct_capture_review_observations","daytime_return_relations","daytime_return_complete_preliminary_relations","any_window_candidate_relations","any_window_without_candidate_relations")
    print("BASE04A_LEDGER",json.dumps({k:result[k] for k in keys if k in result}),flush=True)


if __name__=="__main__":
    main()
