"""DATA50A supplemental railway research; no production data writes."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data37_gtfs_candidates import (
    batch_aliases, batch_endpoint_allowed, check_archive, collect, download_feed,
    reviewed_endpoint_matches, rows,
)
from tools.data50a_mandatory_scan import DAY, PENDING

# Date-specific snapshots, not mutable latest.zip links. The first run records
# the digest; review the exact stop IDs and pin that digest before reuse.
ARCHIVES = {
    "germany_long": (
        "https://files.mobilitydatabase.org/mdb-768/mdb-768-202611290002/mdb-768-202611290002.zip",
        "https://mobilitydatabase.org/feeds/gtfs/mdb-768"),
    "germany_regional": (
        "https://files.mobilitydatabase.org/mdb-1089/mdb-1089-202611290131/mdb-1089-202611290131.zip",
        "https://mobilitydatabase.org/feeds/gtfs/mdb-1089"),
    "belgium": (
        "https://files.mobilitydatabase.org/mdb-3677/mdb-3677-202612040200/mdb-3677-202612040200.zip",
        "https://mobilitydatabase.org/feeds/gtfs/mdb-3677"),
    "luxembourg": (
        "https://download.data.public.lu/resources/horaires-et-arrets-des-transport-publics-gtfs/20261126-054921/gtfs-20261125-20261231.zip",
        "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/"),
}


ARCHIVE_SHA256 = {
    "germany_long": "ef1b5fdaea08cc51e0cba4cc1237dc384d32750572345f1d9e89f8ead6150256",
    "germany_regional": "5b8c8d3a9a93b55748a257f4ef74f567cb4213ba638ba2122ed066c630be99e3",
    "luxembourg": "25dc4dd98b3d9dab483d0664ee7d17a64dc3da9cf9b4c06cac222cd5106f0e8a",
}


def scan(feed):
    source = ARCHIVES[feed]
    raw, final = download_feed(feed, source=source)
    if stable_final_url(final) != source[0]:
        raise ValueError("Unexpected archive URL")
    digest = hashlib.sha256(raw).hexdigest()
    if feed in ARCHIVE_SHA256 and digest != ARCHIVE_SHA256[feed]:
        raise ValueError("Archive digest changed")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        calendar = calendar_metadata(z, DAY)
        if not calendar["date_covered"] or not calendar["active_services"]:
            raise ValueError("Archive does not cover the sampled service day")
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        reviewed = reviewed_endpoint_matches(feed, stops)
        aliases = batch_aliases()
        candidates, diagnostics = [], {}
        for endpoint, destination in (("Interlaken Ost", "interlaken"),
                                      ("Interlaken West", "interlaken"),
                                      ("Obernai", "obernai")):
            pairs = {p for p in PENDING if p[1] == destination}
            hits, stats = collect(
                z, DAY, pairs, max_transfers=2, rail_only=True,
                endpoint_aliases={**aliases, destination: [endpoint]},
                endpoint_filter=batch_endpoint_allowed, include_metadata=True,
                station_matches=reviewed, transfer_links={})
            if any(c["legs"][-1]["destination_stop"] != endpoint for c in hits):
                raise ValueError("Unexpected endpoint")
            candidates.extend(hits)
            diagnostics[endpoint] = stats
    found = {(c["base_id"], c["destination_id"]) for c in candidates}
    return {"feed": feed, "source_url": source[1], "archive_url": source[0],
            "download_url": stable_final_url(final), "sha256": digest,
            "service_date": DAY.isoformat(), "calendar": calendar,
            "scope": sorted(PENDING), "diagnostics": diagnostics,
            "candidates": candidates, "candidate_pairs": sorted(found),
            "unresolved_pairs": sorted(PENDING - found), "promotion_count": 0,
            "limitations": ["Single-feed bounded same-stop rail search only",
                            "No cross-network interchange verification",
                            "Pinned digest where previously observed; endpoint IDs need review",
                            "No return, fare, independence or 2027 confirmation"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", choices=ARCHIVES, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = scan(args.feed)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("DATA50A_SUPPLEMENTAL", json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
