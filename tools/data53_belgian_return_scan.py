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
from urllib.parse import urlsplit
import zipfile

from tools.data37_gtfs_candidates import check_archive, collect, download_feed, norm, rows
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect

BELGIAN = ("https://files.mobilitydatabase.org/mdb-3677/mdb-3677-202612100137/mdb-3677-202612100137.zip",
           "https://mobilitydatabase.org/feeds/gtfs/mdb-3677")
DAYS = (dt.date(2026, 12, 19), dt.date(2026, 12, 20))
# Exact labels only for discovery. Keep original stop/parent IDs for review.
# Never combine Lille Flandres/Europe, Paris Nord/Est, Brussels Central/Midi.
ALIASES = {
    "bruges_be": ["Brugge", "Bruges", "Brugge / Bruges"],
    "brussels_midi": ["Bruxelles-Midi", "Brussel-Zuid", "Bruxelles Midi", "Bruxelles-Midi / Brussel-Zuid", "Brussel-Zuid / Bruxelles-Midi"],
    "gent": ["Gent-Sint-Pieters", "Gent Sint Pieters", "Gent St Pieters"],
    "luxembourg_city": ["Luxembourg", "Luxembourg Gare", "Luxembourg (Gare)"],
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
    ("gent", h) for h in ("brussels_midi", "lille_europe", "lille_flandres", "luxembourg_city", "namur")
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
WINDOW = (12*3600, 24*3600)


def scan(feed):
    source = BELGIAN if feed == "sncb" else SOURCES["sncf"]
    data, final = download_feed(feed, source=source)
    digest = hashlib.sha256(data).hexdigest()
    if feed == "sncf":
        if not verified_redirect(feed, final) or digest != PINNED[feed]:
            raise ValueError("Unexpected pinned SNCF archive")
    elif stable_final_url(final) != source[0]:
        raise ValueError("Unexpected Belgian archive redirect")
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
            result["samples"].append({"service_date": day.isoformat(), "calendar": cal,
                                      "segments": segments, "stats": stats})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=("sncb", "sncf"), required=True)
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
