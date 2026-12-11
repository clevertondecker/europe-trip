"""DATA60: curated GTFS source rows from immutable artifacts, not runtime routing."""
import json
from math import cos, hypot, radians
from pathlib import Path

CHECKED = "2026-12-11"
DAY = "2026-12-20"
_RAW = json.loads((Path(__file__).resolve().parent / "data" / "rec06_data60_reviewed_gtfs_2026_12.json").read_text(encoding="utf-8"))
FEEDS = {k: tuple(v[:4]) for k, v in _RAW["feeds"].items()}
STOPS = {(f, sid): (name, parent, place) for f, sid, name, parent, place, _lat, _lon in _RAW["stops"]}
def _endpoint(feed, point):
    # GTFS defines an empty pickup_type/drop_off_type as regular service.
    # Preserve the original blanks in the reviewed JSON; normalize only this
    # reviewed German archive, not the shared admission rules.
    if feed in ("germany_regional", "germany_long_corr", "germany_long_exact", "germany_regional_corr"):
        return [*point[:3], point[3] or "0", point[4] or "0"]
    return point

CAPTURES = {}
for cid, (feed, service, trip, route, agency, kind, calendar, origin, destination) in _RAW["captures"].items():
    if not cid.startswith('data60-'):
        raise ValueError('DATA60 capture namespace')
    source, digest, run, artifact = FEEDS[feed]
    CAPTURES[cid] = dict(feed=feed, service=service, trip_id=trip, route_id=route, agency_id=agency,
                         route_type=kind, calendar=calendar, origin=_endpoint(feed, origin), destination=_endpoint(feed, destination),
                         frequency_templates=[], source_url=source, feed_sha256=digest, run_id=run,
                         artifact_id=artifact, access_method="reviewed_gtfs_rows", service_date=DAY)
HIGH_SPEED_TRIPS = {tuple(t) for t in _RAW["high_speed_trips"]}
INTERREGIONAL_TRIPS = set()
COORDS = {(f,sid):(float(lat),float(lon)) for f,sid,name,parent,place,lat,lon in _RAW["stops"]}
# Exact reviewed links only; identical archive for SNCF initial/exact.
LINKS = {
    ("germany_long_corr","dn0x","sncf_exact","StopPoint:OCETrain TER-85000109"):("basel",None,100),
    ("germany_long_corr","dn0x","sncf","StopPoint:OCETrain TER-85000109"):("basel",None,100),
    ("sncf","StopPoint:OCETrain TER-87212027","sncf_exact","StopPoint:OCETrain TER-87212027"):("strasbourg",None,1),
    ("sncf_exact","StopPoint:OCETrain TER-85000109","germany_regional_corr","dn0x"):("basel",None,100),
    ("germany_long_exact","dn0x","germany_regional_corr","dn0x"):("basel",None,1),
    ("sncf","StopPoint:OCETrain TER-87192039","sncf_exact","StopPoint:OCETrain TER-87192039"):("metz",None,1),
    ("sncf_exact","StopPoint:OCETrain TER-82006030","lu","000220102018"):("bettembourg",None,100),
    ("swiss_exact","ch:1:sloid:10:0:20","swiss_exact","ch:1:sloid:10:21:31"):("basel",6,400),
    ("swiss_exact","ch:1:sloid:10:3:5","swiss_exact","ch:1:sloid:10"):("basel",6,100),
}
CHAINS = {}
ROLES = {}
CONNECTIONS = {}
def _validate_chain_shape(a, b, role, ids, minimums, seen):
    if ((a, b) in seen or not 2 <= len(ids) <= 3
            or len(set(ids)) != len(ids) or len(minimums) != len(ids) - 1
            or role not in ("base_to_destination", "destination_to_base")
            or any(m is not None and (type(m) is not int or m < 0) for m in minimums)):
        raise ValueError("Invalid DATA60 chain")


for a, b, role, ids, minimums in _RAW["chains"]:
    _validate_chain_shape(a, b, role, ids, minimums, CHAINS)
    CHAINS[a, b] = ids
    ROLES[a, b] = role
    for left, right, published in zip(ids, ids[1:], minimums):
        l, r = CAPTURES[left], CAPTURES[right]
        f,sid=l["feed"],l["destination"][0]
        g,tid=r["feed"],r["origin"][0]
        name,parent,place=STOPS[f,sid]
        _,other_parent,other=STOPS[g,tid]
        if place != other:
            raise ValueError("DATA60 distinct interchange")
        if f!=g or sid!=tid:
            binding,minimum,tolerance=LINKS[f,sid,g,tid]
            if (place,published)!=(binding,minimum):
                raise ValueError("DATA60 unreviewed transfer")
            if f==g and (not parent or parent!=other_parent):
                raise ValueError("DATA60 platform parent mismatch")
            lat,lon=COORDS[f,sid];lat2,lon2=COORDS[g,tid]
            if 111000*hypot(lat-lat2,(lon-lon2)*cos(radians(lat)))>tolerance:
                raise ValueError("DATA60 transfer exceeds reviewed coordinate tolerance")
        CONNECTIONS[left, right] = (name, place, max(20, published or 0), published)

def composition_id(a, b):
    return f"data60-gtfs-{a}-{b}-{DAY}"
