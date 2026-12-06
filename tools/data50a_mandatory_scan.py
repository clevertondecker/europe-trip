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
from tools.data37_gtfs_candidates import check_archive, download_feed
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
    elif not final_url_matches_source(feed, DAY, final):
        raise ValueError("Unexpected Swiss archive identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        calendar = calendar_metadata(z, DAY)
        if not calendar["date_covered"] or not calendar["active_services"]:
            raise ValueError("No dated service calendar; no coverage claim")
        result = scan_segments(z, feed, DAY, PENDING)
    return {**result, "source_url": source[1], "archive_url": source[0],
            "download_url": stable_final_url(final), "sha256": digest}


def summarize(scans):
    if {s["feed"] for s in scans} != {"sncf", "swiss"} or len(scans) != 2:
        raise ValueError("Both reviewed feeds required")
    candidates = join_segments(scans, PENDING, DAY)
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
    found = {(c["base_id"], c["destination_id"]) for c in candidates}
    found.update((leg["base_id"], leg["destination_id"]) for leg in direct.values())
    return {"service_date": DAY.isoformat(), "scope": sorted(PENDING),
            "feeds": [{k:v for k,v in s.items() if k not in ("segments", "hub_stop_ids")}
                      for s in scans],
            "crossfeed_candidates": candidates,
            "direct_candidates": [direct[k] for k in sorted(direct)],
            "candidate_pairs": sorted(found), "unresolved_pairs": sorted(PENDING-found),
            "promotion_count": 0, "operationally_confirmed": False,
            "limitations": ["Exact IDs and labels require manual endpoint review",
                            "At most two reviewed-hub transfers, hypothetical waits",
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
