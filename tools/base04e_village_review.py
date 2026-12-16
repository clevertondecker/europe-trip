"""Validate village pairs against the original coherent Fluo source rows.

A successful review is documentary evidence only; no REC06 write or promotion.
"""
import argparse
from collections import defaultdict, Counter
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04e_chatenois_registry import capture
from tools.base04e_chatenois_feeder import active, seconds, STOPS as P811_STOPS
from tools.base04e_last_mile_replay import permitted
from tools.base04e_expanded_service_review import STATION_SET
from tools.base04e_week_service_review import station_ok
from tools.base04a_last_mile_scan import exact_stops
from tools.base04a_corridor_compose import connection, effective_rail, extend_hub_path
from tools.base04e_normal_week import pair_samples, BASES, DAYS
from tools.base04e_week_registry import digest

ARTIFACT = 17031065888
ZIP_SHA = "51b3d711f6f577fcaa725f6d07eb09179437ecc216c27577064376ce7234059c"
SOURCE_SHA = "5e645d9f3ffdca7fd68020a1676771c0087d10f35e04a1d6053a4adf53779a42"
FEED = "fluo_integrated"
TARGETS = ("eguisheim","kaysersberg","riquewihr")
DATES = {d.isoformat() for d in DAYS}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==ZIP_SHA,"archive digest")
    with zipfile.ZipFile(path) as z:
        raw, replay = (json.loads(z.read(n)) for n in ("fluo.json","replay.json"))
    require(raw["feed"]==FEED and raw["sha256"]==SOURCE_SHA
            and replay["source_hashes"][FEED]==SOURCE_SHA
            and raw["promotion_count"]==0 and replay["admitted_count"]==0
            and raw["valid_for_2027"] is False and replay["valid_for_2027"] is False
            and raw["return_verified"] is False and replay["return_verified"] is False,
            "source identity")
    return raw,replay


def endpoint_ok(ident, stop, leg):
    sid=stop["stop_id"]
    if effective_rail(leg):
        return ident in STATION_SET and station_ok(FEED,ident,stop,STATION_SET[ident][0],stations=STATION_SET)
    if leg.get("route_short_name")=="P811":
        return (sid in P811_STOPS and tuple(stop[k] for k in ("stop_name","parent_station","stop_lat","stop_lon"))==P811_STOPS[sid]
                and (ident=="selestat")== (sid=="SNCF:OCECarTER87214056"))
    if ident in ("eguisheim","kaysersberg"):
        return exact_stops({sid:stop}).get(sid)==ident
    if ident=="riquewihr":
        # Existing exact DATA55 stop; require label and village geography too.
        return sid=="CG68:575" and "riquewihr" in stop["stop_name"].casefold() and abs(float(stop["stop_lat"])-48.166)<.015 and abs(float(stop["stop_lon"])-7.298)<.015
    if ident=="colmar":
        return (sid in {"CG68:130","CG68:8036"} and stop["parent_station"]=="ST:139982"
                and stop.get("stop_code")=={"CG68:130":"4791377","CG68:8036":"4792300"}[sid]
                and abs(float(stop["stop_lat"])-48.073527)<.005 and abs(float(stop["stop_lon"])-7.347756)<.005)
    return False


def segment_key(l):
    return tuple(l[k] for k in ("trip_id","origin_stop_id","destination_stop_id","origin_stop_sequence","destination_stop_sequence"))


def review_direction(sample, candidate):
    day=sample["service_date"]
    require(candidate["service_date"]==day and day in DATES and candidate["direction"] in ("outbound","inbound"),"date")
    require(candidate["promoted"] is False and candidate["valid_for_2027"] is False and candidate["return_verified"] is False,"promotion")
    require(sample["calendar"]["date_covered"] and sample["calendar"]["active_services"] and sample["utc_offset_seconds"]==3600,"calendar")
    raw=sample["source_rows"]
    indices={segment_key(s["legs"][0]):i for i,s in enumerate(sample["segments"])}
    legs=candidate["legs"]
    require(1<=len(legs)<=4 and len(candidate["connections"])==len(legs)-1,"chain size")
    captures=[]
    visited=()
    for l in legs:
        require(l["feed"]==FEED,"feed")
        i=indices.get(segment_key(l))
        require(i is not None,"segment missing")
        seg=sample["segments"][i]
        c=capture(sample,i)
        require(c["leg"]==l and permitted(FEED,seg),"segment mismatch or mode")
        t,r=c["trip"],c["route"]
        a,b=c["stop_times"]; sa,sb=c["stops"]
        require(t["trip_id"]==l["trip_id"]==a["trip_id"]==b["trip_id"]
                and t["route_id"]==l["route_id"]==r["route_id"]
                and t["service_id"]==l["service_id"] and r["route_type"]==l["route_type"]
                and not c["frequencies"] and active(raw,day,t["service_id"]),"trip/calendar mismatch")
        require(a["pickup_type"]=="0" and b["drop_off_type"]=="0"
                and int(a["stop_sequence"])<int(b["stop_sequence"])
                and seconds(a["departure_time"])==l["departure_seconds"]<l["arrival_seconds"]==seconds(b["arrival_time"]),"clocks/pickup")
        for side,stop,st in (("origin",sa,a),("destination",sb,b)):
            require(stop["stop_id"]==st["stop_id"]==l[side+"_stop_id"]
                    and stop["stop_name"]==l[side+"_stop"]
                    and int(st["stop_sequence"])==l[side+"_stop_sequence"]
                    and endpoint_ok(l[side+"_id"],stop,l),"endpoint")
        if not effective_rail(l):
            require(r.get("route_short_name")==l.get("route_short_name"),"bus line")
        visited=extend_hub_path(visited,l)
        require(visited is not None,"revisit")
        captures.append(c)
    require(len({l["trip_id"] for l in legs})==len(legs),"repeated trip")
    require((legs[0]["origin_id"],legs[-1]["destination_id"])==
            ((candidate["base_id"],candidate["destination_id"]) if candidate["direction"]=="outbound"
             else (candidate["destination_id"],candidate["base_id"])),"direction")
    start,end=legs[0]["departure_seconds"],legs[-1]["arrival_seconds"]
    lo,hi=(21600,43200) if candidate["direction"]=="outbound" else (54000,82800)
    require(lo<=start<hi and start<end<86400 and end-start==candidate["duration_seconds"],"elapsed")
    stops={s["stop_id"]:s for s in raw["stops"]}
    rules=defaultdict(list)
    for r in raw["transfers"]:
        rules[r["from_stop_id"],r["to_stop_id"]].append(r)
    links=[]
    for l,r,expected in zip(legs,legs[1:],candidate["connections"]):
        actual=connection(l,r,{FEED:stops},{FEED:rules})
        require(actual is not None and actual==expected,"transfer mismatch")
        a,b=stops[l["destination_stop_id"]],stops[r["origin_stop_id"]]
        links.append({"connection":actual,"from_stop":a,"to_stop":b,
            "directed_rules":[x for x in raw["transfers"] if x.get("from_stop_id") in {a["stop_id"],a.get("parent_station")}
                 and x.get("to_stop_id") in {b["stop_id"],b.get("parent_station")}]})
    return {"candidate":candidate,"captures":captures,"connections":links}


def review(raw,replay):
    by_day={d["service_date"]:d for d in raw["days"]}
    require(set(by_day)==DATES,"dates")
    results=[]; rejected=Counter()
    for base in BASES:
        for dest in TARGETS:
            options=[]
            for row in replay["rows"]:
                if (row["base_id"],row["destination_id"])!=(base,dest):
                    continue
                for lim,pair in row["paired"].items():
                    if pair is None:
                        continue
                    try:
                        a,b=pair["outbound"],pair["inbound"]
                        require(pair_samples([a],[b],int(lim)*60) is not None
                                and pair["stay_seconds"]==b["legs"][0]["departure_seconds"]-a["legs"][-1]["arrival_seconds"],"pair")
                        x,y=(review_direction(by_day[row["service_date"]],c) for c in (a,b))
                        options.append({"base_id":base,"destination_id":dest,"service_date":row["service_date"],
                            "stay_seconds":pair["stay_seconds"],"limit_minutes":int(lim),"outbound":x,"inbound":y})
                    except (ValueError,KeyError,TypeError) as exc:
                        rejected[str(exc)]+=1
            if options:
                results.append(min(options,key=lambda p:(max(p[r]["candidate"]["duration_seconds"] for r in ("outbound","inbound")),
                    sum(p[r]["candidate"]["duration_seconds"] for r in ("outbound","inbound")),-p["stay_seconds"],p["service_date"])))
    data={"schema_version":1,"scope":"village_documentary_review_pending_admission","source_artifact":ARTIFACT,
        "source_zip_sha256":ZIP_SHA,"source_sha256":SOURCE_SHA,"pairs":results,"rejections":dict(rejected),
        "admitted_count":0,"return_verified":False,"valid_for_2027":False,"independent_corroboration":False}
    data["payload_sha256"]=digest(data)
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    data=review(*read(a.input))
    a.output.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_VILLAGE_REVIEW",json.dumps({"pairs":[{k:r[k] for k in ("base_id","destination_id","service_date","limit_minutes")} for r in data["pairs"]],
        "rejections":data["rejections"],"payload_sha256":data["payload_sha256"]}),flush=True)


if __name__=="__main__":
    main()
