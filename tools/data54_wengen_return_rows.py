"""Retain exact official SNCF TER 96250 source rows for DATA54 return review.

The reviewed DATA53 Swiss chain and transfer at Basel are reused only after
matching the same pinned SNCF feed. No automatic admission or routing.
"""
import argparse
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_gtfs_candidates import check_archive, download_feed, rows
from tools.data37_crossfeed_candidates import stable_final_url, calendar_metadata
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect
from tools.data53_review_return_rows import TER50

DAY = dt.date(2026, 12, 20)
STATIONS = {"StopPoint:OCETrain TER-85000109": "basel",
            "StopPoint:OCETrain TER-87182063": "mulhouse",
            "StopPoint:OCETrain TER-87182014": "colmar",
            "StopPoint:OCETrain TER-87212027": "strasbourg"}


def retain(z):
    trips = [r for r in rows(z, "trips.txt") if r["trip_id"] == TER50]
    if len(trips) != 1:
        raise ValueError("Expected exact reviewed TER trip")
    trip = trips[0]
    times = [r for r in rows(z, "stop_times.txt") if r["trip_id"] == TER50]
    stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
    selected = {t["stop_id"] for t in times}
    parents = {stops[s].get("parent_station") for s in selected} - {None, ""}
    return {"trip": trip, "stop_times": sorted(times, key=lambda r: int(r["stop_sequence"])),
            "stops": [stops[s] for s in sorted(selected | parents) if s in stops],
            "routes": [r for r in rows(z, "routes.txt") if r["route_id"] == trip["route_id"]],
            "calendar": [r for r in rows(z, "calendar.txt") if r["service_id"] == trip["service_id"]],
            "calendar_dates": [r for r in rows(z, "calendar_dates.txt")
                               if r["service_id"] == trip["service_id"] and r["date"] == DAY.strftime("%Y%m%d")],
            "frequencies": [r for r in rows(z, "frequencies.txt") if r["trip_id"] == TER50],
            "transfer_rules": [r for r in rows(z, "transfers.txt")
                               if r.get("from_stop_id") in selected | parents
                               and r.get("to_stop_id") in selected | parents],
            "expected_station_ids": STATIONS,
            "matched_station_ids": sorted(set(STATIONS) & selected)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    feed = "sncf"
    raw, final = download_feed(feed, source=SOURCES[feed])
    digest = hashlib.sha256(raw).hexdigest()
    if not verified_redirect(feed, final) or digest != PINNED[feed]:
        raise ValueError("Unexpected feed redirect or digest; review new source separately")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        cal = calendar_metadata(z, DAY)
        if not cal["date_covered"] or not cal["active_services"]:
            raise ValueError("Date not covered")
        result = retain(z)
    result.update({"feed": feed, "feed_sha256": digest, "source_url": SOURCES[feed][1],
                   "download_url": stable_final_url(final), "service_date": DAY.isoformat(),
                   "promotion_count": 0, "valid_for_2027": False})
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DATA54_TER50", json.dumps({"matched_station_ids": result["matched_station_ids"],
                                     "promotion_count": 0}))


if __name__ == "__main__":
    main()
