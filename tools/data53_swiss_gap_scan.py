"""DATA53 bounded Swiss/French weekend candidate collection, no production writes."""
import argparse
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_crossfeed_candidates import (
    HUBS, calendar_metadata, join_segments, scan_segments, stable_final_url,
)
from tools.data37_gtfs_candidates import check_archive, download_feed
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect
from tools.data52_swiss_return_scan import SPECS as EXISTING

DAYS = (dt.date(2026, 12, 19), dt.date(2026, 12, 20))
SPECS = {**EXISTING, "colmar": HUBS["colmar"],
         "metz": ("87192039", "8719203", ("Metz", "Metz Ville", "Metz-Ville"),
                  "https://www.ter.sncf.com/grand-est/se-deplacer/gares/metz-ville-87192039"),
         "kandersteg": ("8507475", "8507475", ("Kandersteg",),
                       "https://www.sbb.ch/en/travel-information/stations/find-station/station.7475.kandersteg.html"),
         "spiez": ("8507483", "8507483", ("Spiez",),
                   "https://www.sbb.ch/en/travel-information/stations/find-station/station.7483.spiez.html"),
         "bern": ("8507000", "8507000", ("Bern",),
                  "https://www.sbb.ch/en/travel-information/stations/find-station/bern-station.html"),
         "wengen": ("8507372", "8507372", ("Wengen",),
                    "https://www.jungfrau.ch/en-gb/arrival-at-station-car-parks/wengen-railway-station/")}
OUTBOUND = {("strasbourg", "kandersteg"), ("mulhouse", "kandersteg"),
            ("colmar", "wengen"), ("metz", "lauterbrunnen"),
            ("colmar", "kandersteg"), ("metz", "kandersteg")}
SCOPE = OUTBOUND | {(b, a) for a, b in OUTBOUND}
TARGETS = {b for a, b in SCOPE}
WINDOW = (6*3600, 24*3600)


def scan(feed):
    source = SOURCES[feed]
    raw, final = download_feed(feed, source=source)
    digest = hashlib.sha256(raw).hexdigest()
    if not verified_redirect(feed, final) or digest != PINNED[feed]:
        raise ValueError("Unexpected archive redirect or digest")
    result = {"feed": feed, "source_url": source[1], "archive_url": source[0],
              "download_url": stable_final_url(final), "sha256": digest,
              "retrieved_at": dt.datetime.now(dt.timezone.utc).isoformat(), "samples": []}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        for day in DAYS:
            cal = calendar_metadata(z, day)
            if not cal["date_covered"] or not cal["active_services"]:
                raise ValueError("Sample date not covered")
            result["samples"].append(scan_segments(z, feed, day, SCOPE,
                hub_specs=SPECS, rail_targets=TARGETS, departure_window=WINDOW))
            if day == DAYS[1]:
                from tools.data53_review_return_rows import retain
                result["samples"][-1]["reviewed_return_rows"] = retain(z, feed, SPECS)
    return result


def join(reports):
    if len(reports) != 2 or {r["feed"] for r in reports} != {"sncf", "swiss"}:
        raise ValueError("Both pinned feeds required")
    for r in reports:
        if r["sha256"] != PINNED[r["feed"]] or r["source_url"] != SOURCES[r["feed"]][1]:
            raise ValueError("Unreviewed feed metadata")
    result = {"scope": sorted(SCOPE), "promotion_count": 0, "samples": [],
              "limitations": ["Station Kandersteg, not the lake.",
                  "At most two transfers, 20–180 minute waits; longer chains require review.",
                  "No candidate is not absence of service. No confirmed fare, operation or 2027 schedule.",
                  "Retained segments still require calendar, pickup/dropoff and transfer-rule source-row review."]}
    for day in DAYS:
        scans = [next(s for s in r["samples"] if s["service_date"] == day.isoformat())
                 for r in reports]
        candidates = join_segments(scans, SCOPE, day, hub_specs=SPECS,
                                    rail_targets=TARGETS, departure_window=WINDOW)
        if any((c["base_id"], c["destination_id"]) not in SCOPE or c["promoted"]
               or c["return_verified"] or c["valid_for_2027"] for c in candidates):
            raise ValueError("Out-of-scope or promoted candidate")
        result["samples"].append({"date": day.isoformat(), "candidates": candidates,
            "scan_statuses": {s["feed"]: s["scan_status"] for s in scans},
            "unmapped_hubs": {s["feed"]: sorted(TARGETS-set(s["hub_stop_ids"].values()))
                             for s in scans}})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--feed", choices=("sncf", "swiss"))
    mode.add_argument("--inputs", type=Path)
    args = p.parse_args()
    result = scan(args.feed) if args.feed else join(
        [json.loads(f.read_text()) for f in sorted(args.inputs.rglob("data53-segments-*.json"))])
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("DATA53_SWISS_SCAN", json.dumps({"mode": args.feed or "join",
          "samples": [{"date": s.get("date", s.get("service_date")),
                       "segments": len(s.get("segments", [])),
                       "candidates": len(s.get("candidates", []))}
                      for s in result["samples"]], "promotion_count": 0}))


if __name__ == "__main__":
    main()
