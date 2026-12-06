"""DATA49B: one-off offline research with archived feeds, never admission."""
import argparse
import datetime as dt
import hashlib
import io
import json
import zipfile
from pathlib import Path

from tools.data37_gtfs_candidates import (
    batch_aliases, batch_endpoint_allowed, check_archive, collect, download_feed,
    reviewed_endpoint_matches, reviewed_transfer_links, rows,
)
from tools.data37_crossfeed_candidates import calendar_metadata, offset_seconds, stable_final_url

DAY = dt.date(2026, 12, 6)
ARCHIVES = {
    "sncf": (
        "https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/83582/83582.20261205.003351.187084.zip",
        "https://transport.data.gouv.fr/datasets/horaires-sncf",
    ),
    "fluo_integrated": (
        "https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/83634/83634.20261205.061533.488989.zip",
        "https://transport.data.gouv.fr/datasets/agregat-des-reseaux-urbains-et-interurbains-en-region-grand-est",
    ),
}


def scope(feed):
    # Both directions explicitly requested; never infer one from the other.
    pairs = {
        ("strasbourg", "obernai"), ("mulhouse", "strasbourg"),
        ("mulhouse", "obernai"), ("colmar", "strasbourg"),
        ("colmar", "obernai"), ("selestat", "obernai"),
    } if feed == "sncf" else {
        ("colmar", "riquewihr"), ("mulhouse", "riquewihr"),
        ("strasbourg", "riquewihr"),
    }
    return pairs | {(b, a) for a, b in pairs}


def scan(feed, raw, final):
    requested, catalog = ARCHIVES[feed]
    if stable_final_url(final) != requested:
        raise ValueError("unexpected archive identity")
    pairs = scope(feed)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        calendar = calendar_metadata(z, DAY)
        report = {
            "source_url": catalog, "archive_url": requested,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "service_date": DAY.isoformat(), "calendar": calendar,
            "scope": [list(p) for p in sorted(pairs)],
            "status": "calendar_inconclusive", "candidates": [],
            "direct_samples": [], "promotion_count": 0,
            "limitations": [
                "06:00–20:00 departure window; later services not assessed",
                "best sampled duration, not an exhaustive or operational route",
                "20-minute minimum transfer hypothesis, not guaranteed",
                "exact stop IDs retained; alias matches still need endpoint review",
                "no inferred cross-feed transfer, no 2027 confirmation",
            ],
        }
        if not calendar["date_covered"] or not calendar["active_services"]:
            return report
        # Regional archive must contain the already-reviewed 816 route.
        if feed == "fluo_integrated" and not any(
            r.get("route_short_name") == "816" for r in rows(z, "routes.txt")
        ):
            raise ValueError("Fluo 816 absent in archive")
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        aliases = batch_aliases()
        samples = {}

        def observe(a, b, leg):
            # One earliest direct sample per morning/late-afternoon window,
            # preserving each exact endpoint pair rather than merging stops.
            departure = leg["departure_seconds"]
            window = "morning" if departure < 12 * 3600 else (
                "late" if departure >= 17 * 3600 else None)
            if window is None:
                return
            key = (a, b, window, leg["origin_stop_id"], leg["destination_stop_id"])
            old = samples.get(key)
            if old is None or departure < old["leg"]["departure_seconds"]:
                samples[key] = {"pair": [a, b], "window": window, "leg": leg}

        candidates, stats = collect(
            z, DAY, pairs, max_transfers=1, rail_only=feed == "sncf",
            direct_observer=observe, include_metadata=True, public_only=True,
            endpoint_aliases=aliases, endpoint_filter=batch_endpoint_allowed,
            station_matches=reviewed_endpoint_matches(feed, stops),
            transfer_links=reviewed_transfer_links(z, feed, stops),
        )
        report.update(status="candidate_only" if candidates else "no_sample",
                      candidates=candidates, direct_samples=[samples[k] for k in sorted(samples)],
                      utc_offset_seconds=offset_seconds(z, DAY), **stats)
        found = {(c["base_id"], c["destination_id"]) for c in candidates}
        report["unresolved_pairs"] = [list(p) for p in sorted(pairs-found)]
        return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed", required=True, choices=sorted(ARCHIVES))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    raw, final = download_feed(args.feed, source=ARCHIVES[args.feed])
    report = scan(args.feed, raw, final)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("DATA49B_GTFS", json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
