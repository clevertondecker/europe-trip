"""DATA52: bounded, advisory Vianden and Brussels rail corridor extraction."""
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
from urllib.parse import urlsplit
import zipfile
import argparse

from tools.data37_crossfeed_candidates import calendar_metadata, offset_seconds, stable_final_url
from tools.data37_gtfs_candidates import (
    check_archive, collect, download_feed, rows, near_stop, norm,
)
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect

DAYS = (dt.date(2026, 12, 19), dt.date(2026, 12, 20))
LU_SOURCE = (
    "https://download.data.public.lu/resources/horaires-et-arrets-des-transport-publics-gtfs/20261210-082335/gtfs-20261209-20270702.zip",
    "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/",
)
EUROSTAR_SOURCE = (
    "https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/82199/82199.20261210.062222.159864.zip",
    "https://transport.data.gouv.fr/resources/82199",
)
EUROSTAR_PAIRS = {("amsterdam", "brussels")}
LU_PAIRS = {("vianden", "ettelbruck"), ("ettelbruck", "luxembourg_city")}
FR_PAIRS = {("luxembourg_city", "metz"), ("luxembourg_city", "strasbourg"),
            ("luxembourg_city", "mulhouse"), ("metz", "strasbourg"),
            ("metz", "mulhouse"), ("strasbourg", "mulhouse"),
            ("brussels", "strasbourg"), ("brussels", "mulhouse")}
# Candidate labels and approximate station centres; NOT an admission registry.
LABELS = {
    "amsterdam": ["Amsterdam Centraal", "Amsterdam Central", "Amsterdam CS"],
    "vianden": ["Vianden, Gare", "Vianden Gare"],
    "ettelbruck": ["Ettelbruck", "Ettelbruck, Gare", "Ettelbruck, Gare routière",
                   "Ettelbruck, Gare routière Quai C"],
    "luxembourg_city": ["Luxembourg", "Luxembourg, Gare", "Luxembourg, Gare Centrale",
                        "Luxembourg, Gare centrale"],
    "metz": ["Metz", "Metz Ville"],
    "strasbourg": ["Strasbourg", "Strasbourg Ville"],
    "mulhouse": ["Mulhouse", "Mulhouse Ville"],
    "brussels": ["Bruxelles-Midi / Brussel-Zuid", "Bruxelles Midi", "Bruxelles-Midi",
                 "Brussel-Zuid", "Bruxelles-Midi/Brussel-Zuid"],
}
CENTRES = {
    "amsterdam": (52.379, 4.900, .012),
    "vianden": (49.933, 6.208, .025), "ettelbruck": (49.8472, 6.1067, .008),
    "luxembourg_city": (49.599969, 6.134240, .008),
    "metz": (49.109, 6.177, .012), "strasbourg": (48.58511, 7.733882, .012),
    "mulhouse": (47.742691, 7.34316, .012), "brussels": (50.8357, 4.336, .012),
}

def endpoint_allowed(ident, stop):
    return (stop.get("location_type") in ("0", "", None)
            and near_stop(stop, *CENTRES[ident]))

def is_rail(kind):
    return kind == "2" or (kind.isdigit() and 100 <= int(kind) <= 117)

def scan(feed):
    source = LU_SOURCE if feed == "luxembourg" else EUROSTAR_SOURCE if feed == "eurostar" else SOURCES["sncf"]
    raw, final = download_feed(feed, source=source)
    digest = hashlib.sha256(raw).hexdigest()
    if feed in ("luxembourg", "eurostar"):
        if stable_final_url(final) != source[0]:
            raise ValueError("Unexpected fixed archive redirect")
    elif not verified_redirect("sncf", final) or digest != PINNED["sncf"]:
        raise ValueError("Unexpected SNCF archive identity")
    scope = LU_PAIRS if feed == "luxembourg" else EUROSTAR_PAIRS if feed == "eurostar" else FR_PAIRS
    ids = {key for p in scope for key in p}
    report = {"feed": feed, "source_url": source[1], "archive_url": source[0],
              "download_url": stable_final_url(final), "sha256": digest,
              "retrieved_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "scope": sorted(scope), "samples": [], "promotion_count": 0}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        report["stop_discovery"] = [s for s in stops.values()
                                    if any(norm(s["stop_name"]).startswith(norm(k)) for k in
                                           ("Vianden", "Ettelbruck", "Luxembourg, Gare", "Bruxelles-Midi", "Brussel-Zuid", "Amsterdam"))
                                    and any(near_stop(s, *CENTRES[k]) for k in ids)]
        if len(report["stop_discovery"]) > 1000:
            raise ValueError("Stop discovery exceeds bound")
        for day in DAYS:
            calendar = calendar_metadata(z, day)
            if not calendar["date_covered"] or not calendar["active_services"]:
                raise ValueError("Date not covered by active services")
            legs = []
            def observe(origin, dest, leg):
                if feed == "luxembourg":
                    if origin == "vianden":
                        kind = leg["route_type"]
                        is_bus = (kind == "3" or (kind.isdigit() and
                                  (200 <= int(kind) <= 209 or 700 <= int(kind) <= 711 or int(kind) == 714)))
                        if leg.get("route_short_name") != "181" or not is_bus:
                            return
                    elif not is_rail(leg["route_type"]):
                        return
                legs.append({"origin_id": origin, "destination_id": dest, **leg})
            _, stats = collect(z, day, scope, max_transfers=0,
                               rail_only=(feed != "luxembourg"), public_only=True,
                               endpoint_aliases={k: LABELS[k] for k in ids},
                               endpoint_filter=endpoint_allowed,
                               direct_observer=observe,
                               departure_window=(6*3600 if feed == "eurostar" else 12*3600, 86400))
            if len(legs) > 2000:
                raise ValueError("Segment limit exceeded")
            trips = {l["trip_id"] for l in legs}
            endpoints = {(l["trip_id"], l[side + "_stop_id"], l[side + "_stop_sequence"])
                         for l in legs for side in ("origin", "destination")}
            stop_ids = {s for _, s, _ in endpoints}
            stop_ids |= {stops[s].get("parent_station") for s in list(stop_ids)} - {"", None}
            trip_rows = [r for r in rows(z, "trips.txt") if r["trip_id"] in trips]
            services = {r["service_id"] for r in trip_rows}
            routes = {r["route_id"] for r in trip_rows}
            retained_times = [r for r in rows(z, "stop_times.txt")
                              if r["trip_id"] in trips and
                              (r["trip_id"], r["stop_id"], int(r["stop_sequence"])) in endpoints]
            if len(retained_times) != len(endpoints) or len(trip_rows) != len(trips):
                raise ValueError("Incomplete raw endpoint capture")
            transfer_rules = [r for r in rows(z, "transfers.txt")
                              if r.get("from_stop_id") in stop_ids and r.get("to_stop_id") in stop_ids]
            report["samples"].append({
                "date": day.isoformat(), "calendar": calendar,
                "utc_offset_seconds": offset_seconds(z, day),
                "status": "candidate_segments_only" if legs else "inconclusive_no_segments",
                "stats": stats, "segments": sorted(legs, key=lambda l: (
                    l["origin_id"], l["destination_id"], l["departure_seconds"], l["arrival_seconds"])),
                "raw_rows": {"trips": trip_rows, "stop_times": retained_times,
                             "routes": [r for r in rows(z, "routes.txt") if r["route_id"] in routes],
                             "stops": [stops[s] for s in sorted(stop_ids) if s in stops],
                             "calendars": [r for r in rows(z, "calendar.txt") if r["service_id"] in services],
                             "exceptions": [r for r in rows(z, "calendar_dates.txt")
                                            if r["service_id"] in services and r["date"] == day.strftime("%Y%m%d")],
                             "frequency_templates": [r for r in rows(z, "frequencies.txt") if r["trip_id"] in trips],
                             "transfer_rules": transfer_rules},
            })
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=("luxembourg", "sncf", "eurostar"), required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    result = scan(args.feed)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("DATA52_INTERNATIONAL_SEGMENTS", json.dumps({
        "feed": args.feed, "sha256": result["sha256"],
        "samples": [{"date": s["date"], "status": s["status"],
                     "segments": len(s["segments"])} for s in result["samples"]],
        "promotion_count": 0}))
