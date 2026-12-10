"""Retain original source rows for six exact Sunday DATA53 return candidates.

No routing or production writes. The archive must match the pinned DATA53 scan.
A trip-id date suffix is NOT a service calendar. Retain actual calendar rows,
exceptions, endpoint permissions, route metadata and directional transfer rules.
"""
from tools.data37_crossfeed_candidates import hub_mapping
from tools.data37_gtfs_candidates import rows

DAY = "20261220"
# (trip id, origin stop id, sequence, destination stop id, sequence).
# Reviewed candidates from artifact 16452766445 and segment artifacts
# 16452646953 / 16452751180, evening-only replay.
SWISS = (
    (".ojp-91-1-N.1.TA.159.j27", "ch:1:sloid:7475:0:384658", 13, "ch:1:sloid:7483:0:792557", 17),
    (".ojp-91-6-H.1.TA.146.j27", "ch:1:sloid:7483:0:792557", 4, "ch:1:sloid:10:4:8", 10),
    (".ojp-91-1-N.1.TA.141.j27", "ch:1:sloid:7475:0:384658", 13, "ch:1:sloid:7483:0:792557", 17),
    (".ojp-91-6-H.1.TA.139.j27", "ch:1:sloid:7483:0:792557", 4, "ch:1:sloid:10:4:7", 10),
    (".ojp-93-63.1.TA.142.j27", "ch:1:sloid:7372:0:156963", 4, "ch:1:sloid:7384:0:326658", 6),
    (".ojp-91-62.1.TA.39.j27", "ch:1:sloid:7384:0:556843", 1, "ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 5),
    (".ojp-91-61-A.1.TA.368.j27", "ch:1:sloid:7492:0:581416", 1, "ch:1:sloid:10:3:6", 9),
    (".ojp-91-62.1.TA.59.j27", "ch:1:sloid:7384:0:556843", 1, "ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 5),
    (".ojp-91-9-L.1.TA.14.j27", "ch:1:sloid:7492:0:460848", 1, "ch:1:sloid:7483:0:341164", 3),
)
TER38 = "OCESN96238F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:1939:20261220"
TER42 = "OCESN96242F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87182063:3:2044:20261220"
TER50 = "OCESN96250F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:2239:20261220"
TGV = "OCESN9896F1187_F:OUI:FR:Line::19ea029b-6782-421a-8481-7470f5718e47::87751008:82001000:14:2350:20270228"
SNCF = (
    (TER38, "StopPoint:OCETrain TER-85000109", 0, "StopPoint:OCETrain TER-87182063", 2),
    (TER38, "StopPoint:OCETrain TER-85000109", 0, "StopPoint:OCETrain TER-87182014", 3),
    (TER38, "StopPoint:OCETrain TER-85000109", 0, "StopPoint:OCETrain TER-87212027", 5),
    (TER42, "StopPoint:OCETrain TER-85000109", 0, "StopPoint:OCETrain TER-87182063", 2),
    (TER50, "StopPoint:OCETrain TER-85000109", 0, "StopPoint:OCETrain TER-87182014", 3),
    (TGV, "StopPoint:OCETGV INOUI-87182063", 9, "StopPoint:OCETGV INOUI-87192039", 11),
)


def retain(z, feed, specs):
    if feed not in ("swiss", "sncf"):
        raise ValueError("Unexpected feed")
    legs = SWISS if feed == "swiss" else SNCF
    trip_ids = {leg[0] for leg in legs}
    endpoints = {(t, stop, seq) for t, a, i, b, j in legs
                 for stop, seq in ((a, i), (b, j))}
    trips = [r for r in rows(z, "trips.txt") if r["trip_id"] in trip_ids]
    times = [r for r in rows(z, "stop_times.txt") if r["trip_id"] in trip_ids
             and (r["trip_id"], r["stop_id"], int(r["stop_sequence"])) in endpoints]
    if ({r["trip_id"] for r in trips} != trip_ids or len(trips) != len(trip_ids)
            or len(times) != len(endpoints)
            or {(r["trip_id"], r["stop_id"], int(r["stop_sequence"])) for r in times} != endpoints):
        raise ValueError("Reviewed endpoints not reproduced")
    service_ids = {r["service_id"] for r in trips}
    route_ids = {r["route_id"] for r in trips}
    stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
    selected = {sid for _, sid, _ in endpoints}
    parents = {stops[sid].get("parent_station") for sid in selected} - {"", None}
    mapping = hub_mapping(feed, stops, hub_specs=specs)
    if any(sid not in mapping for sid in selected):
        raise ValueError("Unmapped reviewed stop")
    hubs = {mapping[sid] for sid in selected}
    rules = [r for r in rows(z, "transfers.txt")
             if mapping.get(r.get("from_stop_id")) in hubs
             and mapping.get(r.get("from_stop_id")) == mapping.get(r.get("to_stop_id"))]
    return {"status": "source_rows_review_only", "service_date": "2026-12-20",
            "trips": trips, "stop_times": times,
            "routes": [r for r in rows(z, "routes.txt") if r["route_id"] in route_ids],
            "stops": [stops[sid] for sid in sorted(selected | parents) if sid in stops],
            "calendar": [r for r in rows(z, "calendar.txt") if r["service_id"] in service_ids],
            "calendar_dates": [r for r in rows(z, "calendar_dates.txt")
                               if r["service_id"] in service_ids and r["date"] == DAY],
            "frequencies": [r for r in rows(z, "frequencies.txt") if r["trip_id"] in trip_ids],
            "transfer_rules": rules, "endpoint_mapping": {sid: mapping[sid] for sid in sorted(selected)}}
