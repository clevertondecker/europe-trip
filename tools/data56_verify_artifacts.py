"""Replay reviewed DATA56 source artifacts, not a new admission policy.

Run: python -m tools.data56_verify_artifacts DIRECTORY
DIRECTORY contains original ZIPs named github-actions-artifact-<id>.zip.
"""
from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile

from rec06_data56_gtfs import _RAW, DAY


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def clock(value):
    h, m, s = map(int, value.split(":"))
    require(s == 0 and 0 <= h < 24 and 0 <= m < 60, "non-minute clock")
    return f"{h:02}:{m:02}"


def minute(value):
    h, m = map(int, value.split(":"))
    return h*60 + m


def load_artifacts(directory):
    result = {}
    for name, (source, digest, run, artifact, zip_digest) in _RAW["feeds"].items():
        path = directory / f"github-actions-artifact-{artifact}.zip"
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == zip_digest, f"{name}: artifact SHA")
        with zipfile.ZipFile(path) as z:
            files = [n for n in z.namelist() if n.endswith(".json")]
            require(len(files) == 1, f"{name}: artifact layout")
            data = json.loads(z.read(files[0]))
        require(data["source_url"] == source and data["sha256"] == digest
                and data["service_date"] == DAY and data["promotion_count"] == 0,
                f"{name}: source metadata")
        result[name] = data["source_rows"]
    return result


def applicable(rule, left, right, station, parent):
    return (
        rule.get("from_stop_id") in {station, parent} and
        rule.get("to_stop_id") in {station, parent} and
        (not rule.get("from_trip_id") or rule["from_trip_id"] == left[2]) and
        (not rule.get("to_trip_id") or rule["to_trip_id"] == right[2]) and
        (not rule.get("from_route_id") or rule["from_route_id"] == left[3]) and
        (not rule.get("to_route_id") or rule["to_route_id"] == right[3])
    )


def verify(directory):
    artifacts = load_artifacts(directory)
    day = date.fromisoformat(DAY)
    stops = {(f, sid): (name, parent, identity, lat, lon)
             for f, sid, name, parent, identity, lat, lon in _RAW["stops"]}
    for (feed, sid), (name, parent, identity, lat, lon) in stops.items():
        raw = next(s for s in artifacts[feed]["stops"] if s["stop_id"] == sid)
        require(raw["stop_name"] == name and (raw.get("parent_station") or "") == parent,
                f"{feed}/{sid}: stop identity")
        require(abs(float(raw["stop_lat"])-float(lat)) < .002
                and abs(float(raw["stop_lon"])-float(lon)) < .002, f"{feed}/{sid}: station coordinate")
    for cid, capture in _RAW["captures"].items():
        feed, service, trip, route, agency, kind, calendar, origin, dest = capture
        raw = artifacts[feed]
        t = next(x for x in raw["trips"] if x["trip_id"] == trip)
        r = next(x for x in raw["routes"] if x["route_id"] == route)
        require(t["route_id"] == route and r["agency_id"] == agency and r["route_type"] == kind,
                f"{cid}: trip and route")
        require(not any(x["trip_id"] == trip for x in raw["frequencies"]), f"{cid}: frequency template")
        if kind == "101":
            require(r.get("route_desc") == "TGV", f"{cid}: reviewed TGV route type")
        if kind == "103":
            require(r.get("route_desc") == "IR", f"{cid}: reviewed IR route type")
        sid = t["service_id"]
        c = next((x for x in raw["calendar"] if x["service_id"] == sid), None)
        week = ("monday","tuesday","wednesday","thursday","friday","saturday","sunday")
        exceptions = [[x["date"].strip(),x["exception_type"]] for x in raw["calendar_dates"]
                      if x["service_id"] == sid and x["date"].strip() == day.strftime("%Y%m%d")]
        expected = [sid, c["start_date"].strip() if c else None,
                    c["end_date"].strip() if c else None,
                    "".join(c[k] for k in week) if c else None, exceptions]
        require(calendar == expected, f"{cid}: calendar")
        key = day.strftime("%Y%m%d")
        active = bool(c and c["start_date"].strip() <= key <= c["end_date"].strip() and c[week[day.weekday()]] == "1")
        require(len(exceptions) <= 1, f"{cid}: duplicate calendar exception")
        if exceptions:
            active = exceptions[0][1] == "1"
        require(active, f"{cid}: inactive service")
        for point, field in ((origin,"departure_time"),(dest,"arrival_time")):
            stop, seq, hhmm, pickup, dropoff = point
            match = [x for x in raw["stop_times"] if x["trip_id"] == trip
                     and x["stop_id"] == stop and int(x["stop_sequence"]) == seq]
            require(len(match)==1, f"{cid}: source row cardinality")
            x = match[0]
            require(clock(x[field]) == hhmm and x["pickup_type"] == pickup
                    and x["drop_off_type"] == dropoff, f"{cid}: source row mismatch")
        require(origin[1] < dest[1] and origin[3] in ("0","") and dest[4] in ("0",""),
                f"{cid}: pickup/dropoff")
    for a,b,role,ids,minimums in _RAW["chains"] + _RAW.get("alternatives", []):
        require(len(ids) >= 2 and len(minimums) == len(ids)-1, f"{a}/{b}: chain")
        for l,r,published in zip(ids,ids[1:],minimums):
            left,right = _RAW["captures"][l],_RAW["captures"][r]
            feed = left[0]
            station = left[8][0]
            require(feed == right[0] and station == right[7][0], f"{a}/{b}: stop mismatch")
            parent = stops[feed,station][1]
            rules = [x for x in artifacts[feed]["transfers"]
                     if applicable(x,left,right,station,parent)]
            require(not any(x["transfer_type"] == "3" for x in rules), f"{a}/{b}: prohibited connection")
            minimum = max([0] + [int(x.get("min_transfer_time") or 0) for x in rules])
            wait = minute(right[7][2]) - minute(left[8][2])
            require(wait*60 >= max(1200,minimum), f"{a}/{b}: transfer too short")
            require((published or 0)*60 >= minimum, f"{a}/{b}: omitted published minimum")
    print(f"DATA56_ARTIFACT_REPLAY {len(_RAW['chains'])} chains, {len(_RAW['captures'])} captures, {len(artifacts)} artifacts")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
