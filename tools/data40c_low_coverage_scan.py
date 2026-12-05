"""Advisory official rail and coach timetable scan of the four least researched bases.

No production mutation or promotion. Candidates represent dated GTFS
journeys, not published minima, verified operation, return or 2027.
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import zipfile

from tools.audit_data40a_catalog import measure
from tools.data37_crossfeed_candidates import dated_feed_source, calendar_metadata, stable_final_url
from tools.data37_gtfs_candidates import (
    batch_aliases, batch_endpoint_allowed, reviewed_endpoint_matches,
    reviewed_transfer_links, station_inventory, collect, rows, download_feed, check_archive,
)

TARGET_BASES = {"annecy", "le_mans", "angers", "rennes"}
# Named endpoints only. Village/cable-car journeys must not be reduced to
# the nearest railway station. Unmatched aliases remain unresolved.
LAST_MILE = {"oeschinen", "vianden", "riquewihr", "haut_koenigsbourg"}


def scope(report, target_bases=TARGET_BASES):
    return {(r["base_id"], r["destination_id"]) for r in report["pairs"]
            if r["base_id"] in target_bases and not r["documented"] and not r["usable"]
            and r["destination_id"] not in LAST_MILE}


def scan(feed, day, *, baseline=None, target_bases=TARGET_BASES):
    baseline = measure() if baseline is None else baseline
    pairs = scope(baseline, target_bases)
    aliases = batch_aliases()
    aliases.update({
        "annecy": ["Annecy"], "le_mans": ["Le Mans"],
        "angers": ["Angers Saint-Laud", "Angers St Laud"],
        "rennes": ["Rennes"], "beaune": ["Beaune"], "dinan": ["Dinan"],
        "saint_malo": ["Saint-Malo"], "saumur": ["Saumur"],
        "epernay": ["Épernay", "Epernay"], "lyon": ["Lyon Part Dieu", "Lyon Part-Dieu"],
        "metz": ["Metz", "Metz Ville"], "besancon": ["Besançon Viotte"],
        "luxembourg": ["Luxembourg", "Luxembourg, Gare Centrale"],
        "lausanne": ["Lausanne"], "lucerne": ["Luzern"], "wengen": ["Wengen"],
        "lauterbrunnen": ["Lauterbrunnen"], "brussels": ["Bruxelles-Midi", "Brussel-Zuid", "Bruxelles-Midi / Brussel-Zuid"],
        "bruges_be": ["Brugge"], "ghent": ["Gent-Sint-Pieters"],
        "amsterdam": ["Amsterdam Centraal"], "rotterdam": ["Rotterdam Centraal"],
        "stuttgart": ["Stuttgart Hbf"], "cologne": ["Köln Hbf"],
    })
    if feed == "flix":
        # Advisory stop names from FlixBus city pages; no automatic admission.
        for ident, names in {
            "annecy": ["Annecy (Central Bus Station)", "Annecy (Bus station near the SNCF Station)"],
            "le_mans": ["Le Mans (Université)", "Le Mans (University)"],
            "angers": ["Angers (bus station near the SNCF Station)", "Angers (Central Bus Station)"],
            "rennes": ["Rennes (Central bus station near the SNCF Station)", "Rennes (Central Bus Station)"],
            "brussels": ["Brussels (Midi / Zuid)", "Brussels (South Station)", "Brussels-North train station"],
            "luxembourg": ["Luxembourg, P+R Bouillon", "Luxembourg (P+R Bouillon)", "Luxembourg"],
            "freiburg": ["Freiburg (im Breisgau) central station", "Freiburg (Breisgau) Hauptbahnhof"],
            "liege": ["Liège", "Liège (Guillemins)"], "bruges_be": ["Bruges", "Brugge"],
            "ghent": ["Ghent", "Gent"], "amsterdam": ["Amsterdam (Sloterdijk)"],
            "rotterdam": ["Rotterdam (Central Station)", "Rotterdam"], "karlsruhe": ["Karlsruhe (central station)", "Karlsruhe central train station"],
            "lausanne": ["Lausanne", "Lausanne (Blécherette)"], "lucerne": ["Lucerne", "Luzern"],
            "basel": ["Basel (SBB)", "Basel SBB station"], "metz": ["Metz"],
            "dijon": ["Dijon"], "besancon": ["Besançon (Avenue du Maréchal Foch)", "Besançon"],
            "lille": ["Lille"], "belfort": ["Belfort (bus station)"],
            "nancy": ["Nancy"], "mulhouse": ["Mulhouse"], "offenburg": ["Offenburg"],
            "trier": ["Trier"], "saarbrucken": ["Saarbrücken"],
        }.items():
            aliases.setdefault(ident, []).extend(names)
    source = dated_feed_source(feed, day)
    report = {"schema_version": 1, "feed": feed, "service_date": day.isoformat(),
              "scope": sorted(pairs), "scope_size": len(pairs), "promotion_count": 0,
              "source_url": source[1], "requested_download_url": source[0],
              "commit": os.environ.get("GITHUB_SHA"), "run_id": os.environ.get("GITHUB_RUN_ID"),
              "baseline": {b["id"]: b["usable"] for b in baseline["bases"] if b["id"] in target_bases}}
    raw, final = download_feed(feed, source=source)
    report.update(sha256=hashlib.sha256(raw).hexdigest(), download_url=stable_final_url(final),
                  retrieved_at=dt.datetime.now(dt.timezone.utc).isoformat())
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        calendar = calendar_metadata(z, day)
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        reviewed = reviewed_endpoint_matches(feed, stops)
        report.update(calendar=calendar, station_inventory=station_inventory(z, aliases, pairs, reviewed))
        if calendar["date_covered"] and calendar["active_services"]:
            candidates, stats = collect(z, day, pairs, 0 if feed == "flix" else 2, rail_only=feed != "flix",
                endpoint_aliases=aliases, public_only=True, include_metadata=True,
                endpoint_filter=batch_endpoint_allowed, station_matches=reviewed,
                transfer_links=reviewed_transfer_links(z, feed, stops))
            if feed == "flix":
                candidates = [c for c in candidates if len(c["legs"]) == 1 and
                              (c["legs"][0]["route_type"] == "3" or
                               200 <= int(c["legs"][0]["route_type"]) <= 209)]
            report.update(status="candidate_scan", candidates=candidates, stats=stats)
        else:
            report.update(status="inconclusive_calendar", candidates=[])
    assert all((c["base_id"], c["destination_id"]) in pairs and c["status"] == "candidate_only"
               for c in report["candidates"])
    report["candidate_pairs"] = len({(c["base_id"], c["destination_id"]) for c in report["candidates"]})
    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--feed", choices=["sncf", "swiss", "flix"], required=True)
    p.add_argument("--day", type=dt.date.fromisoformat, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    result = scan(a.feed, a.day)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("DATA40C_SCAN", json.dumps({k: result[k] for k in
          ("feed", "service_date", "scope_size", "candidate_pairs", "promotion_count", "sha256", "status", "baseline")}))
    for c in result["candidates"]:
        print("DATA40C_CANDIDATE", json.dumps({"pair": [c["base_id"],c["destination_id"]],
              "duration_seconds":c["duration_seconds"], "legs":c["legs"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
