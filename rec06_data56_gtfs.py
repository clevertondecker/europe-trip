"""DATA56: curated GTFS source rows from immutable artifacts, not runtime routing."""
import json
from pathlib import Path

CHECKED = "2026-12-11"
DAY = "2026-12-20"
_RAW = json.loads((Path(__file__).resolve().parent / "data" / "rec06_data56_reviewed_gtfs_2026_12.json").read_text(encoding="utf-8"))
FEEDS = {k: tuple(v[:4]) for k, v in _RAW["feeds"].items()}
STOPS = {(f, sid): (name, parent, place) for f, sid, name, parent, place, _lat, _lon in _RAW["stops"]}
def _endpoint(feed, point):
    # GTFS defines an empty pickup_type/drop_off_type as regular service.
    # Preserve the original blanks in the reviewed JSON; normalize only this
    # reviewed German archive, not the shared admission rules.
    if feed == "germany_regional":
        return [*point[:3], point[3] or "0", point[4] or "0"]
    return point

CAPTURES = {}
for cid, (feed, service, trip, route, agency, kind, calendar, origin, destination) in _RAW["captures"].items():
    source, digest, run, artifact = FEEDS[feed]
    CAPTURES[cid] = dict(feed=feed, service=service, trip_id=trip, route_id=route, agency_id=agency,
                         route_type=kind, calendar=calendar, origin=_endpoint(feed, origin), destination=_endpoint(feed, destination),
                         frequency_templates=[], source_url=source, feed_sha256=digest, run_id=run,
                         artifact_id=artifact, access_method="reviewed_gtfs_rows", service_date=DAY)
HIGH_SPEED_TRIPS = {("swiss", ".ojp-91-2N-Y.1.TA.146.j27", "91-2N-Y-j27-1", "11"),
                    ("swiss_focus", ".ojp-91-2N-Y.1.TA.38.j27", "91-2N-Y-j27-1", "11")}
# Exact IR passenger trips, source route_desc=IR / type 103 per Swiss GTFS profile.
INTERREGIONAL_TRIPS = {("swiss_focus", ".ojp-91-15-B.1.TA.597.j27", "91-15-B-j27-1", "11"),
                       ("swiss_focus", ".ojp-91-27-A.1.TA.331.j27", "91-27-A-j27-1", "11")}
HIGH_SPEED_TRIPS.update([("swiss", ".ojp-91-2N-Y.1.TA.161.j27", "91-2N-Y-j27-1", "11"),
                          ("swiss", ".ojp-91-807-B.1.TA.10.j27", "91-807-B-j27-1", "87_LEX"),
                          ("swiss", ".ojp-91-611-B.1.TA.7.j27", "91-611-B-j27-1", "87_LEX"),
                          ("swiss", ".ojp-91-805-B.1.TA.25.j27", "91-805-B-j27-1", "87_LEX"),
                          ("swiss", ".ojp-91-61A.1.TA.7.j27", "91-61A-j27-1", "87_LEX"),
                          ("swiss", ".ojp-91-807-B.1.TA.25.j27", "91-807-B-j27-1", "87_LEX"),
                          ("swiss", ".ojp-91-61A.1.TA.13.j27", "91-61A-j27-1", "87_LEX")])
INTERREGIONAL_TRIPS.add(("swiss", ".ojp-91-26-C.1.TA.329.j27", "91-26-C-j27-1", "82"))
CHAINS = {}
ROLES = {}
CONNECTIONS = {}
for a, b, role, ids, minimums in _RAW["chains"]:
    CHAINS[a, b] = ids
    ROLES[a, b] = role
    for left, right, published in zip(ids, ids[1:], minimums):
        l, r = CAPTURES[left], CAPTURES[right]
        if l["feed"] != r["feed"] or l["destination"][0] != r["origin"][0]:
            raise ValueError("DATA56 exact stop connection required")
        name, _, place = STOPS[l["feed"], l["destination"][0]]
        CONNECTIONS[left, right] = (name, place, max(20, published or 0), published)

def composition_id(a, b):
    return f"data56-gtfs-{a}-{b}-{DAY}"
