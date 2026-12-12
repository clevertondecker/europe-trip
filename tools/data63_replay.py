"""Offline verification of DATA63 original retained GTFS rows."""
import argparse
import json
from pathlib import Path
from rec06_data63_gtfs import _RAW, CHAINS
from tools.data61a_replay_artifacts import read_artifact, verify_capture, require
from tools.data56_verify_artifacts import applicable

ROOT=Path(__file__).resolve().parents[1]

def replay(directory):
    manifest=json.loads((ROOT/"docs/audits/data63_initial_manifest.json").read_text(encoding="utf-8"))
    data={}
    for e in manifest["extracts"]:
        feed=e["feed"]
        require(feed not in data,"Duplicate feed")
        d=read_artifact(directory,e["artifact_id"],e["zip_sha256"])
        require(d["feed"]==feed.removesuffix("_supp") and d["source_url"]==e["source_url"] and d["sha256"]==e["feed_sha256"],"Feed identity")
        require(sum(len(v["candidates"]) for v in d.get("roles",{}).values())==e["candidates"]
                and len(d["segments"])==e["segments"],"Collection counts")
        data[feed]=d
    for f,(source,digest,run,artifact,checksum) in _RAW["feeds"].items():
        e=next(x for x in manifest["extracts"] if x["feed"]==f)
        require((source,digest,run,artifact,checksum)==(e["source_url"],e["feed_sha256"],e["run_id"],e["artifact_id"],e["zip_sha256"]),"Registry provenance")
    stops={}
    for f,sid,name,parent,place,lat,lon in _RAW["stops"]:
        s=next(x for x in data[f]["source_rows"]["stops"] if x["stop_id"]==sid)
        require((s["stop_name"],s.get("parent_station") or "",float(s["stop_lat"]),float(s["stop_lon"]))==(name,parent,lat,lon),"Station raw row")
        stops[f,sid]=(parent,place)
    for cid,(f,service,trip,route,agency,kind,cal,a,b) in _RAW["captures"].items():
        verify_capture(data[f],trip,route,agency,kind,cal,a,b)
        require("OCECar" not in a[0] and "OCECar" not in b[0] and ":CTE:" not in trip, "Coach or replacement bus cannot be rail")
        r=next(x for x in data[f]["source_rows"]["routes"] if x["route_id"]==route)
        t=next(x for x in data[f]["source_rows"]["trips"] if x["trip_id"]==trip)
        require(service==(t["trip_headsign"] if f=="sncf" else f"{r['route_short_name']} (GTFS {trip})"),"Service label")
    for ids in CHAINS.values():
        for lid,rid in zip(ids,ids[1:]):
            l,r=_RAW["captures"][lid],_RAW["captures"][rid]
            f,s=l[0],l[8][0]
            g,t=r[0],r[7][0]
            for network,stop in {(f,s),(g,t)}:
                parent,_=stops[network,stop]
                rules=data[network]["source_rows"]["transfers"]
                if f==g:
                    relevant=[x for x in rules if applicable(x,l,r,stop,parent)]
                else:
                    # Conservative: any retained rule touching the station
                    # requires separate cross-feed review before admission.
                    relevant=[x for x in rules if x.get("from_stop_id") in {stop,parent}
                              or x.get("to_stop_id") in {stop,parent}]
                require(not relevant,"Unreviewed transfer rule")
    print(f"DATA63_REPLAY {len(_RAW['captures'])} captures, {len(CHAINS)} chains, {len(data)} source extracts")
    from rec06_data63_multimodal import RAIL, build_detail
    f,service,trip,route,agency,kind,cal,a,b=RAIL
    verify_capture(data[f],trip,route,agency,kind,cal,a,b)
    t=next(x for x in data[f]["source_rows"]["trips"] if x["trip_id"]==trip)
    require(t["trip_headsign"]==service,"L500 continuation service")
    require(build_detail()["duration_seconds"]==6900,"Seasonal continuation duration")
    print("DATA63_MULTIMODAL_REPLAY: exact rail continuation; published L500 table reused from DATA52 (page 1 reviewed)")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    replay(p.parse_args().directory)
