"""Strict isolated BASE04E weekly registry preparation.

No production admission. Capture selected new directions with both original
published clocks, active calendars and complete retained transfer-rule context.
"""
import argparse
from collections import defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import zipfile

from rec06_data52_crossfeed import validate_capture
from tools.base04e_week_service_review import (
    read, station_ok, clock_match, normalized_line, STATIONS, SOURCE_HASH, PINS,
)
from tools.base04a_corridor_compose import connection, extend_hub_path
from tools.base04e_normal_week import BASES, TARGETS, DAYS
from tools.base04e_rail_chain_replay import seconds

ROOT = Path(__file__).resolve().parents[1]
REVIEW_SHA = "df0ace85cf50f6a9149732db2762ccd0256385ceae89a91e8f169a945a67da0b"
FEEDS = {
    "sncf": ("https://transport.data.gouv.fr/datasets/horaires-sncf", SOURCE_HASH["sncf"], 49824547463, 17013117200),
    "fluo_integrated": ("https://transport.data.gouv.fr/resources/83634", SOURCE_HASH["fluo_integrated"], 49824547463, 17011854128),
}
WINDOWS = {"outbound": (21600,43200), "inbound": (54000,82800)}
DATE_SET = {d.isoformat() for d in DAYS}


def require(ok):
    if not ok:
        raise ValueError("Invalid BASE04E weekly registry evidence")


def digest(data):
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def clock(s):
    require(type(s) is int and 0 <= s < 86400 and s % 60 == 0)
    return f"{s//3600:02}:{s%3600//60:02}"


def direction_key(row):
    return row["base_id"],row["destination_id"],row["direction"]


def load_review(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==REVIEW_SHA)
    with zipfile.ZipFile(path) as z:
        require(z.namelist()==["reviewed.json"])
        data=json.loads(z.read("reviewed.json"))
    require(data["source_hashes"]==SOURCE_HASH and data["artifact_hashes"]==PINS
            and data["admitted_count"]==0 and data["return_verified"] is False)
    keys=[(r["base_id"],r["destination_id"],r["service_date"]) for r in data["rows"]]
    require(len(keys)==len(set(keys)) and set(keys)=={(b,d,t) for b in BASES for d in TARGETS for t in DATE_SET})
    return data


def choose(review,old):
    grouped=defaultdict(list)
    for r in review["rows"]:
        for role, candidate in r["directions"].items():
            if candidate is None or direction_key(candidate) in old:
                continue
            for c in [candidate]+([r["paired_sample"][role]] if r["paired_sample"] else []):
                if len(c["legs"])>=2 or c["legs"][0]["arrival_agreement"]=="exact_arrival":
                    grouped[direction_key(c)].append(c)
    return [min(v,key=lambda c:(c["duration_seconds"],len(c["legs"]),c["service_date"],
                                c["legs"][0]["departure_seconds"],tuple(l["service"] for l in c["legs"])))
            for _,v in sorted(grouped.items())]


def index(report,day):
    sample=next(d for d in report["days"] if d["service_date"]==day)
    raw=sample["source_rows"]
    return sample,{r["trip_id"]:r for r in raw["trips"]},{r["route_id"]:r for r in raw["routes"]},{
        r["stop_id"]:r for r in raw["stops"]},{
        (r["trip_id"],r["stop_id"],int(r["stop_sequence"])):r for r in raw["stop_times"]}


def capture(report, indexed, leg, feed):
    sample,trips,routes,stops,times=indexed
    r=leg["sources"][feed]
    i=r["segment_index"]
    segment=sample["segments"][i]
    require(segment["base_id"]==leg["origin_id"] and segment["destination_id"]==leg["destination_id"]
            and segment["legs"]==[{k:v for k,v in r.items() if k not in ("feed","origin_id","destination_id","segment_index")}])
    t=trips[r["trip_id"]]; route=routes[t["route_id"]]
    a,b=[times[t["trip_id"],r[x+"_stop_id"],r[x+"_stop_sequence"]] for x in ("origin","destination")]
    sid=t["service_id"]
    raw=sample["source_rows"]
    return {"segment_index":i,"segment":segment["legs"][0],"trip":t,"route":route,
            "stops":[stops[a["stop_id"]],stops[b["stop_id"]]],"stop_times":[a,b],
            "calendar":[x for x in raw["calendar"] if x["service_id"]==sid],
            "calendar_dates":[x for x in raw["calendar_dates"] if x["service_id"]==sid and
                              x["date"]==sample["service_date"].replace("-","")],
            "frequencies":[x for x in raw["frequencies"] if x["trip_id"]==t["trip_id"]],
            "retrieved_at":report["retrieved_at"]}


def relevant_rules(sample,left,right,feed):
    a=left["observations"][feed]["stops"][1]
    b=right["observations"][feed]["stops"][0]
    origins={a["stop_id"],a["parent_station"]}
    targets={b["stop_id"],b["parent_station"]}
    return [r for r in sample["source_rows"]["transfers"]
            if r.get("from_stop_id") in origins and r.get("to_stop_id") in targets]


def build_entry(row,reports,indexes, *, feeds=FEEDS, stations=STATIONS, targets=TARGETS):
    day=row["service_date"]
    legs=[]
    for l in row["legs"]:
        legs.append({**{k:v for k,v in l.items() if k!="sources"},
            "observations":{f:capture(reports[f],indexes[f,day],l,f) for f in feeds}})
    connections=[]
    for a,b,c in zip(legs,legs[1:],row["connections"]):
        connections.append({**c,"raw_rules":{f:relevant_rules(indexes[f,day][0],a,b,f) for f in feeds}})
    out={**row,"legs":legs,"connections":connections}
    validate_entry(out, feeds=feeds, stations=stations, targets=targets)
    return out


def validate_observation(o,leg,feed,day, *, feeds=FEEDS, stations=STATIONS):
    t,r=o["trip"],o["route"]
    a,b=o["stop_times"]; sa,sb=o["stops"]
    l=o["segment"]
    no=re.match(r"(?:SNCF:)?OCESN(\d+)F\d+",t["trip_id"])
    require(no is not None and str(int(no[1]))==leg["service"]==str(t["trip_headsign"]).lstrip("0")
            and ":CTE:" not in t["trip_id"] and t["trip_id"]==a["trip_id"]==b["trip_id"]==l["trip_id"]
            and t["route_id"]==r["route_id"]==l["route_id"] and r["route_type"]==l["route_type"]=="2"
            and t["service_id"]==l["service_id"] and not o["frequencies"]
            and type(o["segment_index"]) is int and o["segment_index"]>=0
            and o["retrieved_at"][:10]=="2026-12-16")
    for key,ident,s,st in (("origin",leg["origin_id"],sa,a),("destination",leg["destination_id"],sb,b)):
        require(station_ok(feed,ident,s,stations[ident][0],stations=stations)
                and s["stop_id"]==st["stop_id"]==l[key+"_stop_id"]
                and s["stop_name"]==l[key+"_stop"]
                and int(st["stop_sequence"])==l[key+"_stop_sequence"])
    dep,arr=seconds(a["departure_time"]),seconds(b["arrival_time"])
    require(dep==l["departure_seconds"]==leg["departure_seconds"] and arr==l["arrival_seconds"]
            and l["reviewed_hub_path"]==leg["reviewed_hub_path"])
    cal=o["calendar"]; exceptions=o["calendar_dates"]; sid=t["service_id"]
    require(len(cal)<=1 and all(x["service_id"]==sid for x in cal+exceptions)
            and all(x["date"]==day.replace("-","") for x in exceptions))
    c=cal[0] if cal else None
    weekdays="".join(c[k] for k in ("monday","tuesday","wednesday","thursday","friday","saturday","sunday")) if c else None
    src,sha,run,artifact=feeds[feed]
    cap=dict(feed=feed,service=leg["service"],trip_id=t["trip_id"],route_id=r["route_id"],
        agency_id=r["agency_id"],route_type=r["route_type"],calendar=[sid,c["start_date"] if c else None,
        c["end_date"] if c else None,weekdays,[[e["date"],e["exception_type"]] for e in exceptions]],
        origin=[sa["stop_id"],int(a["stop_sequence"]),clock(dep),a["pickup_type"],a["drop_off_type"]],
        destination=[sb["stop_id"],int(b["stop_sequence"]),clock(arr),b["pickup_type"],b["drop_off_type"]],
        frequency_templates=[],source_url=src,feed_sha256=sha,run_id=run,artifact_id=artifact,
        access_method="reviewed_gtfs_rows",service_date=day)
    validate_capture(cap,date.fromisoformat(day),feeds=feeds,stops={
        (feed,sa["stop_id"]):(sa["stop_name"],sa["parent_station"],leg["origin_id"]),
        (feed,sb["stop_id"]):(sb["stop_name"],sb["parent_station"],leg["destination_id"])})
    return cap


def validate_entry(row, *, feeds=FEEDS, stations=STATIONS, targets=TARGETS):
    b,d,role=direction_key(row); day=row["service_date"]
    legs=row["legs"]
    require(b in BASES and d in targets and role in WINDOWS and day in DATE_SET
            and 1<=len(legs)<=3 and len(row["connections"])==len(legs)-1
            and len({l["service"] for l in legs})==len(legs))
    target="paris_est" if d=="paris" else d
    require((legs[0]["origin_id"],legs[-1]["destination_id"])==
            ((b,target) if role=="outbound" else (target,b)))
    start,end=legs[0]["departure_seconds"],legs[-1]["arrival_seconds"]
    require(WINDOWS[role][0]<=start<WINDOWS[role][1] and start<end<86400
            and end-start==row["duration_seconds"] and row["duration_seconds"]<=21600)
    visited=()
    for l in legs:
        require(set(l["observations"])==set(feeds))
        caps={f:validate_observation(l["observations"][f],l,f,day,feeds=feeds,stations=stations) for f in feeds}
        s,f=l["observations"]["sncf"],l["observations"]["fluo_integrated"]
        sa,sd=map(seconds,(s["stop_times"][1]["arrival_time"],s["stop_times"][1]["departure_time"]))
        fa,fd=map(seconds,(f["stop_times"][1]["arrival_time"],f["stop_times"][1]["departure_time"]))
        require(l["arrival_agreement"]==clock_match(sa,sd,fa,fd) and l["arrival_agreement"] is not None
                and l["arrival_seconds"]==max(sa,fa)
                and normalized_line(caps["sncf"]["route_id"],"sncf")==normalized_line(caps["fluo_integrated"]["route_id"],"fluo_integrated")
                and bool(normalized_line(caps["sncf"]["route_id"],"sncf")))
        visited=extend_hub_path(visited,l)
        require(visited is not None)
    if len(legs)==1:
        require(legs[0]["arrival_agreement"]=="exact_arrival")
    for l,r,c in zip(legs,legs[1:],row["connections"]):
        wait=r["departure_seconds"]-l["arrival_seconds"]
        require(l["destination_id"]==r["origin_id"]==c["hub"] and 1200<=wait<=7200
                and wait==c["wait_seconds"] and c["operation_verified"] is False)
        floors=[]
        for f in feeds:
            a,b=l["observations"][f],r["observations"][f]
            sa,sb=a["stops"][1],b["stops"][0]
            require(a["trip"]["trip_id"]!=b["trip"]["trip_id"] and sa["parent_station"]==sb["parent_station"])
            raw=c["raw_rules"][f]
            rules=defaultdict(list)
            for rule in raw:
                require(rule.get("from_stop_id") in {sa["stop_id"],sa["parent_station"]}
                        and rule.get("to_stop_id") in {sb["stop_id"],sb["parent_station"]})
                rules[rule["from_stop_id"],rule["to_stop_id"]].append(rule)
            la=dict(a["segment"],feed=f,origin_id=l["origin_id"],destination_id=l["destination_id"])
            lb=dict(b["segment"],feed=f,origin_id=r["origin_id"],destination_id=r["destination_id"])
            actual=connection(la,lb,{f:{sa["stop_id"]:sa,sb["stop_id"]:sb}},{f:rules})
            require(actual is not None and actual==c["sources"][f] and wait>=actual["minimum_seconds"])
            floors.append(actual["minimum_seconds"])
        require(c["minimum_seconds"]==max(floors))
    return row


def validate_registry(data,old):
    require(data["schema_version"]==1 and data["scope"]=="base04e_weekly_candidate_registry_pending_admission"
            and data["review_zip_sha256"]==REVIEW_SHA and data["artifact_hashes"]==PINS
            and data["source_hashes"]==SOURCE_HASH and data["admitted_count"]==0
            and data["return_verified"] is False and data["valid_for_autumn_2027"] is False
            and data["independent_corroboration"] is False)
    require(data["payload_sha256"]==digest({k:v for k,v in data.items() if k!="payload_sha256"}))
    keys=[]
    for row in data["records"]:
        validate_entry(row)
        keys.append(direction_key(row))
    require(keys==sorted(set(keys)) and not set(keys)&old)
    return data


def old_keys():
    data=json.loads((ROOT/"data/base04b_reviewed_direct_2026_12.json").read_text(encoding="utf-8"))
    return {direction_key(r) for r in data["records"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("sncf","fluo","review","output"):
        p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    reports={"sncf":read(a.sncf,"sncf"),"fluo_integrated":read(a.fluo,"fluo_integrated")}
    indexes={(f,d):index(r,d) for f,r in reports.items() for d in DATE_SET}
    review=load_review(a.review); old=old_keys()
    records=[build_entry(row,reports,indexes) for row in choose(review,old)]
    data={"schema_version":1,"scope":"base04e_weekly_candidate_registry_pending_admission",
        "review_zip_sha256":REVIEW_SHA,"artifact_hashes":PINS,"source_hashes":SOURCE_HASH,
        "records":records,"admitted_count":0,"valid_for_autumn_2027":False,
        "independent_corroboration":False,"return_verified":False}
    data["payload_sha256"]=digest(data)
    validate_registry(data,old)
    a.output.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_REGISTRY",json.dumps({"records":len(records),"direct":sum(len(r["legs"])==1 for r in records),
        "composed":sum(len(r["legs"])>1 for r in records),"payload_sha256":data["payload_sha256"],
        "by_base":{b:{role:sorted(r["destination_id"] for r in records if r["base_id"]==b and r["direction"]==role)
                    for role in WINDOWS} for b in BASES}}),flush=True)


if __name__=="__main__":
    main()
