"""DATA62 candidate-only direct-service inventory with representative Sundays.

One download per feed; all matching direct legs, not just the fastest.
Historical scanners and dates are not modified. No Transitous calls.
"""
import argparse
from datetime import date, datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools import data56_directed_scan as scan
from tools.data61_short_gap_scan import EXTRA, canonical
from tools.data37_gtfs_candidates import collect, download_feed, check_archive, rows, batch_endpoint_allowed
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url

PLAN = scan.ROOT / "docs/audits/data62_pair_plan.json"
DAYS = (date(2026, 12, 20), date(2027, 1, 10))
FEEDS = {**scan.FEEDS, "fluo_integrated": (
    "https://transport.data.gouv.fr/resources/83634/download",
    "https://transport.data.gouv.fr/resources/83634", None)}
REUSED = {("epernay", "reims"), ("paris", "reims")}
COMPOSED = {("ghent", "lille"), ("stuttgart", "baden_baden"), ("saverne", "lorrach"), ("freiburg", "kehl")}
ALIASES = {**scan.ALIASES, **EXTRA,
           "kehl": ["Kehl", "Kehl Bahnhof"],
           "baden_baden": ["Baden-Baden", "Baden-Baden Bahnhof"],
           "karlsruhe": ["Karlsruhe Hbf", "Karlsruhe Hauptbahnhof"],
           "aachen": ["Aachen Hbf", "Aachen Hauptbahnhof"],
           "namur": ["Namur", "Namen"],
           "saverne": ["Saverne"], "nancy": ["Nancy", "Nancy Ville", "Nancy-Ville"],
           "saint_malo": ["Saint-Malo", "Saint Malo"],
           "saumur": ["Saumur"], "angers": ["Angers Saint-Laud", "Angers St-Laud"],
           "rennes": ["Rennes"], "le_mans": ["Le Mans"]}


def scope():
    data = json.loads(PLAN.read_text(encoding="utf-8"))
    if data["schema_version"] != 1 or data["promotion_count"] != 0 or data["valid_for_2027"] is not False:
        raise ValueError("Unexpected DATA62 candidate plan")
    pairs = {(canonical(p["origin"]), canonical(p["destination"])) for p in data["pairs"]}
    if len(pairs) != len(data["pairs"]) or any(a == b for a,b in pairs):
        raise ValueError("Duplicate or local pair")
    return pairs - REUSED


def collect_day(z, feed, day, mapping, stops, pairs):
    cal = calendar_metadata(z, day)
    base = {"service_date": day.isoformat(), "calendar": cal, "mapped_scope": sorted(pairs),
            "direct_samples": [], "composed_candidates": [], "promotion_count": 0}
    if not cal["date_covered"] or not cal["active_services"]:
        return {**base, "status": "calendar_not_covered"}
    if not pairs:
        return {**base, "status": "no_mapped_pair"}
    samples = {}
    def observe(a, b, leg):
        key = (a, b, leg["trip_id"], leg["origin_stop_id"], leg["destination_stop_id"],
               leg["origin_stop_sequence"], leg["destination_stop_sequence"])
        samples[key] = {"base_id": a, "destination_id": b, "legs": [leg]}
    # One scan covers both directions and the entire useful departure window.
    _, stats = collect(z, day, pairs, max_transfers=0, rail_only=True, direct_observer=observe,
                      include_metadata=True, endpoint_aliases={}, station_matches=mapping,
                      endpoint_filter=batch_endpoint_allowed, transfer_links={},
                      departure_window=(6*3600, 22*3600))
    remaining = (pairs & COMPOSED) - {(p["base_id"], p["destination_id"]) for p in samples.values()}
    composed, extra = collect(z, day, remaining, max_transfers=2, rail_only=True,
                      include_metadata=True, endpoint_aliases={}, station_matches=mapping,
                      endpoint_filter=batch_endpoint_allowed, transfer_links={},
                      departure_window=(6*3600, 22*3600)) if remaining else ([], {})
    direct = [samples[k] for k in sorted(samples)]
    for item in direct + composed:
        key = item["base_id"], item["destination_id"]
        if key not in pairs or mapping.get(item["legs"][0]["origin_stop_id"]) != key[0] or mapping.get(item["legs"][-1]["destination_stop_id"]) != key[1]:
            raise ValueError("Candidate endpoint scope mismatch")
    return {**base, "status": "candidate_only", "direct_samples": direct,
            "composed_candidates": composed, "diagnostics": stats, "composition_diagnostics": extra,
            "source_rows": scan.retain(z, direct + composed, stops, day)}


def run(feed):
    url, source, expected = FEEDS[feed]
    raw, final = download_feed(feed, source=(url, source))
    digest = hashlib.sha256(raw).hexdigest()
    if expected is not None and digest != expected:
        raise ValueError("Pinned archive identity changed")
    if feed == "fluo_integrated":
        if stable_final_url(final) != "https://tsi.grandest2.cityway.fr/ftp/opendata/REGION_GRANDEST.gtfs.zip":
            raise ValueError("Unexpected Fluo redirect")
    elif not (scan.verified_redirect(feed, final) if feed in scan.SOURCES else stable_final_url(final) == url):
        raise ValueError("Unexpected archive redirect")
    scan.ALIASES = ALIASES
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        mapping = scan.endpoint_inventory(feed, stops)
        identities = set(mapping.values())
        pairs = {(a,b) for a,b in scope() if {a,b} <= identities}
        reports = [collect_day(z, feed, day, mapping, stops, pairs) for day in DAYS]
    return {"schema_version": 1, "feed": feed, "source_url": source, "archive_url": url,
            "final_url": stable_final_url(final), "sha256": digest,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "scope": sorted(scope()), "samples": reports, "promotion_count": 0,
            "valid_for_2027": False,
            "limitations": ["Candidate only; all direct services within 06–22h departure window.",
                            "January 2027 is a representative timetable sample, not trip availability.",
                            "Exact station and service identity and source relation require individual review.",
                            "No automatic admission, no inferred frequency, price, or actual operation."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", required=True, choices=FEEDS)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    result = run(args.feed)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("DATA62", args.feed, [(x["service_date"], x["status"], len(x["direct_samples"]), len(x["composed_candidates"])) for x in result["samples"]])


if __name__ == "__main__":
    main()
