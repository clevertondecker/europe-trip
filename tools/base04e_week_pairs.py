"""BASE04E: search compatible outings from already captured weekly segments.

Keep earliest arrival for each outbound terminal pair and latest departure
for each reverse terminal pair, only within the duration cap. These extrema
maximize stay for fixed terminals, unlike selecting the fastest itinerary.
Bounded to three legs and published segment scope; still research only.
"""
import argparse
from bisect import bisect_left, bisect_right
from collections import defaultdict, Counter
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04e_normal_week import BASES, DAYS, TARGETS, HUBS, pair_samples
from tools.base04a_corridor_compose import connection, effective_rail, extend_hub_path

MAX_DURATION = 180*60
LIMITS = {d: (180 if d == "paris" else 90)*60 for d in TARGETS}
WINDOWS = {"outbound": (6*3600,12*3600), "inbound": (15*3600,23*3600)}
TERMINALS = {d: d for d in TARGETS if d != "paris"} | {"paris_est": "paris"}


def keep_extreme(store, row):
    x, y = row["legs"][0], row["legs"][-1]
    role = row["direction"]
    k = (row["base_id"], row["destination_id"], role, x["origin_stop_id"],
         y["destination_stop_id"], row["rail_only"])
    score = ((y["arrival_seconds"] if role=="outbound" else -x["departure_seconds"]),
             row["duration_seconds"], len(row["legs"]))
    if k not in store or score < store[k][0]:
        store[k] = (score,row)


def search_day(report, sample):
    feed = report["feed"]
    day = sample["service_date"]
    covered = bool(sample["calendar"]["date_covered"] and sample["calendar"]["active_services"])
    if not covered or not sample["segments"]:
        return {}, {}, covered
    if sample["utc_offset_seconds"] != 3600:
        raise ValueError("Unexpected UTC offset")
    raw = sample["source_rows"]
    stops = {feed: {r["stop_id"]:r for r in raw["stops"]}}
    rules = {feed: defaultdict(list)}
    for r in raw["transfers"]:
        rules[feed][r.get("from_stop_id"),r.get("to_stop_id")].append(r)
    identities = {r["stop_id"]:r["identity"] for r in report["endpoint_inventory"]}
    by_origin = defaultdict(list)
    for s in sample["segments"]:
        a,b = s["base_id"],s["destination_id"]
        l = dict(s["legs"][0], feed=feed, origin_id=a, destination_id=b)
        if (a==b or identities.get(l["origin_stop_id"])!=a
            or identities.get(l["destination_stop_id"])!=b
            or l["origin_stop_id"] not in stops[feed]
            or l["destination_stop_id"] not in stops[feed]
            or not 0<=l["departure_seconds"]<l["arrival_seconds"]<86400):
            raise ValueError("Invalid captured leg")
        by_origin[a].append(l)
    index = {}
    for a, legs in by_origin.items():
        legs.sort(key=lambda l:(l["departure_seconds"],l["arrival_seconds"],l["trip_id"]))
        index[a] = ([l["departure_seconds"] for l in legs],legs)
    extremes, diagnostics = {}, Counter()

    def walk(role, legs, conns, visited):
        first, last = legs[0], legs[-1]
        duration = last["arrival_seconds"] - first["departure_seconds"]
        if duration > MAX_DURATION:
            return
        origin, dest = first["origin_id"],last["destination_id"]
        base, target = ((origin,TERMINALS.get(dest)) if role=="outbound"
                        else (dest,TERMINALS.get(origin)))
        if base in BASES and target in LIMITS and duration <= LIMITS[target]:
            row = {"base_id":base,"destination_id":target,"direction":role,
                   "service_date":day,"duration_seconds":duration,"legs":legs,
                   "connections":conns,"rail_only":all(effective_rail(l) for l in legs)}
            keep_extreme(extremes,row)
            diagnostics["eligible_chains"] += 1
        if len(legs)==3 or dest not in HUBS or dest not in index:
            return
        clocks, following = index[dest]
        lo = bisect_left(clocks,last["arrival_seconds"]+1200)
        hi = bisect_right(clocks,first["departure_seconds"]+MAX_DURATION)
        for nxt in following[lo:hi]:
            if nxt["arrival_seconds"]-first["departure_seconds"] > MAX_DURATION:
                continue
            if any(l["trip_id"]==nxt["trip_id"] for l in legs):
                continue
            path = extend_hub_path(visited,nxt)
            if path is None:
                continue
            c = connection(last,nxt,stops,rules)
            if c is None:
                continue
            diagnostics["expansions"] += 1
            walk(role,[*legs,nxt],[*conns,c],path)

    for role,(lo,hi) in WINDOWS.items():
        origins = BASES if role=="outbound" else TERMINALS
        for origin in sorted(origins):
            for first in by_origin.get(origin,()):
                if not lo<=first["departure_seconds"]<hi:
                    continue
                visited = extend_hub_path((),first)
                if visited is not None:
                    walk(role,[first],[],visited)
    return extremes, dict(diagnostics), covered


def replay(report):
    if (report["feed"] not in ("sncf","fluo_integrated")
        or [d["service_date"] for d in report["days"]]!=[d.isoformat() for d in DAYS]
        or report["promotion_count"]!=0):
        raise ValueError("Unexpected weekly source")
    records=[]
    for day in report["days"]:
        extremes, diag, covered = search_day(report,day)
        for b in BASES:
            for d in TARGETS:
                pool=[row for _,row in extremes.values()
                      if row["base_id"]==b and row["destination_id"]==d]
                a=[r for r in pool if r["direction"]=="outbound"]
                z=[r for r in pool if r["direction"]=="inbound"]
                pair=pair_samples(a,z,LIMITS[d])
                records.append({"base_id":b,"destination_id":d,"service_date":day["service_date"],
                    "calendar_covered":covered,"outbound_terminal_options":len(a),
                    "inbound_terminal_options":len(z),
                    "paired_sample":None if pair is None else {"stay_seconds":pair[0],
                        "outbound":pair[1],"inbound":pair[2]}})
        print("BASE04E_PAIR_DAY",json.dumps({"feed":report["feed"],"date":day["service_date"],
              "extrema":len(extremes),"diagnostics":diag}),flush=True)
    return {"schema_version":1,"feed":report["feed"],"source_sha256":report["sha256"],
            "rows":records,"admitted_count":0,"valid_for_2027":False,"return_verified":False,
            "limitations":["All chains within captured edges, up to three legs and selected windows.",
                "Same feed, exact reverse endpoints; transfer hypotheses, not guarantees.",
                "Only samples within the screening duration cap; not a frequency or full-network search."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--sha256",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if hashlib.sha256(a.archive.read_bytes()).hexdigest()!=a.sha256:
        raise ValueError("Unexpected weekly artifact digest")
    with zipfile.ZipFile(a.archive) as z:
        report=json.loads(z.read("raw.json"))
    result=replay(report)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    paris=[r for r in result["rows"] if r["destination_id"]=="paris"]
    print("BASE04E_PAIR_RESULT",json.dumps({"feed":result["feed"],
        "regional_pairs":sum(r["paired_sample"] is not None for r in result["rows"] if r["destination_id"]!="paris"),
        "paris":[{"base":r["base_id"],"date":r["service_date"],
            "stay_minutes":None if r["paired_sample"] is None else r["paired_sample"]["stay_seconds"]//60}
            for r in paris]}),flush=True)


if __name__=="__main__":
    main()
