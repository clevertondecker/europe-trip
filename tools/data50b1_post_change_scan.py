"""Advisory re-sampling after the 2026/27 timetable change; no production writes."""
import argparse
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
from urllib.parse import urlsplit
import zipfile

from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data37_gtfs_candidates import (
    batch_aliases, batch_endpoint_allowed, check_archive, collect, download_feed,
    reviewed_endpoint_matches, rows,
)
from tools.data50a_mandatory_scan import PENDING
from tools.data50a_supplemental_rail import ARCHIVES, ARCHIVE_SHA256

DAY = dt.date(2026, 12, 20)
SCOPE = PENDING - {("reims", "obernai"), ("kehl", "interlaken"), ("nancy", "interlaken")}
SWISS_SOURCE = (
    "https://data.opentransportdata.swiss/dataset/10155d9d-5625-43a4-988c-88a69b3874ac/resource/e93d2bc1-9f11-44dc-a159-fe303112879d/download/gtfs_fp2027_20261202.zip",
    "https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020",
)
SOURCES = {"swiss": SWISS_SOURCE, "germany_long": ARCHIVES["germany_long"]}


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


def scan(feed):
    source = SOURCES[feed]
    raw, final = download_feed(feed, source=source)
    digest = hashlib.sha256(raw).hexdigest()
    if not verified_redirect(feed, final):
        raise ValueError("Unexpected archive redirect")
    if feed in ARCHIVE_SHA256 and digest != ARCHIVE_SHA256[feed]:
        raise ValueError("Archive digest changed")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        calendar = calendar_metadata(z, DAY)
        if not calendar["date_covered"] or not calendar["active_services"]:
            raise ValueError("Sample day not covered by active services")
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
                            "New Swiss archive digest observed, not yet independently pinned",
                            "No mixed-feed interchange, fares, return or 2027 trip confirmation",
                            "No candidate does not imply no transport"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", choices=SOURCES, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = scan(args.feed)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("DATA50B1_POST_CHANGE", json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
