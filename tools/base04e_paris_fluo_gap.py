"""Targeted full Fluo archive replay for the 33 missing Paris rail legs.

One official archive download; no routing API. Capture exact dated GTFS
evidence only, including source identity, schedule and transfer context.
Never automatically qualify a route or claim independent corroboration.
"""
import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from tools.base04a_gtfs_pilot import SOURCES
from tools.data37_gtfs_candidates import (
    active_services, check_archive, download_feed, rows, validate_batch_source,
)

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "docs/audits/base04e_paris_fluo_gap_queue_2026_12.json"
PREVIOUS_SHA = "154d4c10217313a013d5e5103d57a7b8770fdfe9c04a68eaf47e9f938007d6cc"
STATIONS = {
    "benfeld": ("87214122", "ST:142050"),
    "brumath": ("87212134", "ST:8491"),
    "barr": ("87214247", "ST:29286"),
    "strasbourg": ("87212027", "ST:144528"),
    "parisest": ("87113001", "ST:179165"),
}
DAYS = ("2026-12-19", "2026-12-20", "2026-12-22")


def seconds(clock):
    h, m, s = map(int, clock.split(":"))
    if h < 0 or not 0 <= m < 60 or not 0 <= s < 60:
        raise ValueError("Invalid GTFS clock")
    return 3600*h + 60*m + s


def number(trip_id):
    m = re.fullmatch(r"SNCF:OCESN(\d+)F\d+:\d+", trip_id)
    return str(int(m[1])) if m else None


def station(stop):
    m = re.fullmatch(r"SNCF:OCE(?:TrainTER|TGVINOUI)(\d{8})", stop["stop_id"])
    if m:
        for name, (uic, parent) in STATIONS.items():
            if m[1] == uic and stop.get("parent_station") == parent:
                return name
    return None


def key(r):
    return (r["date"], r["number"], r["origin"], r["destination"],
            r["departure_seconds"], r["arrival_seconds"])


def load_queue(payload):
    if payload["schema_version"] != 1 or payload["scope"] != "base04e_paris_fluo_missing_legs":
        raise ValueError("Unexpected scope")
    result = set()
    for r in payload["rows"]:
        k = key(r)
        day, no, origin, dest, dep, arr = k
        if (day not in DAYS or not no.isdigit() or origin not in STATIONS
                or dest not in STATIONS or origin == dest
                or type(dep) is not int or type(arr) is not int
                or not 0 <= dep < arr < 86400 or dep % 60 or arr % 60
                or k in result):
            raise ValueError("Invalid or duplicate queue key")
        result.add(k)
    if len(result) != 33:
        raise ValueError("Unexpected queue size")
    return result


def extract(z, queue):
    active = {d: active_services(z, date.fromisoformat(d)) for d in DAYS}
    numbers = {q[1] for q in queue}
    stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
    identities = {sid: station(s) for sid, s in stops.items()}
    routes = {r["route_id"]: r for r in rows(z, "routes.txt")}
    trips = {r["trip_id"]: r for r in rows(z, "trips.txt")
             if number(r["trip_id"]) in numbers
             and routes.get(r["route_id"], {}).get("route_type") == "2"}
    freq = {r["trip_id"] for r in rows(z, "frequencies.txt")}
    by_trip = defaultdict(list)
    for r in rows(z, "stop_times.txt"):
        if r["trip_id"] in trips:
            by_trip[r["trip_id"]].append(r)
    calendars = list(rows(z, "calendar.txt"))
    exceptions = [r for r in rows(z, "calendar_dates.txt")
                  if r["date"] in {d.replace("-", "") for d in DAYS}]
    agencies = {r["agency_id"]: r for r in rows(z, "agency.txt")}
    found = defaultdict(list)
    for tid, t in trips.items():
        if tid in freq:
            continue
        no, sid = number(tid), t["service_id"]
        seq = sorted(by_trip[tid], key=lambda r: int(r["stop_sequence"]))
        if len({r["stop_sequence"] for r in seq}) != len(seq):
            continue
        for ai, a in enumerate(seq):
            origin = identities.get(a["stop_id"])
            if not origin or a.get("pickup_type", "") not in ("", "0"):
                continue
            for bi in range(ai+1, len(seq)):
                b = seq[bi]
                dest = identities.get(b["stop_id"])
                if not dest or b.get("drop_off_type", "") not in ("", "0"):
                    continue
                dep, arr = seconds(a["departure_time"]), seconds(b["arrival_time"])
                for day in DAYS:
                    k = (day, no, origin, dest, dep, arr)
                    if k not in queue or sid not in active[day]:
                        continue
                    section = seq[ai:bi+1]
                    route = routes[t["route_id"]]
                    endpoints = [stops[a["stop_id"]], stops[b["stop_id"]]]
                    parent_rows = [stops.get(s["parent_station"]) for s in endpoints]
                    if any(p is None for p in parent_rows):
                        continue
                    found[k].append({
                        "trip": t, "route": route, "agency": agencies.get(route.get("agency_id")),
                        "stop_times": section,
                        "stops": [stops[x] for x in sorted({r["stop_id"] for r in section})],
                        "endpoint_parents": parent_rows,
                        "calendar": [r for r in calendars if r["service_id"] == sid],
                        "calendar_dates": [r for r in exceptions if r["service_id"] == sid
                                           and r["date"] == day.replace("-", "")],
                    })
    station_ids = {sid for sid, name in identities.items() if name} | {p for _, p in STATIONS.values()}
    transfer_context = {name: [r for r in rows(z, name+".txt")
                         if r.get("from_stop_id") in station_ids and r.get("to_stop_id") in station_ids]
                        for name in ("transfers", "pathways")}
    results = [{"key": list(k), "status": "unique" if len(found[k]) == 1 else
                "ambiguous" if found[k] else "not_found", "captures": found[k]}
               for k in sorted(queue)]
    return results, transfer_context


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    queue = load_queue(json.loads(QUEUE.read_text(encoding="utf-8")))
    url, source = SOURCES["fluo_integrated"]
    data, final = download_feed("fluo_integrated", source=(url, source))
    digest = hashlib.sha256(data).hexdigest()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        check_archive(z, "fluo_integrated")
        final = validate_batch_source("fluo_integrated", final, z)
        result, transfers = extract(z, queue)
    report = {"schema_version": 1, "source_url": source, "download_url": url,
              "final_url": final, "archive_sha256": digest,
              "same_archive_as_base04a": digest == PREVIOUS_SHA,
              "retrieved_at": datetime.now(timezone.utc).isoformat(),
              "rows": result, "transfer_context": transfers,
              "admitted_count": 0, "valid_for_2027": False,
              "independent_corroboration": False, "return_verified": False}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("BASE04E_FLUO", json.dumps({"same_archive": report["same_archive_as_base04a"],
          "sha256": digest, "counts": {s: sum(r["status"] == s for r in result)
          for s in ("unique", "ambiguous", "not_found")},
          "matched": [r["key"] for r in result if r["status"] == "unique"]}), flush=True)


if __name__ == "__main__":
    main()
