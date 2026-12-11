"""DATA61: reviewed dated rail compositions from retained official source rows."""
import json
from pathlib import Path

CHECKED = "2026-12-11"
DAY = "2026-12-20"
_RAW = json.loads((Path(__file__).resolve().parent / "data" / "rec06_data61_reviewed_gtfs_2026_12.json").read_text(encoding="utf-8"))
FEEDS = {k: tuple(v[:4]) for k, v in _RAW["feeds"].items()}
STOPS = {(f, sid): (name, parent, place) for f, sid, name, parent, place, _lat, _lon in _RAW["stops"]}

def _endpoint(feed, point):
    if feed == "germany_regional":
        return [*point[:3], point[3] or "0", point[4] or "0"]
    return point

CAPTURES = {}
for cid, (feed, service, trip, route, agency, kind, calendar, origin, destination) in _RAW["captures"].items():
    if not cid.startswith("data61-"):
        raise ValueError("DATA61 capture namespace")
    source, digest, run, artifact = FEEDS[feed]
    CAPTURES[cid] = dict(feed=feed, service=service, trip_id=trip, route_id=route, agency_id=agency,
                         route_type=kind, calendar=calendar, origin=_endpoint(feed, origin),
                         destination=_endpoint(feed, destination), frequency_templates=[], source_url=source,
                         feed_sha256=digest, run_id=run, artifact_id=artifact,
                         access_method="reviewed_gtfs_rows", service_date=DAY)

CHAINS, ROLES, CONNECTIONS = {}, {}, {}
for a, b, role, ids, minimums in _RAW["chains"]:
    if (a,b) in CHAINS or len(ids) != 2 or len(minimums) != 1:
        raise ValueError("DATA61 invalid chain")
    CHAINS[a,b], ROLES[a,b] = ids, role
    left, right = (CAPTURES[cid] for cid in ids)
    f, sid = left["feed"], left["destination"][0]
    g, tid = right["feed"], right["origin"][0]
    if (f, sid) != (g, tid):
        raise ValueError("DATA61 transfer requires exact same stop ID in the same feed")
    name, _, place = STOPS[f,sid]
    published = minimums[0]
    # The Swiss archive has a generic exact same-stop minimum of 240 seconds
    # at Basel Bad Bf. No corresponding published rule retained in other feeds.
    if published != (4 if (f,sid)==("swiss","ch:1:sloid:90") else None):
        raise ValueError("DATA61 unreviewed transfer rule")
    CONNECTIONS[ids[0], ids[1]] = (name, place, max(20, published or 0), published)

def composition_id(a, b):
    return f"data61-gtfs-{a}-{b}-{DAY}"
