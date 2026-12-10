"""DATA54: retain original dated rows for conservative Alsace to Jungfrau samples.

Pilot Transitous identified a faster route; retain only actual official archive
rows to evaluate an alternative with >=20-minute transfers. No promotion.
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
TRIPS = {
    "sncf": {"OCESN96209F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::87212027:85000109:6:908:20261220"},
    "swiss": {".ojp-91-61-A.1.TA.61.j27", ".ojp-91-62.1.TA.15.j27"},
}


def retain(z, feed):
    stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
    mapping = hub_mapping(feed, stops, hub_specs=SPECS)
    trips = [r for r in rows(z, "trips.txt") if r["trip_id"] in TRIPS[feed]]
    if {r["trip_id"] for r in trips} != TRIPS[feed] or len(trips) != len(TRIPS[feed]):
        raise ValueError("Exact target trips not reproduced")
    if feed == "swiss":
        # Retain rack railway candidates after R62 159 arrival 12:26 plus
        # conservative 20-minute allowance. Calendar and permissions are
        # reviewed individually, not inferred from the trip ID.
        rack_trips = {r["trip_id"]: r for r in rows(z, "trips.txt")
                      if r.get("route_id") == "93-63-j27-1"}
        possible = set()
        for r in rows(z, "stop_times.txt"):
            if (r["trip_id"] in rack_trips and mapping.get(r["stop_id"]) == "lauterbrunnen"
                    and "12:46:00" <= r["departure_time"] <= "14:00:00"):
                possible.add(r["trip_id"])
        trips += [rack_trips[t] for t in sorted(possible)]
    ids = {r["trip_id"] for r in trips}
    times = [r for r in rows(z, "stop_times.txt") if r["trip_id"] in ids]
    services = {r["service_id"] for r in trips}
    routes = {r["route_id"] for r in trips}
    selected = {r["stop_id"] for r in times}
    parents = {stops[s].get("parent_station") for s in selected} - {None, ""}
    hubs = {"basel", "interlaken_ost", "lauterbrunnen"}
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
            "endpoint_mapping": {s: mapping[s] for s in sorted(selected) if s in mapping}}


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
