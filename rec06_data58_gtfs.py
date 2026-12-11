"""DATA58 reviewed exact source rows from immutable source review artifacts."""
import json
from math import cos, hypot, radians
from pathlib import Path

DAY = "2026-12-20"
CHECKED = "2026-12-11"
_RAW = json.loads((Path(__file__).resolve().parent / "data" /
                   "rec06_data58_reviewed_gtfs_2026_12.json").read_text(encoding="utf-8"))
FEEDS = {k: tuple(v[:4]) for k, v in _RAW["feeds"].items()}
STOPS = {(f,sid):(name,parent,place) for f,sid,name,parent,place,lat,lon in _RAW["stops"]}
COORDS = {(f,sid):(float(lat),float(lon)) for f,sid,name,parent,place,lat,lon in _RAW["stops"]}
def endpoint(feed, point):
    return [*point[:3],point[3] or "0",point[4] or "0"] if feed == "germany_regional" else point

CAPTURES = {}
for cid, (feed, service, trip, route, agency, kind, calendar, origin, dest) in _RAW["captures"].items():
    if not cid.startswith("data58-"):
        raise ValueError("DATA58 capture namespace")
    source,digest,run,artifact = FEEDS[feed]
    CAPTURES[cid] = dict(feed=feed,service=service,trip_id=trip,route_id=route,agency_id=agency,
        route_type=kind,calendar=calendar,origin=endpoint(feed,origin),destination=endpoint(feed,dest),
        frequency_templates=[],source_url=source,feed_sha256=digest,run_id=run,artifact_id=artifact,
        access_method="reviewed_gtfs_rows",service_date=DAY)

# Precisely the different stop IDs at the same reviewed SNCF parent, plus the
# two DATA57 Basel SBB cross-feed boundaries; no general alias inference.
_PARENT_LINKS = {
    ("StopPoint:OCETrain TER-87478073","StopPoint:OCETGV INOUI-87478073"),
    ("StopPoint:OCETGV INOUI-87471003","StopPoint:OCETrain TER-87471003"),
    ("StopPoint:OCETrain TER-87471003","StopPoint:OCETGV INOUI-87471003"),
    ("StopPoint:OCETrain TER-87171926","StopPoint:OCETGV INOUI-87171926"),
}
_CROSS_LINKS = {
    ("sncf","StopPoint:OCETrain TER-85000109","germany_regional","dn0x"),
    ("sncf_focus","StopPoint:OCETrain TER-85000109","germany_regional","dn0x"),
    ("germany_regional","dn0x","sncf","StopPoint:OCETrain TER-85000109"),
}
CHAINS, ROLES, CONNECTIONS = {}, {}, {}
for a,b,role,ids in _RAW["chains"]:
    if (a,b) in CHAINS or not 2 <= len(ids) <= 3:
        raise ValueError("Invalid DATA58 chain")
    CHAINS[a,b], ROLES[a,b] = ids,role
    for left,right in zip(ids,ids[1:]):
        l,r = CAPTURES[left],CAPTURES[right]
        f,sid = l["feed"],l["destination"][0]
        g,tid = r["feed"],r["origin"][0]
        name,parent,place = STOPS[f,sid]
        _,other_parent,other = STOPS[g,tid]
        if place != other:
            raise ValueError("Different DATA58 transfer station")
        if f != g:
            if (f,sid,g,tid) not in _CROSS_LINKS or place != "basel":
                raise ValueError("Unreviewed DATA58 cross-feed link")
            lat,lon = COORDS[f,sid]
            lat2,lon2 = COORDS[g,tid]
            if 111000*hypot(lat-lat2,(lon-lon2)*cos(radians((lat+lat2)/2))) > 100:
                raise ValueError("DATA58 Basel binding exceeds reviewed tolerance")
        elif sid != tid and (f != "sncf" or (sid,tid) not in _PARENT_LINKS
                              or not parent or parent != other_parent):
            raise ValueError("Unreviewed DATA58 platform link")
        CONNECTIONS[left,right] = (name,place,20,None)

def composition_id(a,b):
    return f"data58-gtfs-{a}-{b}-{DAY}"
