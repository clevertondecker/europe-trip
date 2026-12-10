"""DATA54 candidate-only source reconciliation for eight German pairs and Obernai.

Retain exact station/time intersections from archived German rail and Fluo
feeds. A matched public label is not proof of physical station identity;
review the retained parent, coordinates, route, permissions and calendar.
No production data writes or automatic admission.
"""
import argparse
from datetime import date, datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_gtfs_candidates import (
    BATCH_FEEDS, active_services, check_archive, download_feed, norm, rows,
    validate_batch_source,
)
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data50a_supplemental_rail import ARCHIVES, ARCHIVE_SHA256

DAY = date(2026, 12, 20)
# Exact scheduled times in the uploaded Transitous sample, not trip IDs.
SCOPE = {
    "germany_long": (
        ("ice279_offenburg", ("Offenburg Bahnhof", "Offenburg"), "12:31",
         ("Interlaken Ost",), "15:59"),
        ("ice279_karlsruhe", ("Karlsruhe Hauptbahnhof", "Karlsruhe Hbf"), "12:01",
         ("Interlaken Ost",), "15:59"),
        ("ice100_offenburg", ("Interlaken Ost",), "16:59",
         ("Offenburg Bahnhof", "Offenburg"), "20:26"),
        # Check the German half only, at the exact boundary times observed
        # in the Swiss retained ICE 279 / ICE 100 samples.
        ("ice279_offenburg_basel", ("Offenburg Bahnhof", "Offenburg"), "12:31",
         ("Basel Bad Bf", "Basel Badischer Bahnhof", "Basel SBB"), "13:48"),
        ("ice279_karlsruhe_basel", ("Karlsruhe Hauptbahnhof", "Karlsruhe Hbf"), "12:01",
         ("Basel Bad Bf", "Basel Badischer Bahnhof", "Basel SBB"), "13:48"),
        ("ice100_basel_offenburg", ("Basel Bad Bf", "Basel Badischer Bahnhof", "Basel SBB"), "19:16",
         ("Offenburg Bahnhof", "Offenburg"), "20:26"),
    ),
    "germany_regional": (
        ("rs4_kehl", ("Kehl Bahnhof", "Kehl"), "12:54",
         ("Strasbourg Bahnhof", "Strasbourg", "Strasbourg Gare Centrale"), "13:04"),
    ),
    "fluo_integrated": (
        ("ter831780", ("Obernai",), "16:34", ("Sélestat", "Selestat"), "17:05"),
        ("rs4_kehl", ("Kehl Bahnhof", "Kehl"), "12:54",
         ("Strasbourg Bahnhof", "Strasbourg", "Strasbourg Gare Centrale"), "13:04"),
        ("tram_d_kehl", ("Gare Centrale", "Strasbourg Gare Centrale"), "23:02",
         ("Kehl Bahnhof", "Kehl"), "23:26"),
    ),
}


def clock(value):
    if not isinstance(value, str):
        return ""
    parts = value.split(":")
    if len(parts) != 3 or parts[2] != "00":
        return ""
    return f"{int(parts[0]):02d}:{int(parts[1]):02d}"


def retain(z, feed):
    stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
    active = active_services(z, DAY)
    scopes = SCOPE[feed]
    wanted_names = {norm(n) for _, a, _, b, _ in scopes for n in (*a, *b)}
    named = {sid: norm(r["stop_name"]) for sid, r in stops.items()
             if norm(r["stop_name"]) in wanted_names}
    # Fluo railway names can be generic, so bind this exact reviewed
    # operator-specific station ID, not all stops called Gare.
    if feed == "fluo_integrated":
        for sid, label in (("SNCF:OCETrainTER87214288", "Obernai"),
                           ("SNCF:OCETrainTER87214056", "Sélestat")):
            if sid in stops:
                named[sid] = norm(label)
    wanted_clocks = {t for _, _, a, _, b in scopes for t in (a, b)}
    hits = {}
    for row in rows(z, "stop_times.txt"):
        if row["stop_id"] not in named:
            continue
        if not wanted_clocks.intersection(
                (clock(row.get("arrival_time")), clock(row.get("departure_time")))):
            continue
        hits.setdefault(row["trip_id"], []).append(row)
    trips = {r["trip_id"]: r for r in rows(z, "trips.txt")
             if r["trip_id"] in hits and r["service_id"] in active}
    matches = []
    for key, origins, dep, destinations, arr in scopes:
        a_names, b_names = set(map(norm, origins)), set(map(norm, destinations))
        for tid in trips:
            for a in hits[tid]:
                if named[a["stop_id"]] not in a_names or clock(a["departure_time"]) != dep:
                    continue
                for b in hits[tid]:
                    if (named[b["stop_id"]] in b_names and clock(b["arrival_time"]) == arr
                            and int(a["stop_sequence"]) < int(b["stop_sequence"])):
                        matches.append({"candidate_id": key, "trip_id": tid,
                                        "origin": a, "destination": b})
    ids = {m["trip_id"] for m in matches}
    if len(ids) > 100:
        raise ValueError("Too many matching trips; narrow review")
    selected_trips = [trips[t] for t in sorted(ids)]
    services = {t["service_id"] for t in selected_trips}
    route_ids = {t["route_id"] for t in selected_trips}
    times = [r for r in rows(z, "stop_times.txt") if r["trip_id"] in ids]
    stop_ids = {r["stop_id"] for r in times}
    parents = {stops[s].get("parent_station") for s in stop_ids} - {None, ""}
    endpoints = {m[k]["stop_id"] for m in matches for k in ("origin", "destination")}
    transfer_ids = endpoints | {stops[s].get("parent_station") for s in endpoints}
    return {
        "matches": matches, "unmatched": sorted({s[0] for s in scopes}
                                               - {m["candidate_id"] for m in matches}),
        "trips": selected_trips, "stop_times": times,
        "stops": [stops[s] for s in sorted(stop_ids | parents) if s in stops],
        "routes": [r for r in rows(z, "routes.txt") if r["route_id"] in route_ids],
        "calendar": [r for r in rows(z, "calendar.txt") if r["service_id"] in services],
        "calendar_dates": [r for r in rows(z, "calendar_dates.txt")
                           if r["service_id"] in services and r["date"] == DAY.strftime("%Y%m%d")],
        "frequencies": [r for r in rows(z, "frequencies.txt") if r["trip_id"] in ids],
        "transfer_rules": [r for r in rows(z, "transfers.txt")
                           if r.get("from_stop_id") in transfer_ids
                           and r.get("to_stop_id") in transfer_ids],
        "pathways": [r for r in rows(z, "pathways.txt")
                     if r.get("from_stop_id") in transfer_ids
                     and r.get("to_stop_id") in transfer_ids],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=tuple(SCOPE), required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    feed = args.feed
    source = BATCH_FEEDS[feed] if feed == "fluo_integrated" else ARCHIVES[feed]
    raw, final = download_feed(feed, source=source)
    digest = hashlib.sha256(raw).hexdigest()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        if feed == "fluo_integrated":
            validate_batch_source(feed, final, z)
        elif stable_final_url(final) != source[0] or digest != ARCHIVE_SHA256[feed]:
            raise ValueError("Unexpected pinned German archive")
        cal = calendar_metadata(z, DAY)
        result = retain(z, feed) if cal["date_covered"] and cal["active_services"] else {
            "matches": [], "unmatched": [s[0] for s in SCOPE[feed]],
            "status": "calendar_inconclusive"}
    result.update(feed=feed, source_url=source[1], archive_sha256=digest,
                  download_url=stable_final_url(final), calendar_coverage=cal,
                  retrieved_at=datetime.now(timezone.utc).isoformat(),
                  service_date=DAY.isoformat(), promotion_count=0, valid_for_2027=False)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("DATA54 source review", feed, len(result["matches"]), result["unmatched"])


if __name__ == "__main__":
    main()
