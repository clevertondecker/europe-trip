"""Prepare paired, dated Châtenois P811 documentary evidence.

Only the five destinations in the successful feeder audit; one same-day pair
per destination. No automatic admission, no reverse inference of GTFS rules.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from tools.base04e_chatenois_feeder import (
    read, RAW_SHA, PAIRS_SHA, FEED, STOPS, DAYS, TERMINAL, active, seconds, audit, require,
)
from tools.base04e_week_service_review import STATIONS, station_ok, SOURCE_HASH
from tools.base04a_corridor_compose import connection, effective_rail, extend_hub_path
from tools.base04e_week_registry import digest

AUDIT_SHA="236cec373aa73cbd4c5cf7ced067cd9da2268b6a37e04a670e4b7edc2aacc748"
TARGETS=("colmar","mulhouse","obernai","selestat","strasbourg")
SOURCE="https://transport.data.gouv.fr/resources/83634"
ARTIFACT=17011854128
RUN=49824547463


def capture(sample,i):
    raw=sample["source_rows"]
    s=sample["segments"][i]; leg=s["legs"][0]
    tid=leg["trip_id"]
    trip=next(t for t in raw["trips"] if t["trip_id"]==tid)
    route=next(r for r in raw["routes"] if r["route_id"]==trip["route_id"])
    stops={r["stop_id"]:r for r in raw["stops"]}
    a,b=[next(t for t in raw["stop_times"] if t["trip_id"]==tid
              and t["stop_id"]==leg[k+"_stop_id"]
              and int(t["stop_sequence"])==leg[k+"_stop_sequence"])
         for k in ("origin","destination")]
    sid=trip["service_id"]
    return {"segment_index":i,"leg":dict(leg,feed=FEED,origin_id=s["base_id"],destination_id=s["destination_id"]),
            "trip":trip,"route":route,"stops":[stops[a["stop_id"]],stops[b["stop_id"]]],
            "stop_times":[a,b],"calendar":[r for r in raw["calendar"] if r["service_id"]==sid],
            "calendar_dates":[r for r in raw["calendar_dates"] if r["service_id"]==sid
                              and r["date"]==sample["service_date"].replace("-","")],
            "frequencies":[r for r in raw["frequencies"] if r["trip_id"]==tid]}


def validate_capture(c,day):
    l,t,r=c["leg"],c["trip"],c["route"]
    a,b=c["stop_times"]; sa,sb=c["stops"]
    require(l["feed"]==FEED and type(c["segment_index"]) is int and c["segment_index"]>=0
            and t["trip_id"]==l["trip_id"]==a["trip_id"]==b["trip_id"]
            and t["route_id"]==l["route_id"]==r["route_id"]
            and t["service_id"]==l["service_id"] and r["route_type"]==l["route_type"]
            and not c["frequencies"] and active(c,day,t["service_id"]))
    require(a["pickup_type"]=="0" and b["drop_off_type"]=="0"
            and int(a["stop_sequence"])<int(b["stop_sequence"])
            and seconds(a["departure_time"])==l["departure_seconds"]<l["arrival_seconds"]==seconds(b["arrival_time"]))
    for k,s,st in (("origin",sa,a),("destination",sb,b)):
        require(l[k+"_stop_id"]==s["stop_id"]==st["stop_id"]
                and l[k+"_stop"]==s["stop_name"] and l[k+"_stop_sequence"]==int(st["stop_sequence"]))
    is_bus=l["route_type"]=="3"
    if is_bus:
        require(r["route_short_name"]==l["route_short_name"]=="P811"
                and {l["origin_id"],l["destination_id"]}=={"chatenois","selestat"})
        for s in (sa,sb):
            require(s["stop_id"] in STOPS and tuple(s[k] for k in ("stop_name","parent_station","stop_lat","stop_lon"))==STOPS[s["stop_id"]])
        require((sa["stop_id"]==TERMINAL)==(l["origin_id"]=="selestat"))
        require((sb["stop_id"]==TERMINAL)==(l["destination_id"]=="selestat"))
    else:
        require(l["route_type"]=="2" and effective_rail(l))
        for ident,s in ((l["origin_id"],sa),(l["destination_id"],sb)):
            require(ident in STATIONS and station_ok(FEED,ident,s,STATIONS[ident][0]))
    return l


def validate_direction(row):
    d,role,day=row["destination_id"],row["direction"],row["service_date"]
    require(d in TARGETS and role in ("outbound","inbound") and day in DAYS
            and 1<=len(row["captures"])<=3 and len(row["connections"])==len(row["captures"])-1)
    legs=[validate_capture(c,day) for c in row["captures"]]
    require((legs[0]["origin_id"],legs[-1]["destination_id"])==
            (("chatenois",d) if role=="outbound" else (d,"chatenois")))
    require(len({l["trip_id"] for l in legs})==len(legs))
    modes=[l["route_type"] for l in legs]
    require(modes==(["3"]+["2"]*(len(legs)-1) if role=="outbound" else ["2"]*(len(legs)-1)+["3"]))
    visited=()
    for l in legs:
        visited=extend_hub_path(visited,l)
        require(visited is not None)
    for i,(l,r,c) in enumerate(zip(legs,legs[1:],row["connections"])):
        sa=row["captures"][i]["stops"][1]; sb=row["captures"][i+1]["stops"][0]
        require(c["from_stop"]==sa and c["to_stop"]==sb)
        scoped=defaultdict(list)
        for rule in c["directed_rules"]:
            require(rule["from_stop_id"] in (sa["stop_id"],sa["parent_station"])
                    and rule["to_stop_id"] in (sb["stop_id"],sb["parent_station"]))
            scoped[rule["from_stop_id"],rule["to_stop_id"]].append(rule)
        actual=connection(l,r,{FEED:{sa["stop_id"]:sa,sb["stop_id"]:sb}},{FEED:scoped})
        require(actual==c["connection"] and actual is not None)
        # Never treat the physical return interchange as a reversed rule.
        expected="published_directed_transfer_hypothesis" if role=="outbound" else "documented_physical_interchange_hypothesis"
        require(actual["status"]==expected and actual["hub"]=="selestat"
                and actual["wait_seconds"]>=actual["minimum_seconds"]>=1200)
        require(bool(c["directed_rules"])==(role=="outbound"))
    start,end=legs[0]["departure_seconds"],legs[-1]["arrival_seconds"]
    require(0<=start<end<86400 and end-start==row["duration_seconds"]<=5400)
    require((21600<=start<43200) if role=="outbound" else (54000<=start<82800))
    return legs


def validate_registry(data):
    require(data["schema_version"]==1 and data["scope"]=="base04e_chatenois_documentary_pending_admission"
            and data["source_zip_sha256"]==RAW_SHA and data["pairs_zip_sha256"]==PAIRS_SHA
            and data["audit_zip_sha256"]==AUDIT_SHA and data["feed_sha256"]==SOURCE_HASH[FEED]
            and data["artifact_id"]==ARTIFACT and data["run_id"]==RUN and data["source_url"]==SOURCE
            and data["admitted_count"]==0 and data["return_verified"] is False
            and data["valid_for_2027"] is False and data["independent_corroboration"] is False)
    require(data["payload_sha256"]==digest({k:v for k,v in data.items() if k!="payload_sha256"}))
    require([p["destination_id"] for p in data["pairs"]]==list(TARGETS))
    for p in data["pairs"]:
        a,b=p["outbound"],p["inbound"]
        require(a["destination_id"]==b["destination_id"]==p["destination_id"]
                and a["service_date"]==b["service_date"]==p["service_date"]
                and a["direction"]=="outbound" and b["direction"]=="inbound")
        x,y=validate_direction(a),validate_direction(b)
        require(x[0]["origin_stop_id"]==y[-1]["destination_stop_id"]
                and x[-1]["destination_stop_id"]==y[0]["origin_stop_id"]
                and p["stay_seconds"]==y[0]["departure_seconds"]-x[-1]["arrival_seconds"]>=14400)
    return data


def build(raw,pairs,review):
    require(audit(raw,pairs)==review)
    by_day={x["service_date"]:x for x in raw["days"]}
    selected=[]
    for d in TARGETS:
        options=[]
        for p in review["paired_records"]:
            if p["destination_id"]!=d:
                continue
            result={k:p[k] for k in ("destination_id","service_date","stay_seconds")}
            for role,x in p["directions"].items():
                result[role]={"destination_id":d,"service_date":p["service_date"],"direction":role,
                    "duration_seconds":x["duration_seconds"],"connections":x["connections"],
                    "captures":[capture(by_day[p["service_date"]],i) for i in x["segment_indices"]]}
            # Select only fully bound pairs; never relax a rule to fill a quota.
            try:
                validate_direction(result["outbound"]);validate_direction(result["inbound"])
            except ValueError:
                continue
            options.append(result)
        require(bool(options))
        selected.append(min(options,key=lambda p:(p["outbound"]["duration_seconds"]+p["inbound"]["duration_seconds"],
                    -p["stay_seconds"],p["service_date"])))
    data={"schema_version":1,"scope":"base04e_chatenois_documentary_pending_admission",
        "source_zip_sha256":RAW_SHA,"pairs_zip_sha256":PAIRS_SHA,"audit_zip_sha256":AUDIT_SHA,
        "feed_sha256":SOURCE_HASH[FEED],"artifact_id":ARTIFACT,"run_id":RUN,"source_url":SOURCE,
        "pairs":selected,"admitted_count":0,"return_verified":False,"valid_for_2027":False,"independent_corroboration":False}
    data["payload_sha256"]=digest(data)
    return validate_registry(data)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("raw","pairs","audit","output"):
        p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    data=build(read(a.raw,RAW_SHA,"raw.json"),read(a.pairs,PAIRS_SHA,"pairs.json"),
               read(a.audit,AUDIT_SHA,"feeder.json"))
    a.output.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_CHATENOIS_REGISTRY",json.dumps({"directions":2*len(data["pairs"]),
        "payload_sha256":data["payload_sha256"],"pairs":[{"destination":p["destination_id"],"date":p["service_date"],
            "out_min":p["outbound"]["duration_seconds"]//60,"in_min":p["inbound"]["duration_seconds"]//60,
            "stay_min":p["stay_seconds"]//60} for p in data["pairs"]]},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
