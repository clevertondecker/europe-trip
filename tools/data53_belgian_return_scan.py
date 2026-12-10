"""DATA53 Belgium / France directed candidate segments, no production writes.

Belgian producer's dated archive is mirrored by Mobility Database. The mirror
is not independent confirmation. First collection records digest; no admission.
"""
import argparse
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_gtfs_candidates import check_archive, collect, download_feed, norm, rows
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect
from tools.data50a_supplemental_rail import ARCHIVES, ARCHIVE_SHA256

BELGIAN = ("https://files.mobilitydatabase.org/mdb-3677/mdb-3677-202612100137/mdb-3677-202612100137.zip",
           "https://mobilitydatabase.org/feeds/gtfs/mdb-3677")
BELGIAN_SHA256 = "f92baf77c73552fa4d6b78a3dc1e264f29f6aa47f3ea548212fe97adfb3f9ab1"
DAYS = (dt.date(2026, 12, 19), dt.date(2026, 12, 20))
# Exact labels only for discovery. Keep original stop/parent IDs for review.
# Never combine Lille Flandres/Europe, Paris Nord/Est, Brussels Central/Midi.
ALIASES = {
    "bruges_be": ["Brugge", "Bruges", "Brugge / Bruges"],
    "brussels_midi": ["Bruxelles-Midi", "Brussel-Zuid", "Bruxelles Midi", "Bruxelles-Midi / Brussel-Zuid", "Brussel-Zuid / Bruxelles-Midi"],
    "gent": ["Gent-Sint-Pieters", "Gent Sint Pieters", "Gent St Pieters", "Gand-Saint-Pierre", "Gand Saint Pierre", "Gand-Saint-Pierre / Gent-Sint-Pieters"],
    "luxembourg_city": ["Luxembourg", "Luxembourg Gare", "Luxembourg (Gare)", "Luxembourg, Gare Centrale", "Luxembourg, Gare", "Luxembourg (LU)"],
    "lille_europe": ["Lille Europe", "Lille-Europe"],
    "lille_flandres": ["Lille Flandres", "Lille-Flandres"],
    "strasbourg": ["Strasbourg", "Strasbourg Gare Centrale"],
    "colmar": ["Colmar"],
    "metz": ["Metz", "Metz Ville", "Metz-Ville"],
    "mulhouse": ["Mulhouse", "Mulhouse Ville"],
    "thionville": ["Thionville"],
    "arlon": ["Arlon"],
    "namur": ["Namur"],
    "paris_est": ["Paris Est", "Paris-Est"],
    "paris_nord": ["Paris Nord", "Paris-Nord"],
}
HUBS = {
    ("bruges_be", h) for h in ("brussels_midi", "gent", "lille_europe", "lille_flandres", "luxembourg_city", "namur", "arlon")
} | {
    ("gent", h) for h in ("brussels_midi", "lille_europe", "lille_flandres", "luxembourg_city", "namur", "arlon")
} | {
    ("brussels_midi", h) for h in ("luxembourg_city", "namur", "arlon", "strasbourg", "colmar", "metz", "mulhouse", "paris_nord")
} | {
    ("namur", "luxembourg_city"), ("arlon", "luxembourg_city"),
    ("luxembourg_city", "metz"), ("luxembourg_city", "thionville"),
    ("luxembourg_city", "strasbourg"), ("luxembourg_city", "colmar"),
    ("thionville", "metz"), ("strasbourg", "colmar"), ("strasbourg", "metz"),
    ("mulhouse", "colmar"), ("mulhouse", "metz"), ("paris_est", "colmar"), ("paris_est", "metz"),
    ("lille_europe", "strasbourg"), ("lille_europe", "colmar"), ("lille_europe", "metz"),
    ("lille_flandres", "strasbourg"), ("lille_flandres", "metz"),
}
# Two return targets only; no unrelated expansion.
WINDOW = (6*3600, 24*3600)


def scan(feed):
    source = {"sncb": BELGIAN, "sncf": SOURCES["sncf"],
              "luxembourg": ARCHIVES["luxembourg"]}[feed]
    data, final = download_feed(feed, source=source)
    digest = hashlib.sha256(data).hexdigest()
    if feed == "sncf":
        if not verified_redirect(feed, final) or digest != PINNED[feed]:
            raise ValueError("Unexpected pinned SNCF archive")
    else:
        expected = BELGIAN_SHA256 if feed == "sncb" else ARCHIVE_SHA256["luxembourg"]
        if stable_final_url(final) != source[0] or digest != expected:
            raise ValueError("Unexpected archive redirect or digest")
    result = {"feed": feed, "source_url": source[1], "archive_url": source[0],
              "final_url": stable_final_url(final), "sha256": digest,
              "retrieved_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "scope": sorted(HUBS), "promotion_count": 0, "samples": []}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        check_archive(z, feed)
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        matches = {}
        for sid, stop in stops.items():
            names = {h for h, names in ALIASES.items() if norm(stop["stop_name"]) in {norm(n) for n in names}}
            if len(names) == 1:
                matches[sid] = next(iter(names))
        result["station_candidates"] = [
            {"stop_id": sid, "hub": h, "name": stops[sid]["stop_name"],
             "parent_station": stops[sid].get("parent_station"), "location_type": stops[sid].get("location_type")}
            for sid, h in sorted(matches.items())]
        result["station_label_diagnostics"] = sorted({r["stop_name"] for r in stops.values()
            if any(part in norm(r["stop_name"]) for part in ("luxembourg", "gand", "gent", "brug", "arlon"))})[:500]
        for day in DAYS:
            cal = calendar_metadata(z, day)
            if not cal["date_covered"] or not cal["active_services"]:
                raise ValueError("Sample date not covered")
            segments = []
            def observe(a, b, leg):
                segments.append({"origin_id": a, "destination_id": b, **leg})
                if len(segments) > 50000:
                    raise ValueError("Segment limit exceeded")
            _, stats = collect(z, day, HUBS, max_transfers=0, rail_only=True,
                                direct_observer=observe, station_matches=matches,
                                endpoint_aliases={}, departure_window=WINDOW)
            # Retain factual source rows of precisely the candidate segments,
            # not inferred service dates from trip ID suffixes.
            trips = {r["trip_id"] for r in segments}
            ends = {(r["trip_id"], r[side + "_stop_id"], r[side + "_stop_sequence"])
                    for r in segments for side in ("origin", "destination")}
            trip_rows = [r for r in rows(z, "trips.txt") if r["trip_id"] in trips]
            times = [r for r in rows(z, "stop_times.txt") if r["trip_id"] in trips
                     and (r["trip_id"], r["stop_id"], int(r["stop_sequence"])) in ends]
            if len(trip_rows) != len(trips) or len(times) != len(ends):
                raise ValueError("Candidate source rows not reproduced")
            service_ids = {r["service_id"] for r in trip_rows}
            route_ids = {r["route_id"] for r in trip_rows}
            selected = {sid for _, sid, _ in ends}
            parents = {stops[sid].get("parent_station") for sid in selected} - {"", None}
            proof = {"trips": trip_rows, "stop_times": times,
                     "stops": [stops[sid] for sid in sorted(selected | parents) if sid in stops],
                     "routes": [r for r in rows(z, "routes.txt") if r["route_id"] in route_ids],
                     "calendar": [r for r in rows(z, "calendar.txt") if r["service_id"] in service_ids],
                     "calendar_dates": [r for r in rows(z, "calendar_dates.txt")
                         if r["service_id"] in service_ids and r["date"] == day.strftime("%Y%m%d")],
                     "frequencies": [r for r in rows(z, "frequencies.txt") if r["trip_id"] in trips],
                     "transfer_rules": [r for r in rows(z, "transfers.txt")
                         if matches.get(r.get("from_stop_id")) is not None and
                         matches.get(r.get("from_stop_id")) == matches.get(r.get("to_stop_id"))]}
            result["samples"].append({"service_date": day.isoformat(), "calendar": cal,
                                      "segments": segments, "stats": stats, "source_rows": proof})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=("sncb", "sncf", "luxembourg"), required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    report = scan(args.feed)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("DATA53_BELGIAN_SEGMENTS", json.dumps({"feed": args.feed, "sha256": report["sha256"],
          "stations": len(report["station_candidates"]),
          "samples": [{"date": s["service_date"], "segments": len(s["segments"])} for s in report["samples"]],
          "promotion_count": 0}))


if __name__ == "__main__":
    main()
