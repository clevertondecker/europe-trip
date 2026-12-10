"""DATA52 finite offline candidate scan; no admissions, no schedule guarantee."""
import argparse
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_gtfs_candidates import (
    ALIASES, BATCH_FEEDS, batch_aliases, batch_endpoint_allowed, check_archive,
    collect, download_feed, reviewed_endpoint_matches, reviewed_transfer_links,
    rows, validate_batch_source, transfer_diagnostics, line_diagnostics,
)
from tools.data37_crossfeed_candidates import (
    calendar_metadata, dated_feed_source, final_url_matches_source, offset_seconds,
    stable_final_url,
)

# Six exact pending regional directions from the measured DATA52 public baseline.
REGIONAL = {
    ("obernai", "strasbourg"), ("strasbourg", "mulhouse"),
    ("riquewihr", "strasbourg"), ("riquewihr", "mulhouse"),
    ("haut_koenigsbourg", "strasbourg"), ("haut_koenigsbourg", "mulhouse"),
}
RAIL = {("obernai", "strasbourg"), ("strasbourg", "mulhouse")}
DAYS = (dt.date(2026, 12, 12), dt.date(2026, 12, 13),
        dt.date(2026, 12, 19), dt.date(2026, 12, 20))
WINDOW = (15 * 3600, 22 * 3600)
FEEDS = ("sncf", "fluo_integrated")


# The line 816 actually uses CG68:130. The line 500 uses CG67:2089A/R,
# not CG68:2089, so the published Sélestat reverse rules do not bind it.
def reviewed_return_links(z, stops):
    allowed = {("CG68:130", "SNCF:OCETrainTER87182014"),
               ("CG68:130", "SNCF:OCETGVINOUI87182014")}
    grouped = {pair: [] for pair in allowed}
    for rule in rows(z, "transfers.txt"):
        pair = (rule["from_stop_id"], rule["to_stop_id"])
        if pair in grouped:
            grouped[pair].append(rule)
    links = {}
    for pair, rules in grouped.items():
        if not rules or any(stops.get(s, {}).get("parent_station") != "ST:139982" for s in pair):
            continue
        # Refuse scoped/conflicting/prohibited rules; never infer the reverse.
        if any(r.get("transfer_type") not in ("0", "2")
               or any(r.get(k) for k in ("from_route_id", "to_route_id", "from_trip_id", "to_trip_id"))
               for r in rules):
            continue
        if any(r.get("transfer_type") == "2" and not r.get("min_transfer_time") for r in rules):
            continue
        links[pair] = max([1200] + [int(r.get("min_transfer_time") or 0) for r in rules])
    return links


def retain_return_source_rows(z, candidates, day):
    """Review-only source excerpts for the already-found bus-first candidates.

    Do not synthesize pickup/drop-off, calendar membership or station parent
    from the selected candidate. Retain the corresponding original CSV rows.
    """
    selected = [c for c in candidates if c["base_id"] == "riquewihr"
                and c["destination_id"] in ("strasbourg", "mulhouse")]
    legs = [leg for c in selected for leg in c["legs"]]
    if not legs:
        return None
    trip_ids = {l["trip_id"] for l in legs}
    route_ids = {l["route_id"] for l in legs}
    service_ids = {l["service_id"] for l in legs}
    stop_ids = {l[k] for l in legs for k in ("origin_stop_id", "destination_stop_id")}
    endpoints = {(l["trip_id"], l["origin_stop_id"], l["origin_stop_sequence"]) for l in legs}
    endpoints |= {(l["trip_id"], l["destination_stop_id"], l["destination_stop_sequence"]) for l in legs}
    transfer_pairs = {(c["from_stop_id"], c["to_stop_id"]) for x in selected for c in x["connections"]}
    return {
        "service_date": day.isoformat(),
        "status": "raw_source_review_only",
        "trips": [r for r in rows(z, "trips.txt") if r["trip_id"] in trip_ids],
        "routes": [r for r in rows(z, "routes.txt") if r["route_id"] in route_ids],
        "stops": [r for r in rows(z, "stops.txt") if r["stop_id"] in stop_ids],
        "stop_times": [r for r in rows(z, "stop_times.txt") if r["trip_id"] in trip_ids
                       and (r["trip_id"], r["stop_id"], int(r["stop_sequence"])) in endpoints],
        "calendars": [r for r in rows(z, "calendar.txt") if r["service_id"] in service_ids],
        "exceptions": [r for r in rows(z, "calendar_dates.txt") if r["service_id"] in service_ids
                       and r["date"] == day.strftime("%Y%m%d")],
        "transfer_rules": [r for r in rows(z, "transfers.txt")
                           if (r["from_stop_id"], r["to_stop_id"]) in transfer_pairs],
        "frequency_templates": [r for r in rows(z, "frequencies.txt") if r["trip_id"] in trip_ids],
    }


def scan_archive(z, feed, day):
    pending = RAIL if feed == "sncf" else REGIONAL
    calendar = calendar_metadata(z, day)
    scope = sorted(pending)
    if not calendar["date_covered"] or not calendar["active_services"]:
        return {"date": day.isoformat(), "scope": scope, "calendar": calendar,
                "status": "calendar_inconclusive", "candidates": []}
    stops = {s["stop_id"]: s for s in rows(z, "stops.txt")}
    aliases = ALIASES if feed == "sncf" else batch_aliases()
    # Existing reviewed transfer map is rail-to-bus only; never reverse it.
    links = reviewed_transfer_links(z, feed, stops)
    if feed == "fluo_integrated":
        links.update(reviewed_return_links(z, stops))
    direct = []
    def observe(a, b, leg):
        if (a, b) in RAIL and leg["route_type"] == "2":
            direct.append({"origin_id": a, "destination_id": b, **leg})
    candidates, stats = collect(
        z, day, pending, max_transfers=2, rail_only=feed == "sncf",
        station_matches=reviewed_endpoint_matches(feed, stops),
        endpoint_aliases=aliases, endpoint_filter=batch_endpoint_allowed,
        public_only=True, include_metadata=True, transfer_links=links,
        departure_window=WINDOW, direct_observer=observe,
    )
    for row in candidates:
        if ((row["base_id"], row["destination_id"]) not in pending
                or not WINDOW[0] <= row["legs"][0]["departure_seconds"] < WINDOW[1]
                or row["status"] != "candidate_only"
                or row["return_verified"] is not False
                or row["valid_for_2027"] is not False):
            raise ValueError("out of scope or improperly promoted candidate")
    return {"date": day.isoformat(), "scope": scope, "calendar": calendar,
            "utc_offset_seconds": offset_seconds(z, day),
            "status": "candidate_only" if candidates else "no_sample",
            "candidates": candidates, "stats": stats,
            "reviewed_directed_links": len(links),
            "direct_rail_options": sorted(direct, key=lambda x: (x["origin_id"], x["destination_id"], x["departure_seconds"], x["trip_id"])),
            "transfer_diagnostics": transfer_diagnostics(z, feed, stops),
            "last_mile_line_diagnostics": line_diagnostics(z, feed, day),
            "return_source_rows": retain_return_source_rows(z, candidates, day)}


def run(feed, output):
    if feed not in FEEDS:
        raise ValueError("unsupported feed")
    source = BATCH_FEEDS[feed] if feed == "fluo_integrated" else dated_feed_source(feed, DAYS[0])
    report = {"feed": feed, "source_url": source[1], "download_url": source[0],
              "departure_window_seconds": WINDOW, "promotion_count": 0, "samples": [],
              "limitations": ["Same-feed bounded sample only; no guarantee of operation.",
                              "No inverse transfer links, no cross-feed stitching.",
                              "No sample does not establish absence of service.",
                              "No 2027 guarantee or automatic admission."]}
    try:
        data, final = download_feed(feed, source=source)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            check_archive(z, feed)
            if feed == "fluo_integrated":
                validate_batch_source(feed, final, z)
            elif not final_url_matches_source(feed, DAYS[0], final):
                raise ValueError("unreviewed redirect")
            report.update(final_url=stable_final_url(final), sha256=hashlib.sha256(data).hexdigest(),
                          retrieved_at=dt.datetime.now(dt.timezone.utc).isoformat())
            for day in DAYS:
                report["samples"].append(scan_archive(z, feed, day))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        report["error_type"] = type(exc).__name__
        report["status"] = "incomplete"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("DATA52_REGIONAL_SCAN", json.dumps({
        "feed": feed, "error": report.get("error_type"),
        "samples": [{"date": x["date"], "status": x["status"],
                     "candidate_pairs": [[r["base_id"], r["destination_id"]] for r in x["candidates"]]}
                    for x in report["samples"]], "promotion_count": 0}))
    if "error_type" in report:
        raise SystemExit("Research incomplete; inspect artifact")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feed", choices=FEEDS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.feed, args.output)
