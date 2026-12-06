"""One-off DATA50A advisory run on the 14 mandatory gaps measured by CI.

Reuses DATA37's bounded same-date rail scan and reviewed-hub join. Output is
candidate-only: no automatic evidence admission, no application data writes.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_crossfeed_candidates import (
    calendar_metadata, dated_feed_source, final_url_matches_source, join_segments,
    scan_segments, stable_final_url,
)
from tools.data37_gtfs_candidates import (
    batch_aliases, batch_endpoint_allowed, check_archive, collect, download_feed,
    reviewed_endpoint_matches, rows,
)
from tools.data49b_gtfs_pilot import ARCHIVES, ARCHIVE_SHA256, DAY

# Frozen from DATA50A_SCREENING, CI job 146166037895; not a new ranking.
PENDING = {
    ("aachen", "obernai"), ("arlon", "interlaken"),
    ("arras", "interlaken"), ("baden_baden", "interlaken"),
    ("dijon", "interlaken"), ("esch", "interlaken"), ("esch", "obernai"),
    ("kehl", "interlaken"), ("liege", "interlaken"),
    ("namur", "interlaken"), ("namur", "obernai"),
    ("nancy", "interlaken"), ("reims", "obernai"), ("trier", "interlaken"),
}


def scan(feed):
    source = ARCHIVES["sncf"] if feed == "sncf" else dated_feed_source(feed, DAY)
    raw, final = download_feed(feed, source=source)
    digest = hashlib.sha256(raw).hexdigest()
    if feed == "sncf":
        if stable_final_url(final) != source[0] or digest != ARCHIVE_SHA256["sncf"]:
            raise ValueError("SNCF archive identity changed")
    elif (not final_url_matches_source(feed, DAY, final)
          or digest != "ae94830d8b0af966a14fec448f0092973d1606249f297a3acdf18b60b0492acd"):
        raise ValueError("Unexpected Swiss archive identity or digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        calendar = calendar_metadata(z, DAY)
        if not calendar["date_covered"] or not calendar["active_services"]:
            raise ValueError("No dated service calendar; no coverage claim")
        result = scan_segments(z, feed, DAY, PENDING)
        # DATA37 crossfeed join returns only mixed-network winners. A separate
        # bounded, existing single-feed collector can recover same-stop
        # connections without requiring a mixed network candidate.
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        aliases = batch_aliases()
        single = []
        # Keep endpoint variants separate in the search, not just the output.
        # The two calls are intentionally scoped to only their target pairs.
        for endpoint in ("Interlaken Ost", "Interlaken West"):
            pairs = {p for p in PENDING if p[1] == "interlaken"}
            candidates, _ = collect(
                z, DAY, pairs, max_transfers=2, rail_only=True,
                endpoint_aliases={**aliases, "interlaken": [endpoint]},
                endpoint_filter=batch_endpoint_allowed, include_metadata=True,
                station_matches=reviewed_endpoint_matches(feed, stops),
                transfer_links={})
            single.extend(candidates)
        candidates, _ = collect(
            z, DAY, {p for p in PENDING if p[1] == "obernai"},
            max_transfers=2, rail_only=True, endpoint_aliases=aliases,
            endpoint_filter=batch_endpoint_allowed, include_metadata=True,
            station_matches=reviewed_endpoint_matches(feed, stops),
            transfer_links={})
        single.extend(candidates)
        result["single_feed_candidates"] = single
    return {**result, "source_url": source[1], "archive_url": source[0],
            "download_url": stable_final_url(final), "sha256": digest}


def crossfeed_by_endpoint(scans):
    """Reuse the bounded join, keeping Ost and West independent."""
    candidates = join_segments(scans, {p for p in PENDING if p[1] != "interlaken"}, DAY)
    pairs = {p for p in PENDING if p[1] == "interlaken"}
    for endpoint in ("Interlaken Ost", "Interlaken West"):
        filtered = [
            {**s, "segments": [
                leg for leg in s["segments"]
                if leg["destination_id"] != "interlaken"
                or leg["destination_stop"] == endpoint
            ]}
            for s in scans
        ]
        matches = join_segments(filtered, pairs, DAY)
        if any(c["legs"][-1]["destination_stop"] != endpoint for c in matches):
            raise ValueError("Crossfeed endpoint mismatch")
        candidates.extend(matches)
    return candidates


def summarize(scans):
    if {s["feed"] for s in scans} != {"sncf", "swiss"} or len(scans) != 2:
        raise ValueError("Both reviewed feeds required")
    candidates = crossfeed_by_endpoint(scans)
    # Retain exact station identities for direct legs as well; never combine
    # Interlaken Ost and West durations into an asserted common minimum.
    direct = {}
    for s in scans:
        for leg in s["segments"]:
            pair = leg["base_id"], leg["destination_id"]
            if pair not in PENDING:
                continue
            key = (s["feed"], *pair, leg["origin_stop_id"], leg["destination_stop_id"])
            duration = leg["arrival_seconds"] - leg["departure_seconds"]
            old = direct.get(key)
            if old is None or duration < old["arrival_seconds"]-old["departure_seconds"]:
                direct[key] = leg
    single = []
    for s in scans:
        for c in s["single_feed_candidates"]:
            pair = c["base_id"], c["destination_id"]
            legs = c["legs"]
            if (pair not in PENDING or c["status"] != "candidate_only"
                    or not 1 <= len(legs) <= 3
                    or len({l["trip_id"] for l in legs}) != len(legs)
                    or c["duration_seconds"] != legs[-1]["arrival_seconds"] - legs[0]["departure_seconds"]
                    or any(a["destination_stop_id"] != b["origin_stop_id"]
                           or b["departure_seconds"]-a["arrival_seconds"] < 1200
                           for a, b in zip(legs, legs[1:]))):
                raise ValueError("Unexpected single-feed candidate")
            single.append({**c, "feed": s["feed"]})
    found = {(c["base_id"], c["destination_id"]) for c in candidates + single}
    found.update((leg["base_id"], leg["destination_id"]) for leg in direct.values())
    return {"service_date": DAY.isoformat(), "scope": sorted(PENDING),
            "feeds": [{k:v for k,v in s.items() if k not in ("segments", "hub_stop_ids", "single_feed_candidates")}
                      for s in scans],
            "crossfeed_candidates": candidates,
            "single_feed_candidates": single,
            "direct_candidates": [direct[k] for k in sorted(direct)],
            "candidate_pairs": sorted(found), "unresolved_pairs": sorted(PENDING-found),
            "promotion_count": 0, "operationally_confirmed": False,
            "limitations": ["Exact IDs and labels require manual endpoint review",
                            "At most two reviewed-hub or same-stop transfers, hypothetical waits",
                            "No independence claim, return, fare or 2027 confirmation",
                            "Absence from bounded scan is not absence of transport"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--feed", choices=("sncf", "swiss"))
    group.add_argument("--inputs", type=Path)
    args = parser.parse_args()
    if args.feed:
        report = scan(args.feed)
        print("DATA50A_SCAN", json.dumps({k:v for k,v in report.items()
                                        if k not in ("segments", "hub_stop_ids")}))
    else:
        scans = [json.loads(p.read_text()) for p in sorted(args.inputs.rglob("data50a-*.json"))]
        report = summarize(scans)
        print("DATA50A_MANDATORY", json.dumps(report, ensure_ascii=False))
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    main()
