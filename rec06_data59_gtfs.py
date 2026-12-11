"""DATA59 curated exact GTFS rows; documentary dated station samples only."""
import json
from math import cos, hypot, radians
from pathlib import Path

DAY = "2026-12-20"
CHECKED = "2026-12-11"
_RAW = json.loads((Path(__file__).resolve().parent / "data" /
                   "rec06_data59_reviewed_gtfs_2026_12.json").read_text(encoding="utf-8"))
FEEDS = {k: tuple(v[:4]) for k,v in _RAW["feeds"].items()}
STOPS = {(f,sid):(name,parent,place) for f,sid,name,parent,place,lat,lon in _RAW["stops"]}
COORDS = {(f,sid):(float(lat),float(lon)) for f,sid,name,parent,place,lat,lon in _RAW["stops"]}

def endpoint(feed, point):
    if feed == "germany_regional":
        return [*point[:3],point[3] or "0",point[4] or "0"]
    return point

CAPTURES = {}
for cid,(feed,service,trip,route,agency,kind,calendar,origin,dest) in _RAW["captures"].items():
    if not cid.startswith("data59-"):
        raise ValueError("Invalid DATA59 capture namespace")
    source,digest,run,artifact = FEEDS[feed]
    CAPTURES[cid] = dict(feed=feed,service=service,trip_id=trip,route_id=route,agency_id=agency,
        route_type=kind,calendar=calendar,origin=endpoint(feed,origin),destination=endpoint(feed,dest),
        frequency_templates=[],source_url=source,feed_sha256=digest,run_id=run,artifact_id=artifact,
        access_method="reviewed_gtfs_rows",service_date=DAY)

# Explicit source stops at the same named station. No generalized geographic join.
_CROSS = {("lu","000200405060","sncb","gs:nmbssncb:8200100"),
          ("sncb","gs:nmbssncb:8200100","lu","000200405060")}
_PARENT = {("sncf","StopPoint:OCEICE-87113001","sncf","StopPoint:OCETGV INOUI-87113001")}
CHAINS, ROLES, CONNECTIONS = {}, {}, {}
for a,b,role,ids,minimums in _RAW["chains"]:
    if (a,b) in CHAINS or not 2 <= len(ids) <= 3 or len(minimums)!=len(ids)-1:
        raise ValueError("Invalid DATA59 chain")
    CHAINS[a,b],ROLES[a,b]=ids,role
    for left,right,published in zip(ids,ids[1:],minimums):
        l,r=CAPTURES[left],CAPTURES[right]
        f,sid=l["feed"],l["destination"][0]
        g,tid=r["feed"],r["origin"][0]
        name,parent,place=STOPS[f,sid]
        _,other_parent,other=STOPS[g,tid]
        if place!=other:
            raise ValueError("Different DATA59 transfer binding")
        boundary=f,sid,g,tid
        if f!=g:
            if boundary not in _CROSS or place!="luxembourg" or published is not None:
                raise ValueError("Unreviewed DATA59 cross-feed transfer")
            lat,lon=COORDS[f,sid];lat2,lon2=COORDS[g,tid]
            if 111000*hypot(lat-lat2,(lon-lon2)*cos(radians((lat+lat2)/2)))>100:
                raise ValueError("Cross-feed station distance exceeds reviewed bound")
        elif sid!=tid:
            if boundary not in _PARENT or not parent or parent!=other_parent or published is not None:
                raise ValueError("Unreviewed DATA59 distinct-stop transfer")
        elif published != (5 if (f,sid)==("lu","000200405060") else None):
            raise ValueError("Unexpected DATA59 same-stop rule")
        CONNECTIONS[left,right]=(name,place,max(20,published or 0),published)

def composition_id(a,b):
    return f"data59-gtfs-{a}-{b}-{DAY}"
