"""Review common dated SNCF/Fluo passenger rail services before candidate admission.

Uses the frozen weekly raw segment artifacts, not the independently selected
fastest/longest-stay journeys. All outputs remain research-only.
"""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04e_normal_week import BASES, DAYS, TARGETS, HUBS
from tools.base04e_rail_chain_replay import index_day, seconds
from tools.base04a_corridor_compose import connection, extend_hub_path

PINS = {
    "sncf": "339744386bb64bed12a7f404eba1689279a2b16d5b7c77450504cf5047c374b6",
    "fluo_integrated": "0d26c76766e6d22ec50be6d8e537f3690dc98e881c226c79127adac5763f5a02",
}
SOURCE_HASH = {
    "sncf": "50b70ee5805de35e9663cb5e238344431dd38a4710e9001d4c001293cf8b0635",
    "fluo_integrated": "5e645d9f3ffdca7fd68020a1676771c0087d10f35e04a1d6053a4adf53779a42",
}
# UIC, reviewed Fluo parent, station label, coordinate (weekly frozen inventory).
STATIONS = {
    "barr": ("87214247","ST:29286","Barr","48.403480","7.456713"),
    "benfeld": ("87214122","ST:142050","Benfeld","48.374069","7.583866"),
    "brumath": ("87212134","ST:8491","Brumath","48.733077","7.700421"),
    "rouffach": ("87182337","ST:137643","Rouffach","47.960188","7.312529"),
    "strasbourg": ("87212027","ST:144528","Strasbourg","48.585110","7.733882"),
    "selestat": ("87214056","ST:8637","Sélestat","48.259824","7.443157"),
    "colmar": ("87182014","ST:139982","Colmar","48.073527","7.347756"),
    "mulhouse": ("87182063","ST:61967","Mulhouse","47.742691","7.343160"),
    "obernai": ("87214288","ST:8591","Obernai","48.462190","7.488810"),
    "saverne": ("87212225","ST:28337","Saverne","48.744483","7.362055"),
    "haguenau": ("87213058","ST:8529","Haguenau","48.813486","7.782757"),
    "basel": ("85000109","ST:166742","Basel SBB","47.547400","7.589560"),
    "offenburg": ("80143099","ST:202280","Offenburg","48.476500","7.946800"),
    "paris_est": ("87113001","ST:179165","Paris Est","48.876742","2.358424"),
}
TERMINALS = {d:d for d in TARGETS if d!="paris"} | {"paris_est":"paris"}
WINDOWS = {"outbound":(21600,43200),"inbound":(54000,82800)}
MAX_SECONDS = 6*3600


def read(path, feed):
    if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[feed]:
        raise ValueError("Weekly artifact digest mismatch")
    with zipfile.ZipFile(path) as z:
        data = json.loads(z.read("raw.json"))
    if (data["feed"] != feed or data["sha256"] != SOURCE_HASH[feed]
        or data["promotion_count"] != 0 or data["valid_for_2027"] is not False
        or [d["service_date"] for d in data["days"]] != [d.isoformat() for d in DAYS]):
        raise ValueError("Unexpected weekly source")
    return data


def station_ok(feed, ident, raw, uic, *, stations=STATIONS):
    if ident not in stations:
        return False
    code, parent, label, lat, lon = stations[ident]
    prefix = ("StopPoint:OCETrain TER-","StopPoint:OCETGV INOUI-") if feed=="sncf" else (
        "SNCF:OCETrainTER","SNCF:OCETGVINOUI")
    return (code==uic and raw["stop_id"] in {p+code for p in prefix}
            and raw.get("parent_station")==("StopArea:OCE"+code if feed=="sncf" else parent)
            and raw["stop_name"]==label and raw.get("location_type") in ("0","",None)
            and all(abs(Decimal(raw[k])-Decimal(v)) <= Decimal("0.00001")
                    for k,v in (("stop_lat",lat),("stop_lon",lon))))


def clock_match(sa, sd, fa, fd):
    if not sa <= sd or not fa <= fd:
        return None
    if sa == fa:
        return "exact_arrival"
    if 0 < sd-sa <= 480 and fa == fd == sd:
        return "destination_dwell_clock"
    return None


def normalized_line(value, feed):
    prefix = "FR:Line::" if feed=="sncf" else "SNCF::"
    return value[len(prefix):].rstrip(":").lower() if value.startswith(prefix) else None


def grouped(sample, feed, *, stations=STATIONS):
    result = defaultdict(list)
    for k, matches in index_day(sample, "sncf" if feed=="sncf" else "fluo").items():
        for m in matches:
            if (not station_ok(feed,k[0],m["a"],k[2],stations=stations)
                or not station_ok(feed,k[1],m["b"],k[3],stations=stations)
                or m["a_time"].get("pickup_type") != "0"
                or m["b_time"].get("drop_off_type") != "0"
                or len(m["path"]) != len(set(m["path"]))
                or not normalized_line(m["route"],feed)):
                continue
            result[k[:-1]].append((k,m))
    return result


def common_legs(ds, df, *, stations=STATIONS):
    left, right = grouped(ds,"sncf",stations=stations), grouped(df,"fluo_integrated",stations=stations)
    result, diag = [], Counter()
    for k in sorted(left.keys() & right.keys()):
        if len(left[k])!=1 or len(right[k])!=1:
            diag["ambiguous"] += 1
            continue
        (sk,s),(fk,f) = left[k][0],right[k][0]
        kind = clock_match(sk[-1],seconds(s["b_time"]["departure_time"]),
                           fk[-1],seconds(f["b_time"]["departure_time"]))
        if not kind or normalized_line(s["route"],"sncf") != normalized_line(f["route"],"fluo_integrated") or s["path"]!=f["path"]:
            diag["clock_line_or_path_mismatch"] += 1
            continue
        refs={}
        for name, sample, obs in (("sncf",ds,s),("fluo_integrated",df,f)):
            refs[name] = dict(sample["segments"][obs["index"]]["legs"][0],
                              feed=name,origin_id=k[0],destination_id=k[1],
                              segment_index=obs["index"])
        result.append({"origin_id":k[0],"destination_id":k[1],"service":k[4],
            "departure_seconds":k[5],"arrival_seconds":max(sk[-1],fk[-1]),
            "arrival_agreement":kind,"reviewed_hub_path":s["path"],"sources":refs})
        diag[kind]+=1
    return result,diag


def transfer(left,right,stops,rules):
    if left["service"]==right["service"]:
        return None
    wait=right["departure_seconds"]-left["arrival_seconds"]
    if not 1200<=wait<=7200:
        return None
    matches={}
    for feed in PINS:
        a,b=left["sources"][feed],right["sources"][feed]
        if a["trip_id"]==b["trip_id"]:
            return None
        c=connection(a,b,stops,rules)
        if c is None or wait<c["minimum_seconds"]:
            return None
        matches[feed]=c
    return {"hub":left["destination_id"],"wait_seconds":wait,"sources":matches,
            "minimum_seconds":max(c["minimum_seconds"] for c in matches.values()),
            "operation_verified":False}


def endpoint_key(leg, which):
    return tuple(leg["sources"][f][which+"_stop_id"] for f in PINS)


def search(ds, df, *, stations=STATIONS, targets=TARGETS, terminals=TERMINALS, hubs=HUBS, max_legs=3, regional_limit=90):
    legs, diag = common_legs(ds,df,stations=stations)
    stops,rules={},{}
    for feed, sample in (("sncf",ds),("fluo_integrated",df)):
        stops[feed]={s["stop_id"]:s for s in sample["source_rows"]["stops"]}
        rules[feed]=defaultdict(list)
        for r in sample["source_rows"]["transfers"]:
            rules[feed][r.get("from_stop_id"),r.get("to_stop_id")].append(r)
    by_origin=defaultdict(list)
    for l in legs:
        by_origin[l["origin_id"]].append(l)
    index={}
    for key, rows in by_origin.items():
        rows.sort(key=lambda l:(l["departure_seconds"],l["arrival_seconds"],l["service"]))
        index[key]=([l["departure_seconds"] for l in rows],rows)
    day=ds["service_date"]
    best,extremes={},{}
    def walk(role,path,connections,visited):
        first,last=path[0],path[-1]
        elapsed=last["arrival_seconds"]-first["departure_seconds"]
        if elapsed>MAX_SECONDS:
            return
        base,target=(first["origin_id"],terminals.get(last["destination_id"])) if role=="outbound" else (
            last["destination_id"],terminals.get(first["origin_id"]))
        if base in BASES and target in targets:
            key=(base,target,role)
            row={"base_id":base,"destination_id":target,"direction":role,"service_date":day,
                "duration_seconds":elapsed,"legs":path,"connections":connections}
            score=(elapsed,len(path),first["departure_seconds"],tuple(l["service"] for l in path))
            if key not in best or score<best[key][0]:
                best[key]=(score,row)
            if elapsed <= (180 if target=="paris" else regional_limit)*60:
                ek=(*key,endpoint_key(first,"origin"),endpoint_key(last,"destination"))
                es=(last["arrival_seconds"] if role=="outbound" else -first["departure_seconds"],score)
                if ek not in extremes or es<extremes[ek][0]:
                    extremes[ek]=(es,row)
            diag["eligible_chains"]+=1
        hub=last["destination_id"]
        if len(path)==max_legs or hub not in hubs or hub not in index:
            return
        clocks, following=index[hub]
        for nxt in following[bisect_left(clocks,last["arrival_seconds"]+1200):
                             bisect_right(clocks,min(last["arrival_seconds"]+7200,first["departure_seconds"]+MAX_SECONDS))]:
            if nxt["service"] in {l["service"] for l in path}:
                continue
            extended=extend_hub_path(visited,nxt)
            if extended is None:
                continue
            c=transfer(last,nxt,stops,rules)
            if c is not None:
                walk(role,[*path,nxt],[*connections,c],extended)
    for role,(lo,hi) in WINDOWS.items():
        for origin in (BASES if role=="outbound" else terminals):
            for first in by_origin[origin]:
                if lo<=first["departure_seconds"]<hi:
                    visited=extend_hub_path((),first)
                    if visited is not None:
                        walk(role,[first],[],visited)
    pairs={}
    for (b,d,role,start,end),(_,a) in extremes.items():
        if role!="outbound":
            continue
        rev=extremes.get((b,d,"inbound",end,start))
        if rev is None:
            continue
        back=rev[1]
        stay=back["legs"][0]["departure_seconds"]-a["legs"][-1]["arrival_seconds"]
        if stay>=14400 and ((b,d) not in pairs or stay>pairs[b,d]["stay_seconds"]):
            pairs[b,d]={"stay_seconds":stay,"outbound":a,"inbound":back}
    rows=[]
    for b in BASES:
        for d in targets:
            rows.append({"base_id":b,"destination_id":d,"service_date":day,
                "directions":{r:best.get((b,d,r),(None,None))[1] for r in WINDOWS},
                "paired_sample":pairs.get((b,d))})
    return rows,dict(diag)


def replay(s,f):
    rows, diagnostics=[],[]
    for ds,df in zip(s["days"],f["days"]):
        if ds["service_date"]!=df["service_date"] or not all(
            d["calendar"]["date_covered"] and d["calendar"]["active_services"] and d["utc_offset_seconds"]==3600
            for d in (ds,df)):
            raise ValueError("Missing aligned date coverage")
        r,d=search(ds,df)
        rows.extend(r); diagnostics.append({"date":ds["service_date"],**d})
    return {"schema_version":1,"source_hashes":SOURCE_HASH,"artifact_hashes":PINS,
            "rows":rows,"diagnostics":diagnostics,"admitted_count":0,
            "independent_corroboration":False,"return_verified":False,"valid_for_autumn_2027":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sncf",required=True,type=Path)
    p.add_argument("--fluo",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    report=replay(read(a.sncf,"sncf"),read(a.fluo,"fluo_integrated"))
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    rows=report["rows"]
    print("BASE04E_WEEK_SERVICE_REVIEW",json.dumps({
        "diagnostics":report["diagnostics"],
        "by_base":{b:{"outbound_destinations":len({r["destination_id"] for r in rows if r["base_id"]==b and r["directions"]["outbound"]}),
            "inbound_destinations":len({r["destination_id"] for r in rows if r["base_id"]==b and r["directions"]["inbound"]}),
            "paired_days":sum(r["base_id"]==b and r["paired_sample"] is not None for r in rows),
            "paired_destinations":sorted({r["destination_id"] for r in rows if r["base_id"]==b and r["paired_sample"]}),
            "paris_stay_min":[None if not r["paired_sample"] else r["paired_sample"]["stay_seconds"]//60
                              for r in rows if r["base_id"]==b and r["destination_id"]=="paris"]}
            for b in BASES}}),flush=True)


if __name__=="__main__":
    main()
