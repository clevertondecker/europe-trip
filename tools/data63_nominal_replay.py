"""Replay the exact pinned alternate-Sunday evidence, not live routing."""
import argparse
from pathlib import Path
from rec06_data63_nominal import _RAW, CHAINS, DAY, build_row
from rec06_data52_crossfeed import validate_crossfeed
from tools.data61a_replay_artifacts import read_artifact, verify_capture, require

def replay(directory):
    data = {}
    for f,(url,digest,run,artifact,checksum) in _RAW["feeds"].items():
        d = read_artifact(directory,artifact,checksum,service_date=DAY)
        require(d["feed"]==f and d["source_url"]==url and d["sha256"]==digest,"Nominal feed identity")
        require(d["utc_offset_seconds"]==3600 and d["calendar"]["date_covered"],"Nominal calendar/timezone")
        require(not d["source_rows"]["transfers"] and not d["source_rows"]["pathways"],"Unreviewed interchange rule")
        data[f]=d
    for f,sid,name,parent,place,lat,lon in _RAW["stops"]:
        s=next(x for x in data[f]["source_rows"]["stops"] if x["stop_id"]==sid)
        require((s["stop_name"],s.get("parent_station") or "",float(s["stop_lat"]),float(s["stop_lon"]))==(name,parent,lat,lon),"Nominal station raw row")
        require(any((c["base_id"]==place and l["origin_stop_id"]==sid) or
                    (c["destination_id"]==place and l["destination_stop_id"]==sid)
                    for c in data[f]["segments"] for l in c["legs"]),"Nominal endpoint mapping")
    for cid,(f,service,trip,route,agency,kind,cal,a,b) in _RAW["captures"].items():
        verify_capture(data[f],trip,route,agency,kind,cal,a,b,day=DAY.replace("-",""))
        r=next(x for x in data[f]["source_rows"]["routes"] if x["route_id"]==route)
        t=next(x for x in data[f]["source_rows"]["trips"] if x["trip_id"]==trip)
        require(service==(t["trip_headsign"] if f=="sncf" else f"{r['route_short_name']} (GTFS {trip})"),"Nominal service label")
        require(kind=="2" and "OCECar" not in a[0]+b[0] and ":CTE:" not in trip,"Nominal rail mode")
    for key in CHAINS:
        validate_crossfeed(build_row(key))
    print(f"DATA63_NOMINAL_REPLAY {len(_RAW['captures'])} captures, {len(CHAINS)} chains, {len(data)} extracts")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    replay(p.parse_args().directory)
