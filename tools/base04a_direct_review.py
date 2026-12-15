"""Research-only DATA62-style review for exact same-operator direct trains.

Validate captures with the existing REC06 primitive. New base IDs are not
registered in REC06 yet; do not insert records into the official projection.
"""
import argparse
from collections import defaultdict
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import re
import zipfile

from rec06_data52_crossfeed import validate_capture
from tools.base04a_gtfs_replay import replay, LEDGER, SCOPE
from tools.data37_gtfs_candidates import minutes

# Reviewed exact UIC, Fluo parent, label and coordinates from both artifacts.
STATIONS = {
    "barr":("87214247","ST:29286","Barr","48.40348","7.456713"),
    "benfeld":("87214122","ST:142050","Benfeld","48.374069","7.583866"),
    "brumath":("87212134","ST:8491","Brumath","48.733077","7.700421"),
    "colmar":("87182014","ST:139982","Colmar","48.073527","7.347756"),
    "mulhouse":("87182063","ST:61967","Mulhouse","47.742691","7.34316"),
    "nancy":("87141002","ST:6374","Nancy","48.689857","6.174579"),
    "obernai":("87214288","ST:8591","Obernai","48.46219","7.48881"),
    "rouffach":("87182337","ST:137643","Rouffach","47.960188","7.312529"),
    "saverne":("87212225","ST:28337","Saverne","48.744483","7.362055"),
    "selestat":("87214056","ST:8637","Sélestat","48.259824","7.443157"),
    "strasbourg":("87212027","ST:144528","Strasbourg","48.58511","7.733882"),
}
FEED_NAMES=("sncf","fluo_integrated")
PREFIX={"sncf":"StopPoint:OCETrain TER-","fluo_integrated":"SNCF:OCETrainTER"}
PATTERN={"sncf":r"OCESN(\d+)F\d+_F:TER:FR:Line::.+",
         "fluo_integrated":r"SNCF:OCESN(\d+)F\d+:\d+"}


def station(feed,ident,raw):
    code,parent,label,lat,lon=STATIONS[ident]
    expected_parent="StopArea:OCE"+code if feed=="sncf" else parent
    if (raw["stop_id"]!=PREFIX[feed]+code or raw["parent_station"]!=expected_parent
        or raw["stop_name"]!=label or raw.get("location_type") not in ("0","",None)
        or Decimal(raw["stop_lat"])!=Decimal(lat) or Decimal(raw["stop_lon"])!=Decimal(lon)):
        raise ValueError("Station identity drift")
    return code


def service_number(feed,trip):
    match=re.fullmatch(PATTERN[feed],trip["trip_id"])
    if not match or ":CTE:" in trip["trip_id"]:
        return None
    number=str(int(match[1]))
    return number if number==trip.get("trip_headsign") else None


def clock(raw):
    value=minutes(raw)
    if value%60 or value>=86400:
        raise ValueError("Direct review requires minute-resolution same-day clocks")
    return f"{value//3600:02}:{value%3600//60:02}"


def extract(data,meta,run_id):
    feed=data["feed"]
    feed_spec={feed:(data["source_url"],data["sha256"],run_id,meta["artifact_id"])}
    by_key=defaultdict(list)
    for sample in data["days"]:
        day=date.fromisoformat(sample["service_date"])
        raw=sample["source_rows"]
        trips={r["trip_id"]:r for r in raw["trips"]}
        routes={r["route_id"]:r for r in raw["routes"]}
        stops={r["stop_id"]:r for r in raw["stops"]}
        times={(r["trip_id"],r["stop_id"],int(r["stop_sequence"])):r for r in raw["stop_times"]}
        for role,entry in sample["roles"].items():
            for idx,c in enumerate(entry["candidates"]):
                if len(c["legs"])!=1 or c["base_id"] not in STATIONS or c["destination_id"] not in STATIONS:
                    continue
                l=c["legs"][0]
                if l["route_type"]!="2" or not all(l[k].startswith(PREFIX[feed]) for k in ("origin_stop_id","destination_stop_id")):
                    continue
                t=trips[l["trip_id"]]; route=routes[t["route_id"]]
                number=service_number(feed,t)
                if number is None:
                    continue
                a,b=[times[l["trip_id"],l[k+"_stop_id"],l[k+"_stop_sequence"]] for k in ("origin","destination")]
                if a.get("pickup_type")!="0" or b.get("drop_off_type")!="0":
                    continue
                sa,sb=stops[a["stop_id"]],stops[b["stop_id"]]
                ca=station(feed,c["base_id"],sa); cb=station(feed,c["destination_id"],sb)
                sid=t["service_id"]
                cal=[r for r in raw["calendar"] if r["service_id"]==sid]
                if len(cal)>1:
                    raise ValueError("Ambiguous calendar")
                dates=[r for r in raw["calendar_dates"] if r["service_id"]==sid and r["date"]==day.strftime("%Y%m%d")]
                if cal:
                    start,end=cal[0]["start_date"],cal[0]["end_date"]
                    weekdays="".join(cal[0][k] for k in ("monday","tuesday","wednesday","thursday","friday","saturday","sunday"))
                else:
                    start=end=weekdays=None
                frequency=[r for r in raw["frequencies"] if r["trip_id"]==l["trip_id"]]
                capture=dict(feed=feed,service=number,trip_id=t["trip_id"],route_id=t["route_id"],
                    agency_id=route["agency_id"],route_type=route["route_type"],
                    calendar=(sid,start,end,weekdays,tuple((r["date"],r["exception_type"]) for r in dates)),
                    origin=(a["stop_id"],int(a["stop_sequence"]),clock(a["departure_time"]),a["pickup_type"],a["drop_off_type"]),
                    destination=(b["stop_id"],int(b["stop_sequence"]),clock(b["arrival_time"]),b["pickup_type"],b["drop_off_type"]),
                    frequency_templates=frequency,source_url=data["source_url"],feed_sha256=data["sha256"],
                    run_id=run_id,artifact_id=meta["artifact_id"],access_method="reviewed_gtfs_rows",
                    service_date=day.isoformat())
                validate_capture(capture,day,feeds=feed_spec,
                    stops={(feed,sa["stop_id"]):(sa["stop_name"],sa["parent_station"],c["base_id"]),
                           (feed,sb["stop_id"]):(sb["stop_name"],sb["parent_station"],c["destination_id"])})
                key=(day.isoformat(),role,c["base_id"],c["destination_id"],number,ca,cb,
                     l["departure_seconds"],l["arrival_seconds"])
                by_key[key].append({"candidate_index":idx,"capture":capture,"raw_trip":t,"raw_route":route,
                    "raw_stops":[sa,sb],"raw_stop_times":[a,b],"raw_calendar":cal,"raw_calendar_dates":dates,
                    "retrieved_at":data["retrieved_at"],"artifact_zip_sha256":meta["zip_sha256"],
                    "feed_relation":"operator" if feed=="sncf" else "same_operator_feed"})
    return by_key


def compare(left,right):
    results=[]
    for k in sorted(left.keys() & right.keys()):
        a,b=left[k],right[k]
        if len(a)!=1 or len(b)!=1:
            continue
        # The same train number and clock alone could match a changed route.
        route_a=a[0]["raw_route"]["route_id"]
        route_b=b[0]["raw_route"]["route_id"]
        if not route_a.startswith("FR:Line::") or not route_b.startswith("SNCF::") or route_a.removeprefix("FR:Line::")!=route_b.removeprefix("SNCF::"):
            continue
        day,role,origin,destination,number,_,_,dep,arr=k
        base,dest=(origin,destination) if role=="outbound" else (destination,origin)
        results.append(dict(base_id=base,destination_id=dest,direction=role,service_date=day,
            commercial_number=number,departure_seconds=dep,arrival_seconds=arr,duration_seconds=arr-dep,
            agreement_kind="exact_dated_service",concordance="same_duration_shared_operator_feed",
            status="capture_validated_pending_explicit_REC06_registration",observations=[a[0],b[0]],
            independent_corroboration=False,qualified=False,return_verified=False,valid_for_2027=False))
    return results


def validate_registry(report,registry):
    from rec06_data62_direct import exact_equal
    if (registry["schema_version"]!=1 or registry["scope"]!="isolated_candidate_evidence_only"
        or registry["source_artifact_id"]!=16828649218
        or registry["source_zip_sha256"]!="03cd8a9260e744332fbbeb6157eaabf7d6d1538c61cbb8bd37baad0e68b56921"
        or registry["capture_validator"]!="rec06_data52_crossfeed.validate_capture"
        or registry["concordance"]!="same_duration_shared_operator_feed"
        or registry["independent_corroboration"] is not False
        or registry["official_admission_count"]!=0 or registry["promotion_count"]!=0
        or report["qualified_count"]!=0 or report["promotion_count"]!=0):
        raise ValueError("Invalid isolated registry contract")
    expected=[]
    for idx,entry in enumerate(report["observations"]):
        if (entry["agreement_kind"]!="exact_dated_service"
            or entry["concordance"]!="same_duration_shared_operator_feed"
            or entry["independent_corroboration"] is not False or entry["qualified"] is not False
            or entry["valid_for_2027"] is not False or entry["return_verified"] is not False):
            raise ValueError("Unexpected direct sample admission")
        key_fields=("base_id","destination_id","direction","service_date","commercial_number",
                    "departure_seconds","arrival_seconds","duration_seconds")
        expected.append(dict(id=f"base04a-direct-{idx+1:02d}",source_observation_index=idx,
             **{k:entry[k] for k in key_fields},quality="exact_dated_service_capture_reviewed",
             official_admission=False,valid_for_2027=False,return_verified=False))
    if not exact_equal(registry["records"],expected):
        raise ValueError("Isolated direct registry differs from replay")
    return len(expected)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sncf",type=Path,required=True)
    p.add_argument("--fluo",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--registry",type=Path)
    args=p.parse_args()
    ledger=json.loads(LEDGER.read_text(encoding="utf-8"))
    scope=json.loads(SCOPE.read_text(encoding="utf-8"))
    inventories={}
    for meta in ledger["sources"]:
        feed=meta["feed"]
        path=args.sncf if feed=="sncf" else args.fluo
        replay(path,meta,scope,ledger["service_dates"])
        with zipfile.ZipFile(path) as z:
            data=json.loads(z.read(z.namelist()[0]))
        inventories[feed]=extract(data,meta,49425820228)
    rows=compare(inventories["sncf"],inventories["fluo_integrated"])
    relations=sorted({(r["base_id"],r["destination_id"],r["direction"]) for r in rows})
    report={"schema_version":1,"observations":rows,"relations":relations,
        "qualification":"Existing REC06 capture primitive passed; explicit registration and base scope review still required.",
        "qualified_count":0,"promotion_count":0,"valid_for_2027":False,"return_verified":False}
    if args.registry:
        count=validate_registry(report,json.loads(args.registry.read_text(encoding="utf-8")))
        print("BASE04A_DIRECT_REGISTRY",json.dumps({"reviewed_samples":count,"official_admission_count":0}),flush=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04A_DIRECT_REVIEW",json.dumps({"observations":len(rows),"relations":len(relations),
         "by_relation":relations}),flush=True)


if __name__=="__main__":
    main()
