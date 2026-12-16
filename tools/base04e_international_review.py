"""Source-row review of international paired samples; no production admission."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04e_admission_triage import PINS as REPLAY_PINS, read as read_replay, check_pair
from tools.base04e_german_replay import read as read_german, edition_parent_check, PINS as GERMAN_PINS
from tools.base04e_german_weekend_replay import read as read_weekend
from tools.base04e_swiss_replay import read_swiss
from tools.base04e_expanded_service_review import read as read_french, STATION_SET
from tools.base04e_week_service_review import station_ok
from tools.base04e_chatenois_feeder import active, seconds, STOPS as P811_STOPS
from tools.base04e_chatenois_registry import capture
from tools.base04e_village_review import segment_key
from tools.base04a_corridor_compose import connection, effective_rail, extend_hub_path, parent_identity
from tools.base04a_corridor_scan import station_inventory, DESTINATION_PROXIES
from tools.base04e_week_registry import digest

DELTA_ID=17034748171
DELTA_SHA="f7ebd8bc54b5bd649e2f59a54bd3f7545b7db907197a388af9392c6b9986bbe6"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pending(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==DELTA_SHA,"delta digest")
    with zipfile.ZipFile(path) as z:
        d=json.loads(z.read("rec10-delta.json"))
    require(d["priority"]["destinations"]==30 and d["priority"]["existing_subset_parity"] is True,"delta scope")
    return {(b,d) for b,r in d["priority"]["rows"].items() for d in r["remaining_unassessed_ids"]}


def day_context(reports,day):
    samples={f:next(x for x in r["days"] if x["service_date"]==day) for f,r in reports.items()}
    require(all(s["calendar"]["date_covered"] and s["calendar"]["active_services"] for s in samples.values()),"calendar")
    stops={f:{r["stop_id"]:r for r in s["source_rows"]["stops"]} for f,s in samples.items()}
    rules={f:defaultdict(list) for f in samples}
    indices={}
    inventories={}
    for f,s in samples.items():
        require(s["utc_offset_seconds"]==3600,"offset")
        for r in s["source_rows"]["transfers"]:
            rules[f][r.get("from_stop_id"),r.get("to_stop_id")].append(r)
        indices[f]={segment_key(x["legs"][0]):i for i,x in enumerate(s["segments"])}
        inventories[f]={x["stop_id"]:x["identity"] for x in reports[f]["endpoint_inventory"]}
    parent=edition_parent_check(reports,day) if set(GERMAN_PINS)<=set(reports) else parent_identity
    return samples,stops,rules,indices,inventories,parent


# Explicit bindings observed in the immutable international review artifacts.
# These are endpoint-only extensions, not substitutions between stations.
ICE_STRASBOURG = {
    "sncf": ("StopPoint:OCEICE-87212027", "StopArea:OCE87212027"),
    "fluo_integrated": ("SNCF:OCEICE87212027", "ST:144528"),
}
SWISS_ENDPOINTS = {
    "thun": ("Parentch:1:sloid:7100","8507100","Thun",{
        "ch:1:sloid:7100:2:2":("46.75419299","7.63022714","2"),
        "ch:1:sloid:7100:3:4":("46.75421761","7.62988578","4"),
    }),
    "interlaken": ("Parentch:1:sloid:7493","8507493","Interlaken West",{
        "ch:1:sloid:7493:0:470772":("46.68262879","7.85146423","1"),
    }),
}


def endpoint(f,ident,stop,leg,parent,inventory):
    sid=stop["stop_id"]
    if inventory.get(sid)!=ident:
        return False
    if not effective_rail(leg):
        return (f=="fluo_integrated" and leg.get("route_short_name")=="P811"
            and leg["route_type"]=="3" and {leg["origin_id"],leg["destination_id"]}=={"chatenois","selestat"}
            and sid in P811_STOPS and tuple(stop[k] for k in ("stop_name","parent_station","stop_lat","stop_lon"))==P811_STOPS[sid]
            and (ident=="selestat")== (sid=="SNCF:OCECarTER87214056"))
    if f in ICE_STRASBOURG and ident=="strasbourg" and sid==ICE_STRASBOURG[f][0]:
        return (stop.get("parent_station")==ICE_STRASBOURG[f][1]
                and stop.get("stop_name")=="Strasbourg" and stop.get("location_type")=="0"
                and abs(float(stop["stop_lat"])-48.58511)<0.00001
                and abs(float(stop["stop_lon"])-7.733882)<0.00001)
    if f=="swiss" and ident in SWISS_ENDPOINTS:
        pid,didok,name,platforms=SWISS_ENDPOINTS[ident]
        return (stop.get("parent_station")==pid and stop.get("didok")==didok
                and stop.get("stop_name")==name and stop.get("location_type") in ("","0",None)
                and sid in platforms and tuple(stop.get(k) for k in ("stop_lat","stop_lon","platform_code"))==platforms[sid])
    if f in ("sncf","fluo_integrated") and ident in STATION_SET:
        return station_ok(f,ident,stop,STATION_SET[ident][0],stations=STATION_SET)
    return parent(f,ident,stop)


def regular_stop_time(row, field):
    # GTFS Schedule reference: omitted/empty or 0 = regular scheduled service.
    # Preserve raw fields; reject prohibited/on-demand service and flexible windows.
    return (row.get(field, "") in ("", "0")
            and not row.get("start_pickup_drop_off_window")
            and not row.get("end_pickup_drop_off_window"))


def review_direction(c,context):
    samples,stops,rules,indices,inventories,parent=context
    day=c["service_date"]; legs=c["legs"]
    require(1<=len(legs)<=4 and len(c["connections"])==len(legs)-1,"chain size")
    require(c["promoted"] is False and c["return_verified"] is False and c["valid_for_2027"] is False,"promotion")
    captures=[]; visited=()
    for l in legs:
        f=l["feed"]; s=samples[f]; raw=s["source_rows"]
        i=indices[f].get(segment_key(l))
        require(i is not None,"segment missing")
        seg=s["segments"][i]
        # Capture helper is feed-agnostic apart from its original Fluo tag.
        cap=capture(s,i)
        cap["leg"]["feed"]=f
        require(all(l[k]==v for k,v in cap["leg"].items()),"segment mismatch")
        t,r=cap["trip"],cap["route"]; a,b=cap["stop_times"]; sa,sb=cap["stops"]
        require(t["trip_id"]==l["trip_id"]==a["trip_id"]==b["trip_id"]
                and t["route_id"]==l["route_id"]==r["route_id"]
                and t["service_id"]==l["service_id"] and r["route_type"]==l["route_type"]
                and not cap["frequencies"] and active(raw,day,t["service_id"]),"trip/calendar")
        require(regular_stop_time(a,"pickup_type") and regular_stop_time(b,"drop_off_type")
                and int(a["stop_sequence"])<int(b["stop_sequence"])
                and seconds(a["departure_time"])==l["departure_seconds"]<l["arrival_seconds"]==seconds(b["arrival_time"]),"clock/pickup: "+json.dumps({"feed":f,"pickup":a.get("pickup_type"),"dropoff":b.get("drop_off_type"),"departure":a.get("departure_time"),"arrival":b.get("arrival_time"),"segment_clocks":[l["departure_seconds"],l["arrival_seconds"]]},sort_keys=True))
        for side,stop,st in (("origin",sa,a),("destination",sb,b)):
            require(stop["stop_id"]==st["stop_id"]==l[side+"_stop_id"]
                    and stop["stop_name"]==l[side+"_stop"]
                    and int(st["stop_sequence"])==l[side+"_stop_sequence"]
                    and endpoint(f,l[side+"_id"],stop,l,parent,inventories[f]),
                    "endpoint binding: "+json.dumps({"feed":f,"identity":l[side+"_id"],"stop":stop,"parent":stops[f].get(stop.get("parent_station"))},ensure_ascii=False,sort_keys=True))
            pid=stop.get("parent_station")
            if pid and pid in stops[f]:
                cap.setdefault("parents",{})[side]=stops[f][pid]
        visited=extend_hub_path(visited,l)
        require(visited is not None,"revisit")
        captures.append(cap)
    require(len({(l["feed"],l["trip_id"]) for l in legs})==len(legs),"repeated trip")
    target=DESTINATION_PROXIES.get(legs[-1]["destination_id"],legs[-1]["destination_id"])
    origin=DESTINATION_PROXIES.get(legs[0]["origin_id"],legs[0]["origin_id"])
    require((origin,target)==((c["base_id"],c["destination_id"]) if c["direction"]=="outbound"
            else (c["destination_id"],c["base_id"])),"direction")
    start,end=legs[0]["departure_seconds"],legs[-1]["arrival_seconds"]
    lo,hi=(21600,43200) if c["direction"]=="outbound" else (54000,82800)
    require(lo<=start<hi and start<end<86400 and end-start==c["duration_seconds"],"elapsed")
    links=[]
    for a,b,expected in zip(legs,legs[1:],c["connections"]):
        actual=connection(a,b,stops,rules,parent_check=parent)
        require(actual is not None and actual==expected,"transfer")
        f,g=a["feed"],b["feed"]
        sa,sb=stops[f][a["destination_stop_id"]],stops[g][b["origin_stop_id"]]
        directed={}
        for feed in {f,g}:
            ss=[sa,sb] if f==g else [sa] if feed==f else [sb]
            ids={v for s in ss for v in (s["stop_id"],s.get("parent_station")) if v}
            directed[feed]=[r for (x,y),rs in rules[feed].items() if x in ids and y in ids for r in rs]
        links.append({"connection":actual,"from_stop":sa,"to_stop":sb,"directed_rules":directed})
    return {"candidate":c,"captures":captures,"connections":links}


def review(key,reports,replay,remaining):
    selected=defaultdict(list); rejected=Counter(); contexts={}
    for row in replay["rows"]:
        b,d,t=(row[k] for k in ("base_id","destination_id","service_date"))
        if (b,d) not in remaining:
            continue
        for limit in (180,240):
            p=row["paired_"+str(limit)]
            if p is None:
                continue
            try:
                check_pair(row,p,limit)
                if t not in contexts:
                    contexts[t]=day_context(reports,t)
                a,z=(review_direction(p[r],contexts[t]) for r in ("outbound","inbound"))
                selected[b,d].append({"base_id":b,"destination_id":d,"service_date":t,
                    "limit_minutes":limit,"stay_seconds":p["stay_seconds"],"outbound":a,"inbound":z})
            except (ValueError,KeyError,TypeError) as e:
                rejected[str(e)]+=1
    pairs=[min(v,key=lambda p:(max(p[r]["candidate"]["duration_seconds"] for r in ("outbound","inbound")),
        sum(p[r]["candidate"]["duration_seconds"] for r in ("outbound","inbound")),-p["stay_seconds"],p["service_date"]))
        for _,v in sorted(selected.items())]
    data={"schema_version":1,"scope":"international_documentary_review_pending_admission","replay_key":key,
        "replay_artifact":REPLAY_PINS[key][0],"source_hashes":{f:r["sha256"] for f,r in reports.items()},
        "pairs":pairs,"rejections":dict(rejected),"admitted_count":0,"return_verified":False,
        "valid_for_2027":False,"independent_corroboration":False}
    data["payload_sha256"]=digest(data)
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key",required=True)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(); key=a.key; directory=a.inputs
    feed="sncf" if key.endswith("sncf") else "fluo_integrated"
    if "weekend" in key:
        reports={f:read_weekend(directory/(f+".zip"),f) for f in (feed,*GERMAN_PINS)}
    else:
        reports={feed:read_french(directory/(feed+".zip"),feed)}
        if key.startswith("german"):
            reports.update({f:read_german(directory/(f+".zip"),f) for f in GERMAN_PINS})
        else:
            reports["swiss"]=read_swiss(directory/"swiss.zip")
    data=review(key,reports,read_replay(directory,key),pending(directory/"delta.zip"))
    a.output.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_INTERNATIONAL_REVIEW",json.dumps({"key":key,"pairs":[{k:r[k] for k in ("base_id","destination_id","service_date","limit_minutes")} for r in data["pairs"]],
        "rejections":data["rejections"],"payload_sha256":data["payload_sha256"]}),flush=True)


if __name__=="__main__":
    main()
