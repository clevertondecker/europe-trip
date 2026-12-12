"""Offline DATA56–61 replay of the retained source extracts, not live routing.

Extract the evidence backup ZIP into a directory, then:
python -m tools.data61a_replay_artifacts DIRECTORY
Archives must be named github-actions-artifact-<id>.zip.
"""
import argparse
from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DAY = "20261220"
WEEK = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
MULTI_HASHES = {
    16544633347: "cba8d897a4b4ed8f060d46e9d339483e7a37b1ea64bae5a6059805ecf0325f82",
    16550012758: "640b28045a271be0156a20cf1a890a631e1375ce5b46a9e153c35eafbfba26ef",
    16551317457: "121a9f6c9bfb451a72dc1e229ba826b633e1d1f594fff87b78f08d31c8f9b51f",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def registries():
    for n in range(56, 62):
        yield n, json.loads((ROOT / "data" / f"rec06_data{n}_reviewed_gtfs_2026_12.json").read_text(encoding="utf-8"))


def archive_manifest():
    manifest = {}
    for _, data in registries():
        for source, digest, run, artifact, checksum in data["feeds"].values():
            item = (source, digest, run, checksum)
            require(artifact not in manifest or manifest[artifact] == item, "Conflicting artifact provenance")
            manifest[artifact] = item
    return manifest


def read_artifact(directory, artifact, checksum, *, service_date="2026-12-20"):
    path = directory / f"github-actions-artifact-{artifact}.zip"
    require(sha256(path.read_bytes()).hexdigest() == checksum, f"{artifact}: ZIP SHA256 mismatch")
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith(".json")]
        require(len(names) == 1, f"{artifact}: unexpected extract layout")
        result = json.loads(z.read(names[0]))
    require(result["service_date"] == service_date and result["promotion_count"] == 0
            and result["valid_for_2027"] is False, f"{artifact}: source metadata")
    return result


def pairs(data):
    raw = data.get("source_rows", data)
    if "matches" in data:
        for group in data["matches"].values():
            for item in group:
                yield item["trip"], item["route"], item["origin"], item["destination"]
        return
    times = raw["stop_times"]
    if isinstance(times, list):
        grouped = defaultdict(list)
        for item in times:
            grouped[item["trip_id"]].append(item)
        times = grouped
    routes = {r["route_id"]: r for r in raw["routes"]}
    for trip in raw["trips"]:
        items = times.get(trip["trip_id"], [])
        for a in items:
            for b in items:
                if int(a["stop_sequence"]) < int(b["stop_sequence"]):
                    yield trip, routes[trip["route_id"]], a, b


def calendar(data, sid, *, day=DAY):
    raw = data.get("source_rows", data)
    items = [c for c in raw["calendar"] if c["service_id"] == sid]
    require(len(items) <= 1, f"{sid}: ambiguous calendar")
    c = items[0] if items else None
    exceptions = [[x["date"].strip(), x["exception_type"]] for x in raw["calendar_dates"]
                  if x["service_id"] == sid and x["date"].strip() == day]
    require(len(exceptions) <= 1, f"{sid}: ambiguous date exceptions")
    result = [sid, c["start_date"].strip() if c else None, c["end_date"].strip() if c else None,
              "".join(c[k] for k in WEEK) if c else None, exceptions]
    active = exceptions == [[day, "1"]] if exceptions else bool(c and result[1] <= day <= result[2] and result[3][date.fromisoformat(f"{day[:4]}-{day[4:6]}-{day[6:]}").weekday()] == "1")
    return result, active


def endpoint(row, clock_field, seconds):
    h, m, s = map(int, row[clock_field].split(":"))
    require(0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60, "Clock outside day")
    require(seconds or s == 0, "Non-minute clock")
    clock = f"{h:02}:{m:02}:{s:02}" if seconds else f"{h:02}:{m:02}"
    return [row["stop_id"], int(row["stop_sequence"]), clock, row.get("pickup_type", ""), row.get("drop_off_type", "")]


def verify_capture(data, trip_id, route_id, agency_id, route_type, expected_calendar, origin, destination, *, seconds=False, day=DAY):
    sid = expected_calendar[0]
    actual_calendar, active = calendar(data, sid, day=day)
    require(active and actual_calendar == expected_calendar, f"{trip_id}: calendar mismatch")
    raw = data.get("source_rows", data)
    require(not any(f["trip_id"] == trip_id for f in raw.get("frequencies", [])), f"{trip_id}: frequency template")
    for t, route, a, b in pairs(data):
        if (t["trip_id"], t["route_id"], t["service_id"], route["agency_id"], route["route_type"]) != (trip_id, route_id, sid, agency_id, route_type):
            continue
        if (a["stop_id"], int(a["stop_sequence"]), b["stop_id"], int(b["stop_sequence"])) != (origin[0], origin[1], destination[0], destination[1]):
            continue
        if endpoint(a, "departure_time", seconds) == origin and endpoint(b, "arrival_time", seconds) == destination:
            return
    raise ValueError(f"{trip_id}: retained source rows do not match capture")


def replay(directory):
    archives = {}
    for artifact, (source, digest, _, checksum) in archive_manifest().items():
        data = read_artifact(directory, artifact, checksum)
        require(data["source_url"] == source and data["sha256"] == digest, f"{artifact}: feed provenance")
        archives[artifact] = data
    count = 0
    for n, registry in registries():
        for cid, capture in registry["captures"].items():
            feed, _, trip, route, agency, kind, cal, a, b = capture
            artifact = registry["feeds"][feed][3]
            verify_capture(archives[artifact], trip, route, agency, kind, cal, a, b)
            count += 1
        print(f"DATA{n}: {len(registry['captures'])} railway captures replayed")
    from rec06_data58_multimodal import BUS
    from rec06_data59_multimodal import CAPTURES
    for artifact, checksum in MULTI_HASHES.items():
        archives[artifact] = read_artifact(directory, artifact, checksum)
    captures = [dict(BUS, feed_sha256=BUS["archive_sha256"],
                     calendar=[BUS["service_id"], *BUS["calendar"], list(BUS["exceptions"])])] + list(CAPTURES.values())
    for c in captures:
        data = archives[c["artifact_id"]]
        require(data["source_url"] == c["source_url"] and data["sha256"] == c["feed_sha256"], "Multimodal feed provenance")
        # Convert the registry's retained tuples to the JSON-compatible source shape.
        cal, a, b = json.loads(json.dumps([c["calendar"], c["origin"], c["destination"]]))
        verify_capture(data, c["trip_id"], c["route_id"], c["agency_id"], c["route_type"], cal, a, b, seconds=True)
    print(f"DATA61A replay: {count} rail, {len(captures)} additional multimodal captures, {len(archives)} artifacts")
    return count, len(captures), len(archives)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path, nargs="?")
    p.add_argument("--list-artifact-ids", action="store_true")
    args = p.parse_args()
    if args.list_artifact_ids:
        print("\n".join(map(str, sorted(set(archive_manifest()) | set(MULTI_HASHES)))))
    elif args.directory is not None:
        replay(args.directory)
    else:
        p.error("directory or --list-artifact-ids required")


if __name__ == "__main__":
    main()
