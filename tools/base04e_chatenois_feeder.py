"""Audit Châtenois P811 and its two-way interchange using frozen weekly GTFS.
Research only: no reversal of a published directed transfer, no REC06 admission.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path
import zipfile
from tools.base04a_corridor_compose import connection

RAW_SHA="0d26c76766e6d22ec50be6d8e537f3690dc98e881c226c79127adac5763f5a02"
PAIRS_SHA="4c7426154c62ed56f597df67330712be9a76edf1c2451b3aff622d9196c9c12b"
FEED="fluo_integrated"
STOPS={
    "SNCF:OCECarTER87640441":("Châtenois Gare","ST:198851","48.276073","7.402036"),
    "SNCF:OCECarTER87640458":("Châtenois Val-de-Villé Gare","ST:28687","48.282952","7.381939"),
    "SNCF:OCECarTER87214056":("Sélestat","ST:8637","48.259824","7.443157"),
}
TERMINAL="SNCF:OCECarTER87214056"
DAYS=[f"2027-01-{d}" for d in range(11,18)]


def require(ok):
    if not ok:
        raise ValueError("Invalid Châtenois feeder evidence")


def read(path,sha,entry):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==sha)
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read(entry))


def seconds(clock):
    h,m,s=map(int,clock.split(":"))
    require(0<=h<24 and 0<=m<60 and 0<=s<60)
    return h*3600+m*60+s


def active(raw,day,sid):
    stamp=day.replace("-","")
    weekday=date.fromisoformat(day).strftime("%A").lower()
    cal=[r for r in raw["calendar"] if r["service_id"]==sid]
    exc=[r["exception_type"] for r in raw["calendar_dates"] if r["service_id"]==sid and r["date"]==stamp]
    require(len(cal)<=1 and len(exc)<=1 and all(x in ("1","2") for x in exc))
    return exc==["1"] if exc else bool(cal and cal[0]["start_date"]<=stamp<=cal[0]["end_date"] and cal[0][weekday]=="1")


def audit_day(sample,selected):
    day=sample["service_date"]; raw=sample["source_rows"]
    require(sample["calendar"]["date_covered"] and sample["calendar"]["active_services"] and sample["utc_offset_seconds"]==3600)
    stops={r["stop_id"]:r for r in raw["stops"]}
    trips={r["trip_id"]:r for r in raw["trips"]}
    routes={r["route_id"]:r for r in raw["routes"]}
    times={(r["trip_id"],r["stop_id"],int(r["stop_sequence"])):r for r in raw["stop_times"]}
    freq={r["trip_id"] for r in raw["frequencies"]}
    rules=defaultdict(list)
    for r in raw["transfers"]:
        rules[r["from_stop_id"],r["to_stop_id"]].append(r)
    segments={}
    for i,s in enumerate(sample["segments"]):
        l=s["legs"][0]
        key=(l["trip_id"],l["origin_stop_id"],l["destination_stop_id"],l["origin_stop_sequence"],l["destination_stop_sequence"])
        require(key not in segments)
        segments[key]=(i,s)
    def verify(l):
        key=(l["trip_id"],l["origin_stop_id"],l["destination_stop_id"],l["origin_stop_sequence"],l["destination_stop_sequence"])
        i,seg=segments[key]; r=seg["legs"][0]; t=trips[r["trip_id"]]; route=routes[t["route_id"]]
        require(all(l[k]==v for k,v in r.items()) and t["route_id"]==r["route_id"]
                and t["service_id"]==r["service_id"] and route["route_type"]==r["route_type"]
                and t["trip_id"] not in freq and active(raw,day,t["service_id"]))
        a,b=[times[t["trip_id"],r[x+"_stop_id"],r[x+"_stop_sequence"]] for x in ("origin","destination")]
        require(a["pickup_type"]=="0" and b["drop_off_type"]=="0" and int(a["stop_sequence"])<int(b["stop_sequence"])
                and seconds(a["departure_time"])==r["departure_seconds"]<r["arrival_seconds"]==seconds(b["arrival_time"]))
        if "chatenois" in (seg["base_id"],seg["destination_id"]):
            require(route["route_type"]=="3" and route["route_short_name"]==r["route_short_name"]=="P811"
                    and {seg["base_id"],seg["destination_id"]}=={"chatenois","selestat"})
            for sid in (r["origin_stop_id"],r["destination_stop_id"]):
                s=stops[sid];require(tuple(s[k] for k in ("stop_name","parent_station","stop_lat","stop_lon"))==STOPS[sid])
        return i
    feeder=[]
    for _,s in segments.values():
        if "chatenois" in (s["base_id"],s["destination_id"]):
            l=s["legs"][0];verify(l);feeder.append(l)
    details={}
    for sid in sorted(set(STOPS)-{TERMINAL}):
        a=[l for l in feeder if l["origin_stop_id"]==sid]
        b=[l for l in feeder if l["destination_stop_id"]==sid]
        require(a and b)
        details[sid[-8:]]={"out":len(a),"in":len(b),"first_out_min":min(l["departure_seconds"] for l in a)//60,
            "last_in_min":max(l["departure_seconds"] for l in b)//60,
            "min_out_min":min(l["arrival_seconds"]-l["departure_seconds"] for l in a)//60,
            "max_out_min":max(l["arrival_seconds"]-l["departure_seconds"] for l in a)//60}
    records=[]
    for row in selected:
        p=row["paired_sample"]; a,b=p["outbound"],p["inbound"]
        require(a["service_date"]==b["service_date"]==day
                and a["legs"][0]["origin_stop_id"]==b["legs"][-1]["destination_stop_id"]
                and a["legs"][-1]["destination_stop_id"]==b["legs"][0]["origin_stop_id"]
                and p["stay_seconds"]==b["legs"][0]["departure_seconds"]-a["legs"][-1]["arrival_seconds"]>=14400)
        evidence={}
        for role,c in (("outbound",a),("inbound",b)):
            require(c["duration_seconds"]==c["legs"][-1]["arrival_seconds"]-c["legs"][0]["departure_seconds"]<=5400)
            indices=[verify(l) for l in c["legs"]]; contexts=[]
            require(len(c["connections"])==len(c["legs"])-1)
            for l,r,k in zip(c["legs"],c["legs"][1:],c["connections"]):
                actual=connection(l,r,{FEED:stops},{FEED:rules});require(actual is not None and actual==k)
                sa,sb=stops[k["from_stop_id"]],stops[k["to_stop_id"]]
                scope={(x,y) for x in (sa["stop_id"],sa["parent_station"]) for y in (sb["stop_id"],sb["parent_station"])}
                contexts.append({"connection":k,"directed_rules":[v for q in sorted(scope) for v in rules.get(q,[])],
                                 "from_stop":sa,"to_stop":sb})
            evidence[role]={"segment_indices":indices,"connections":contexts,"duration_seconds":c["duration_seconds"]}
        records.append({"destination_id":row["destination_id"],"service_date":day,"stay_seconds":p["stay_seconds"],
                        "directions":evidence})
    return {"date":day,"stops":details,"unique_out":len({l["trip_id"] for l in feeder if l["destination_stop_id"]==TERMINAL}),
            "unique_in":len({l["trip_id"] for l in feeder if l["origin_stop_id"]==TERMINAL})},records


def audit(raw,pairs):
    require(raw["feed"]==pairs["feed"]==FEED and raw["sha256"]==pairs["source_sha256"]
            and raw["promotion_count"]==pairs["admitted_count"]==0
            and [d["service_date"] for d in raw["days"]]==DAYS)
    rows,records=[],[]
    for sample in raw["days"]:
        selected=[r for r in pairs["rows"] if r["base_id"]=="chatenois" and r["service_date"]==sample["service_date"] and r["paired_sample"]]
        day,rr=audit_day(sample,selected);rows.append(day);records.extend(rr)
    return {"schema_version":1,"source_zip_sha256":RAW_SHA,"pairs_zip_sha256":PAIRS_SHA,"rows":rows,
            "paired_records":records,"admitted_count":0,"return_verified":False,"valid_for_2027":False,
            "independent_corroboration":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("raw","pairs","output"):
        p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    result=audit(read(a.raw,RAW_SHA,"raw.json"),read(a.pairs,PAIRS_SHA,"pairs.json"))
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04E_CHATENOIS",json.dumps({"rows":result["rows"],
        "paired":dict(Counter(r["destination_id"] for r in result["paired_records"])),
        "connections":dict(Counter(c["connection"]["status"] for r in result["paired_records"]
            for d in r["directions"].values() for c in d["connections"]))},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
