"""DATA55: bounded railway source collection for priority bases, candidate-only."""
import argparse
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_crossfeed_candidates import (
    HUBS, calendar_metadata, hub_mapping, join_segments, scan_segments, stable_final_url,
)
from tools.data37_gtfs_candidates import check_archive, collect, download_feed, rows
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect
from tools.data54_alsace_gap_scan import SPECS as EXISTING

DAYS = (dt.date(2026, 12, 19), dt.date(2026, 12, 20))
SPECS = {k: EXISTING[k] for k in ("basel", "mulhouse", "strasbourg",
    "colmar", "selestat", "belfort", "bern", "spiez", "kandersteg")}
SPECS["saverne"] = ("87212225", "8721222", ("Saverne",),
    "https://www.garesetconnexions.sncf/fr/gares-services/saverne")
SCOPE = {("basel", "saverne"), ("belfort", "saverne"), ("belfort", "selestat"),
         ("selestat", "kandersteg"), ("kandersteg", "selestat"),
         ("saverne", "kandersteg"), ("kandersteg", "saverne")}
TARGETS = {b for a, b in SCOPE}
WINDOW = (6*3600, 24*3600)


def retain(z, candidates, feed, day, mapping):
    ids = {leg["trip_id"] for c in candidates for leg in c["legs"]
           if leg.get("feed", feed) == feed}
    trips = [r for r in rows(z, "trips.txt") if r["trip_id"] in ids]
    if {r["trip_id"] for r in trips} != ids:
        raise ValueError("Trip identity not retained")
    stop_times = [r for r in rows(z, "stop_times.txt") if r["trip_id"] in ids]
    stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
    selected = {r["stop_id"] for r in stop_times}
    parents = {stops[s].get("parent_station") for s in selected} - {None, ""}
    services = {r["service_id"] for r in trips}
    routes = {r["route_id"] for r in trips}
    return {"trips": trips, "stop_times": stop_times,
            "stops": [stops[s] for s in sorted(selected | parents) if s in stops],
            "routes": [r for r in rows(z, "routes.txt") if r["route_id"] in routes],
            "calendar": [r for r in rows(z, "calendar.txt") if r["service_id"] in services],
            "calendar_dates": [r for r in rows(z, "calendar_dates.txt")
                if r["service_id"] in services and r["date"] == day.strftime("%Y%m%d")],
            "frequencies": [r for r in rows(z, "frequencies.txt") if r["trip_id"] in ids],
            "transfer_rules": [r for r in rows(z, "transfers.txt")
                if mapping.get(r.get("from_stop_id")) in SPECS and
                   mapping.get(r.get("from_stop_id")) == mapping.get(r.get("to_stop_id"))]}


def scan(feed):
    source = SOURCES[feed]
    raw, final = download_feed(feed, source=source)
    digest = hashlib.sha256(raw).hexdigest()
    if not verified_redirect(feed, final) or digest != PINNED[feed]:
        raise ValueError("Unexpected pinned archive identity")
    result = {"feed": feed, "source_url": source[1], "archive_url": source[0],
              "download_url": stable_final_url(final), "sha256": digest,
              "retrieved_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "samples": [], "promotion_count": 0}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        mapping = hub_mapping(feed, {r["stop_id"]: r for r in rows(z, "stops.txt")}, hub_specs=SPECS)
        for day in DAYS:
            cal = calendar_metadata(z, day)
            if not cal["date_covered"] or not cal["active_services"]:
                raise ValueError("Sample date not covered")
            scan = scan_segments(z, feed, day, SCOPE, hub_specs=SPECS,
                                 rail_targets=TARGETS, departure_window=WINDOW)
            if feed == "sncf":
                same_scope = {p for p in SCOPE if "kandersteg" not in p}
                # Same exact stop ID, no unreviewed transfer between platforms.
                candidates, stats = collect(z, day, same_scope, rail_only=True,
                    max_transfers=2, station_matches=mapping, endpoint_aliases={},
                    include_metadata=True, departure_window=(12*3600, 22*3600))
                scan["regional_candidates"] = candidates
                scan["regional_source_rows"] = retain(z, candidates, feed, day, mapping)
            result["samples"].append(scan)
    return result


def join(reports):
    if len(reports) != 2 or {r["feed"] for r in reports} != {"sncf", "swiss"}:
        raise ValueError("Both reviewed feeds required")
    for r in reports:
        if r["sha256"] != PINNED[r["feed"]] or r["source_url"] != SOURCES[r["feed"]][1]:
            raise ValueError("Unreviewed source")
    result = {"scope": sorted(SCOPE), "promotion_count": 0, "valid_for_2027": False,
              "limitations": ["Kandersteg station, not lake", "bounded search, not absence proof",
                              "candidate only; original source rows require review"], "samples": []}
    for day in DAYS:
        scans = [next(s for s in r["samples"] if s["service_date"] == day.isoformat()) for r in reports]
        candidates = join_segments(scans, SCOPE, day, hub_specs=SPECS,
                                    rail_targets=TARGETS, departure_window=WINDOW)
        regional = next(s for s in scans if s["feed"] == "sncf")["regional_candidates"]
        if any((c["base_id"], c["destination_id"]) not in SCOPE or c.get("promoted", False)
               or c["return_verified"] or c["valid_for_2027"] for c in candidates + regional):
            raise ValueError("Out-of-scope candidate")
        result["samples"].append({"date": day.isoformat(), "crossfeed_candidates": candidates,
                                   "regional_candidates": regional})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--feed", choices=("sncf", "swiss"))
    mode.add_argument("--inputs", type=Path)
    args = p.parse_args()
    result = scan(args.feed) if args.feed else join(
        [json.loads(f.read_text()) for f in sorted(args.inputs.rglob("data55-segments-*.json"))])
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for s in result["samples"]:
        print("DATA55", s.get("date", s.get("service_date")),
              "segments", len(s.get("segments", [])))
        for c in s.get("regional_candidates", []) + s.get("crossfeed_candidates", []):
            print(c["base_id"], c["destination_id"], c["duration_seconds"], c["legs"])


if __name__ == "__main__":
    main()
