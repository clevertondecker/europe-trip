"""DATA52 targeted international return research, no production writes."""
import argparse
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_crossfeed_candidates import (
    HUBS, calendar_metadata, hub_mapping, join_segments, scan_segments, stable_final_url,
)
from tools.data37_gtfs_candidates import check_archive, collect, download_feed, rows
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect

DAYS = (dt.date(2026, 12, 19), dt.date(2026, 12, 20))
TARGETS = {"mulhouse", "strasbourg"}
SCOPE = {("lauterbrunnen", target) for target in TARGETS}
SPECS = {k: HUBS[k] for k in ("basel", "mulhouse", "strasbourg")}
SPECS.update({
    "lauterbrunnen": ("8507384", "8507384", ("Lauterbrunnen",),
                      "https://www.jungfrau.ch/en-gb/lauterbrunnen/"),
    "interlaken_ost": ("8507492", "8507492", ("Interlaken Ost",),
                       "https://www.jungfrau.ch/en-gb/arrival-at-station-car-parks/interlaken-ost-railway-station/"),
})
SELESTAT = ("87214056", "8721405", ("Sélestat", "Selestat", "Sélestat Gare"),
            "https://www.ter.sncf.com/grand-est/trajet-selestat-strasbourg")


def scan(feed):
    source = SOURCES[feed]
    raw, final = download_feed(feed, source=source)
    digest = hashlib.sha256(raw).hexdigest()
    if not verified_redirect(feed, final) or digest != PINNED[feed]:
        raise ValueError("Unexpected source redirect or archive digest")
    report = {"feed": feed, "source_url": source[1], "archive_url": source[0],
              "download_url": stable_final_url(final), "sha256": digest,
              "retrieved_at": dt.datetime.now(dt.timezone.utc).isoformat(), "samples": [],
              "promotion_count": 0}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        for day in DAYS:
            calendar = calendar_metadata(z, day)
            if not calendar["date_covered"] or not calendar["active_services"]:
                raise ValueError("Sample day not covered by active services")
            sample = scan_segments(z, feed, day, SCOPE, hub_specs=SPECS,
                                   rail_targets=TARGETS, departure_window=(15*3600, 86400))
            if feed == "sncf":
                # Winter shuttle 500 reaches Sélestat at 16:05. Keep only the
                # railway legs after a hypothetical 20-minute transfer.
                # No claimed bus-to-rail connection or reverse GTFS rule.
                stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
                mapping = hub_mapping(feed, stops, hub_specs={**SPECS, "selestat": SELESTAT})
                direct = []
                def observe(a, b, leg):
                    direct.append({"origin_id": a, "destination_id": b, **leg})
                collect(z, day, {("selestat", t) for t in TARGETS},
                        max_transfers=0, rail_only=True, station_matches=mapping,
                        endpoint_aliases={}, direct_observer=observe,
                        departure_window=(16*3600+25*60, 20*3600))
                sample["hk_rail_context_only"] = sorted(direct, key=lambda r: (
                    r["destination_id"], r["departure_seconds"], r["arrival_seconds"]))
            report["samples"].append(sample)
    return report


def join(reports):
    if {r["feed"] for r in reports} != {"sncf", "swiss"} or len(reports) != 2:
        raise ValueError("Both reviewed networks required")
    result = {"scope": sorted(SCOPE), "samples": [], "promotion_count": 0,
              "limitations": ["Interlaken Ost, never West; exact station bindings.",
                              "20-minute minimum hypothetical transfer; no connection guarantee.",
                              "Bounded cross-network search; no sample is not absence of service.",
                              "No fare, operation, or 2027 travel-date guarantee.",
                              "Haut-Koenigsbourg rail legs are context only."]}
    for day in DAYS:
        samples = [next(s for s in r["samples"] if s["service_date"] == day.isoformat())
                   for r in reports]
        candidates = join_segments(samples, SCOPE, day, hub_specs=SPECS,
                                   rail_targets=TARGETS, departure_window=(15*3600, 22*3600))
        if any((c["base_id"], c["destination_id"]) not in SCOPE
               or c["valid_for_2027"] or c["return_verified"] or c["promoted"] for c in candidates):
            raise ValueError("Out of scope or promoted candidate")
        result["samples"].append({"date": day.isoformat(), "candidates": candidates,
                                  "scan_statuses": {s["feed"]: s["scan_status"] for s in samples},
                                  "hk_rail_context_only": next(s["hk_rail_context_only"] for s in samples if s["feed"] == "sncf")})
    result["feeds"] = [{k: v for k, v in r.items() if k != "samples"} for r in reports]
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--feed", choices=("sncf", "swiss"))
    mode.add_argument("--inputs", type=Path)
    args = p.parse_args()
    report = scan(args.feed) if args.feed else join(
        [json.loads(f.read_text()) for f in sorted(args.inputs.rglob("data52-swiss-segments-*.json"))])
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("DATA52_INTERNATIONAL", json.dumps({
        "mode": args.feed or "join",
        "samples": [{"date": s.get("date", s.get("service_date")),
                     "segments": len(s.get("segments", [])),
                     "candidates": len(s.get("candidates", [])),
                     "hk_rail_context": len(s.get("hk_rail_context_only", []))} for s in report["samples"]],
        "promotion_count": 0}))
