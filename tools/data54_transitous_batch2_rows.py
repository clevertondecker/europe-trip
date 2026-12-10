"""DATA54: candidate-only source retention for Transitous manual batch 2.

Match Swiss line and commercial service number, then check the sample calendar.
Trip IDs from another archive are not stable identifiers across snapshots.
"""
import argparse
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_gtfs_candidates import check_archive, download_feed, rows
from tools.data37_crossfeed_candidates import hub_mapping, calendar_metadata, stable_final_url
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect
from tools.data54_alsace_gap_scan import SPECS

DAY = date(2026, 12, 20)
# Same public service and route as manual batch 2. The first retention
# showed exact Transitous IDs pointing to different trips in our pinned feed.
# Use both identity fields, never a bare numeric label across all operators.
SWISS_SERVICES = {
    ("93-63-j27-1", "358"), ("93-63-j27-1", "360"),
    ("91-62-j27-1", "160"), ("91-62-j27-1", "162"),
    ("91-3-Y-j27-1", "100"), ("91-9-L-j27-1", "4231"),
    ("91-6-H-j27-1", "982"),
}
TRIPS = {"sncf": {"830447", "96209", "9234", "9896", "96242"},
         "swiss": SWISS_SERVICES}


def retain(z, feed):
    stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
    mapping = hub_mapping(feed, stops, hub_specs=SPECS)
    def number(row):
        if feed == "swiss":
            return (row["route_id"], row.get("trip_short_name"))
        import re
        match = re.match(r"^OCESN([0-9]+)F", row["trip_id"])
        return match.group(1) if match else None
    trips = [r for r in rows(z, "trips.txt") if number(r) in TRIPS[feed]]
    if feed == "swiss":
        # Sunday calendar and explicit exceptions in the pinned archive.
        date_key = DAY.strftime("%Y%m%d")
        services = {r["service_id"] for r in trips}
        active = {r["service_id"] for r in rows(z, "calendar.txt")
                  if r["service_id"] in services and r["start_date"] <= date_key <= r["end_date"]
                  and r["sunday"] == "1"}
        exceptions = [r for r in rows(z, "calendar_dates.txt")
                      if r["service_id"] in services and r["date"] == date_key]
        for e in exceptions:
            if e["exception_type"] == "1":
                active.add(e["service_id"])
            elif e["exception_type"] == "2":
                active.discard(e["service_id"])
            else:
                raise ValueError("Unexpected calendar exception")
        trips = [r for r in trips if r["service_id"] in active]
    if not trips or len(trips) > 200:
        raise ValueError("Unexpected number of matching services; narrow review")
    ids = {r["trip_id"] for r in trips}
    times = [r for r in rows(z, "stop_times.txt") if r["trip_id"] in ids]
    services = {r["service_id"] for r in trips}
    routes = {r["route_id"] for r in trips}
    selected = {r["stop_id"] for r in times}
    parents = {stops[s].get("parent_station") for s in selected} - {None, ""}
    hubs = {"basel", "interlaken_ost", "lauterbrunnen", "mulhouse", "spiez"}
    rules = [r for r in rows(z, "transfers.txt")
             if mapping.get(r.get("from_stop_id")) in hubs
             and mapping.get(r.get("from_stop_id")) == mapping.get(r.get("to_stop_id"))]
    return {"trips": trips, "stop_times": times,
            "stops": [stops[s] for s in sorted(selected | parents) if s in stops],
            "routes": [r for r in rows(z, "routes.txt") if r["route_id"] in routes],
            "calendar": [r for r in rows(z, "calendar.txt") if r["service_id"] in services],
            "calendar_dates": [r for r in rows(z, "calendar_dates.txt")
                               if r["service_id"] in services and r["date"] == DAY.strftime("%Y%m%d")],
            "frequencies": [r for r in rows(z, "frequencies.txt") if r["trip_id"] in ids],
            "transfer_rules": rules,
            "endpoint_mapping": {s: mapping[s] for s in sorted(selected) if s in mapping},
            "requested_identifiers": sorted(TRIPS[feed]),
            "missing_identifiers": sorted(TRIPS[feed] - {number(r) for r in trips})}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=tuple(TRIPS), required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    feed = args.feed
    raw, final = download_feed(feed, source=SOURCES[feed])
    digest = hashlib.sha256(raw).hexdigest()
    if not verified_redirect(feed, final) or digest != PINNED[feed]:
        raise ValueError("Pinned archive identity changed")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        cal = calendar_metadata(z, DAY)
        if not cal["date_covered"] or not cal["active_services"]:
            raise ValueError("Sample date unavailable")
        result = retain(z, feed)
    result.update(feed=feed, source_url=SOURCES[feed][1],
                  archive_sha256=digest, download_url=stable_final_url(final),
                  service_date=DAY.isoformat(), promotion_count=0, valid_for_2027=False)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DATA54 retained trips", len(result["trips"]))


if __name__ == "__main__":
    main()
