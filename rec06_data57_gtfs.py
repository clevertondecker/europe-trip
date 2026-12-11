"""DATA57: curated exact scheduled GTFS rows, not operational verification.

Cross-feed bindings are limited to the reviewed station IDs in this file.
The raw blank boarding/alighting flags in German regional GTFS mean
regular service; preserve them in the JSON and normalize only here.
"""
import json
from pathlib import Path
from math import cos, hypot, radians

CHECKED = "2026-12-11"
DAY = "2026-12-20"
_RAW = json.loads((Path(__file__).resolve().parent / "data" /
                   "rec06_data57_reviewed_gtfs_2026_12.json").read_text(encoding="utf-8"))
FEEDS = {k: tuple(v[:4]) for k, v in _RAW["feeds"].items()}
STOPS = {(f, sid): (name, parent, place)
         for f, sid, name, parent, place, _lat, _lon in _RAW["stops"]}
COORDS = {(f, sid): (float(lat), float(lon))
          for f, sid, _name, _parent, _place, lat, lon in _RAW["stops"]}

def _endpoint(feed, point):
    if feed == "germany_regional":
        return [*point[:3], point[3] or "0", point[4] or "0"]
    return point

CAPTURES = {}
for cid, (feed, service, trip, route, agency, kind, calendar, origin, destination) in _RAW["captures"].items():
    source, digest, run, artifact = FEEDS[feed]
    CAPTURES[cid] = dict(feed=feed, service=service, trip_id=trip, route_id=route,
                         agency_id=agency, route_type=kind, calendar=calendar,
                         origin=_endpoint(feed, origin), destination=_endpoint(feed, destination),
                         frequency_templates=[], source_url=source, feed_sha256=digest, run_id=run,
                         artifact_id=artifact, access_method="reviewed_gtfs_rows", service_date=DAY)

# Exact reviewed boundaries only. No general same-city/nearby-stop inference.
_CROSS = {
    ("sncf", "StopPoint:OCETrain TER-85000109", "germany_regional", "dn0x"): "basel",
    ("sncf_focus", "StopPoint:OCETrain TER-85000109", "germany_regional", "dn0x"): "basel",
    ("germany_regional", "dn0x", "sncf", "StopPoint:OCETrain TER-85000109"): "basel",
    ("sncf", "StopPoint:OCETrain TER-82006030", "lu", "000220102018"): "bettembourg",
    ("germany_regional", "dn0x", "swiss", "ch:1:sloid:10:3:6"): "basel",
}
_SAME_PARENT = {("swiss", "ch:1:sloid:10:3:5", "swiss", "ch:1:sloid:10:21:31"): "basel"}
CHAINS, ROLES, CONNECTIONS = {}, {}, {}
for a, b, role, ids, minimums in _RAW["chains"]:
    if (a,b) in CHAINS or len(ids) != 2 or len(minimums) != 1:
        raise ValueError("Unexpected DATA57 chain")
    CHAINS[a,b], ROLES[a,b] = ids, role
    for left, right, published in zip(ids, ids[1:], minimums):
        l,r = CAPTURES[left], CAPTURES[right]
        f, sid = l["feed"], l["destination"][0]
        g, tid = r["feed"], r["origin"][0]
        name, parent, place = STOPS[f,sid]
        _, other_parent, other = STOPS[g,tid]
        boundary = f,sid,g,tid
        if place != other:
            raise ValueError("DATA57 transfer binding mismatch")
        if f != g:
            if _CROSS.get(boundary) != place:
                raise ValueError("Unreviewed DATA57 cross-feed link")
            lat, lon = COORDS[f,sid]
            lat2, lon2 = COORDS[g,tid]
            distance = 111000 * hypot(lat-lat2, (lon-lon2)*cos(radians((lat+lat2)/2)))
            if distance > 100 or published is not None:
                raise ValueError("DATA57 cross-feed station identity or rule mismatch")
        elif sid != tid:
            if _SAME_PARENT.get(boundary) != place or not parent or parent != other_parent or published != 6:
                raise ValueError("Unreviewed DATA57 platform link")
        elif published != 5:
            raise ValueError("Unexpected DATA57 same-stop minimum")
        CONNECTIONS[left,right] = (name, place, max(20,published or 0),published)

def composition_id(a,b):
    return f"data57-gtfs-{a}-{b}-{DAY}"
