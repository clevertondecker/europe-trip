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


# Fingerprints reproduced in advisory run 47672149513, not current live feeds.
ARCHIVE_SHA256 = {
    "sncf": "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350",
    "fluo_integrated": "0570bfb7105f78f925ac76fa09dbb6017c77ffada904e377f58ec54fdd3e2f83",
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
    digest = hashlib.sha256(raw).hexdigest()
    if digest != ARCHIVE_SHA256[feed]:
        raise ValueError("archive digest differs from retained pilot")
    pairs = scope(feed)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        calendar = calendar_metadata(z, DAY)
        report = {
            "source_url": catalog, "archive_url": requested,
            "sha256": digest,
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


# Exact TER stop identities observed in the retained SNCF archive, not global aliases.
PILOT_STOPS = {
    "mulhouse": "StopPoint:OCETrain TER-87182063",
    "colmar": "StopPoint:OCETrain TER-87182014",
    "strasbourg": "StopPoint:OCETrain TER-87212027",
    "obernai": "StopPoint:OCETrain TER-87214288",
}


def compare_pilot(report):
    """Offline, sample-duration sensitivity only; not a REC11 admission or itinerary."""
    if (report.get("service_date") != DAY.isoformat()
            or report.get("archive_url") != ARCHIVES["sncf"][0]
            or report.get("source_url") != ARCHIVES["sncf"][1]
            or report.get("sha256") != ARCHIVE_SHA256["sncf"]
            or report.get("reference_kind") != "archived_GTFS_candidate_only"
            or not report.get("calendar", {}).get("date_covered")
            or not report["calendar"].get("active_services")):
        raise ValueError("incompatible pilot source/date")
    times = {}
    for obs in report["observations"]:
        pair = obs["origin"], obs["destination"]
        legs = obs["legs"]
        if (pair[0] not in PILOT_STOPS or pair[1] not in PILOT_STOPS
                or pair[0] == pair[1] or pair in times or len(legs) not in (1, 2)
                or len({leg["trip_id"] for leg in legs}) != len(legs)
                or legs[0]["origin_stop_id"] != PILOT_STOPS[pair[0]]
                or legs[-1]["destination_stop_id"] != PILOT_STOPS[pair[1]]):
            raise ValueError("invalid directional endpoints")
        for leg in legs:
            if (leg["route_type"] != "2" or not leg["origin_stop_id"].startswith("StopPoint:OCETrain TER-")
                    or not leg["destination_stop_id"].startswith("StopPoint:OCETrain TER-")
                    or not leg["trip_id"] or not leg["service_id"]
                    or leg["origin_stop_sequence"] >= leg["destination_stop_sequence"]
                    or not 0 <= leg["departure_seconds"] < leg["arrival_seconds"] < 86400):
                raise ValueError("incompatible service sample")
        connections = obs["connections"]
        if len(connections) != len(legs)-1:
            raise ValueError("missing connection details")
        for left, right, connection in zip(legs, legs[1:], connections):
            wait = right["departure_seconds"]-left["arrival_seconds"]
            if (left["destination_stop_id"] != "StopPoint:OCETrain TER-87214056"
                    or left["destination_stop_id"] != right["origin_stop_id"]
                    or connection["from_stop_id"] != left["destination_stop_id"]
                    or connection["to_stop_id"] != right["origin_stop_id"]
                    or connection["wait_seconds"] != wait or wait < 1200
                    or wait < connection["minimum_seconds"]):
                raise ValueError("incompatible transfer")
        duration = legs[-1]["arrival_seconds"]-legs[0]["departure_seconds"]
        if duration <= 0 or duration % 60:
            raise ValueError("invalid sample duration")
        times[pair] = duration // 60

    from rec12c_grouped_outings_model import directed_strategy_legs
    results = []
    for base in ("mulhouse", "colmar", "strasbourg"):
        strategies = {}
        for strategy in ("individual", "grouped", "reverse"):
            legs = directed_strategy_legs(base, ["strasbourg", "obernai"], strategy=strategy)
            local = sum(a == b for a, b, _ in legs)
            needed = [(a, b) for a, b, _ in legs if a != b]
            complete = not local and all(pair in times for pair in needed)
            strategies[strategy] = {
                "intercity_legs": len(needed), "local_unknown_legs": local,
                "sample_sum_min": sum(times[pair] for pair in needed) if complete else None,
            }
        results.append({"base_id": base, "strategies": strategies})
    return {"rows": results, "comparison_basis": "selected_TER_sample_duration_including_transfer_wait",
            "operationally_confirmed": False, "ranking_modified": False, "promotion_count": 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed", choices=sorted(ARCHIVES))
    parser.add_argument("--compare", type=Path, help="compare retained SNCF pilot observations offline")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if bool(args.feed) == bool(args.compare):
        parser.error("choose exactly one of --feed or --compare")
    if args.compare:
        report = compare_pilot(json.loads(args.compare.read_text(encoding="utf-8")))
    else:
        raw, final = download_feed(args.feed, source=ARCHIVES[args.feed])
        report = scan(args.feed, raw, final)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("DATA49B_GTFS", json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
