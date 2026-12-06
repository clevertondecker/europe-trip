"""Advisory re-sampling after the 2026/27 timetable change; no production writes."""
import argparse
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
from urllib.parse import urlsplit
import zipfile

from tools.data37_crossfeed_candidates import calendar_metadata, join_segments, scan_segments, stable_final_url
from tools.data37_gtfs_candidates import (
    batch_aliases, batch_endpoint_allowed, check_archive, collect, download_feed,
    reviewed_endpoint_matches, rows,
)
from tools.data50a_mandatory_scan import PENDING
from tools.data50a_supplemental_rail import ARCHIVES, ARCHIVE_SHA256
from tools.data49b_gtfs_pilot import ARCHIVES as FRENCH_ARCHIVES, ARCHIVE_SHA256 as FRENCH_HASHES

DAY = dt.date(2026, 12, 20)
SCOPE = PENDING - {("reims", "obernai"), ("kehl", "interlaken"), ("nancy", "interlaken")}
SWISS_SOURCE = (
    "https://data.opentransportdata.swiss/dataset/10155d9d-5625-43a4-988c-88a69b3874ac/resource/e93d2bc1-9f11-44dc-a159-fe303112879d/download/gtfs_fp2027_20261202.zip",
    "https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020",
)
SOURCES = {"swiss": SWISS_SOURCE, "germany_long": ARCHIVES["germany_long"],
           "sncf": FRENCH_ARCHIVES["sncf"]}
PINNED = {**ARCHIVE_SHA256, "sncf": FRENCH_HASHES["sncf"],
          "swiss": "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736"}


def verified_redirect(feed, url):
    actual = urlsplit(stable_final_url(url))
    expected = urlsplit(SOURCES[feed][0])
    if actual.hostname == expected.hostname and actual.path == expected.path:
        return True
    if feed != "swiss":
        return False
    resource = expected.path.split("/")[4]
    return (actual.hostname.endswith(".r2.cloudflarestorage.com")
            and actual.path.endswith("/resources/" + resource + "/" + expected.path.split("/")[-1]))


def scan(feed, *, segments_only=False):
    source = SOURCES[feed]
    raw, final = download_feed(feed, source=source)
    digest = hashlib.sha256(raw).hexdigest()
    if not verified_redirect(feed, final):
        raise ValueError("Unexpected archive redirect")
    if digest != PINNED[feed]:
        raise ValueError("Archive digest changed")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        calendar = calendar_metadata(z, DAY)
        if not calendar["date_covered"] or not calendar["active_services"]:
            raise ValueError("Sample day not covered by active services")
        if segments_only:
            if feed not in ("sncf", "swiss"):
                raise ValueError("Network not reviewed for crossfeed")
            return {**scan_segments(z, feed, DAY, SCOPE), "source_url": source[1],
                    "archive_url": source[0], "download_url": stable_final_url(final),
                    "sha256": digest}
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        reviewed = reviewed_endpoint_matches(feed, stops)
        aliases = batch_aliases()
        hits, diagnostics = [], {}
        for endpoint, destination in (("Interlaken Ost", "interlaken"),
                                      ("Interlaken West", "interlaken"),
                                      ("Obernai", "obernai")):
            pairs = {p for p in SCOPE if p[1] == destination}
            candidates, stats = collect(
                z, DAY, pairs, max_transfers=2, rail_only=True,
                endpoint_aliases={**aliases, destination: [endpoint]},
                endpoint_filter=batch_endpoint_allowed, include_metadata=True,
                station_matches={sid: ident for sid, ident in reviewed.items()
                                 if ident != destination or stops[sid]["stop_name"] == endpoint},
                transfer_links={})
            if any(c["legs"][-1]["destination_stop"] != endpoint for c in candidates):
                raise ValueError("Unexpected endpoint")
            hits.extend(candidates)
            diagnostics[endpoint] = stats
    found = {(c["base_id"], c["destination_id"]) for c in hits}
    return {"feed": feed, "service_date": DAY.isoformat(), "scope": sorted(SCOPE),
            "source_url": source[1], "archive_url": source[0],
            "download_url": stable_final_url(final), "sha256": digest, "calendar": calendar,
            "diagnostics": diagnostics, "candidates": hits, "candidate_pairs": sorted(found),
            "unresolved_pairs": sorted(SCOPE - found), "promotion_count": 0,
            "limitations": ["Bounded single-feed same-stop search, up to two transfers",
                            "Archive digests pinned to previous successful scans",
                            "No mixed-feed interchange, fares, return or 2027 trip confirmation",
                            "No candidate does not imply no transport"]}


def combine(scans):
    """Use the existing reviewed-hub join; preserve destination station variants."""
    if len(scans) != 2 or {s["feed"] for s in scans} != {"sncf", "swiss"}:
        raise ValueError("Both reviewed networks required")
    for s in scans:
        if (s["sha256"] != PINNED[s["feed"]] or s["service_date"] != DAY.isoformat()
                or not s["calendar"]["date_covered"] or not s["calendar"]["active_services"]):
            raise ValueError("Mismatched archive or service calendar")
    hits = join_segments(scans, {p for p in SCOPE if p[1] == "obernai"}, DAY)
    for endpoint in ("Interlaken Ost", "Interlaken West"):
        filtered = [{**s, "segments": [
            leg for leg in s["segments"]
            if leg["destination_id"] != "interlaken" or leg["destination_stop"] == endpoint
        ]} for s in scans]
        matches = join_segments(filtered, {p for p in SCOPE if p[1] == "interlaken"}, DAY)
        if any(c["legs"][-1]["destination_stop"] != endpoint for c in matches):
            raise ValueError("Crossfeed endpoint mismatch")
        hits.extend(matches)
    found = {(c["base_id"], c["destination_id"]) for c in hits}
    return {"service_date": DAY.isoformat(), "scope": sorted(SCOPE),
            "feeds": [{k: v for k, v in s.items() if k not in ("segments", "hub_stop_ids")}
                      for s in scans], "candidates": hits, "candidate_pairs": sorted(found),
            "unresolved_pairs": sorted(SCOPE - found), "promotion_count": 0,
            "limitations": ["Reviewed hubs only, hypothetical connection waits",
                            "No independent confirmation, fares, return or 2027 trip guarantee"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--feed", choices=SOURCES)
    group.add_argument("--inputs", type=Path)
    parser.add_argument("--segments-only", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.inputs:
        result = combine([json.loads(p.read_text()) for p in sorted(args.inputs.rglob("segments-*.json"))])
    else:
        result = scan(args.feed, segments_only=args.segments_only)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    if args.segments_only:
        print("DATA50B1_SEGMENTS", result["feed"], len(result["segments"]))
    else:
        print("DATA50B1_POST_CHANGE", json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
