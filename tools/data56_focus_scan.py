"""DATA56: focused Swiss/German corridor diagnostic from the UX139 queue.

Research only. No automatic admissions or transport-availability claims.
Keep raw rows needed to review exact endpoints, calendars and transfer rules.
"""
import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.data37_gtfs_candidates import (
    batch_aliases, batch_endpoint_allowed, check_archive, collect, download_feed,
    norm, reviewed_endpoint_matches, rows,
)
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect
from tools.data55_final_gap_scan import SOURCES_ALL
from tools.data50a_supplemental_rail import ARCHIVES, ARCHIVE_SHA256

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs/audits/data56_ux139_baseline_2026_12_11.json"
DAY = date(2026, 12, 20)
TARGETS = {"dinan", "epernay", "esch", "lorrach", "lucerne", "oeschinen", "trier"}
# Kandersteg is a station-only observation, never a lake itinerary.
ALIASES = {**batch_aliases(), "dinan": ["Dinan"], "epernay": ["Épernay"],
           "lucerne": ["Luzern", "Luzern Bahnhof", "Luzern Bhf"],
           "oeschinen": ["Kandersteg"], "lorrach": ["Lörrach Hbf", "Lörrach Hauptbahnhof"],
           "esch": ["Esch-sur-Alzette", "Esch/Alzette", "Esch-sur-Alzette, Gare",
                    "Esch-sur-Alzette Gare", "Esch/Alzette, Gare"],
           "trier": ["Trier Hbf", "Trier Hauptbahnhof"],
           "luxembourg_city": ["Luxembourg", "Luxembourg, Gare Centrale", "Luxembourg Gare"],
           "belfort": ["Belfort", "Belfort-Ville"], "annecy": ["Annecy"],
           "besancon": ["Besançon Viotte"]}
FEEDS = {
    **{key: (*SOURCES[key], PINNED[key]) for key in ("sncf", "swiss", "germany_long")},
    "lu": SOURCES_ALL["lu"], "sncb": SOURCES_ALL["sncb"],
    "germany_regional": (*ARCHIVES["germany_regional"], ARCHIVE_SHA256["germany_regional"]),
}
WINDOWS = {"outbound": (6*3600, 12*3600), "inbound": (15*3600, 20*3600)}


def research_scope(payload):
    if payload["schema_version"] != 1 or payload["source"]["ux139_head"] != "8f2f749ac916651d4e0d7578340891faff0f6c50":
        raise ValueError("Unreviewed baseline")
    result = {"outbound": set(), "inbound": set()}
    seen = set()
    for target in payload["targets"]:
        dest = target["destination_id"]
        if dest not in TARGETS:
            continue
        for row in target["pairs"]:
            base = row["base_id"]
            if (base, dest) in seen:
                raise ValueError("Duplicate baseline pair")
            seen.add((base, dest))
            if base == dest:
                continue
            for role in result:
                if row[role] in ("gap", "inconclusive"):
                    result[role].add((base, dest) if role == "outbound" else (dest, base))
    return result


def endpoint_inventory(feed, stops):
    """Candidate labels only; actual IDs and coordinates retained for review."""
    lookup = defaultdict(set)
    for ident, labels in ALIASES.items():
        for label in labels:
            lookup[norm(label)].add(ident)
    result = {}
    for sid, stop in stops.items():
        possible = {ident for ident in lookup.get(norm(stop["stop_name"]), set())
                    if batch_endpoint_allowed(ident, stop)}
        if len(possible) == 1:
            result[sid] = next(iter(possible))
    result.update(reviewed_endpoint_matches(feed, stops))
    return result


def retain(z, candidates, stops, day):
    trip_ids = {leg["trip_id"] for c in candidates for leg in c["legs"]}
    stop_ids = {leg[k] for c in candidates for leg in c["legs"]
                for k in ("origin_stop_id", "destination_stop_id")}
    parents = {stops[s].get("parent_station") for s in stop_ids} - {None, ""}
    trips = [r for r in rows(z, "trips.txt") if r["trip_id"] in trip_ids]
    services = {r["service_id"] for r in trips}
    route_ids = {r["route_id"] for r in trips}
    routes = [r for r in rows(z, "routes.txt") if r["route_id"] in route_ids]
    agencies = {r.get("agency_id") for r in routes}
    return {
        "stops": [stops[s] for s in sorted(stop_ids | parents) if s in stops],
        "trips": trips, "routes": routes,
        "agencies": [r for r in rows(z, "agency.txt") if r.get("agency_id") in agencies],
        "stop_times": [r for r in rows(z, "stop_times.txt")
                       if r["trip_id"] in trip_ids and r["stop_id"] in stop_ids],
        "calendar": [r for r in rows(z, "calendar.txt") if r["service_id"] in services],
        "calendar_dates": [r for r in rows(z, "calendar_dates.txt") if r["service_id"] in services
                           and r["date"] == day.strftime("%Y%m%d")],
        "frequencies": [r for r in rows(z, "frequencies.txt") if r["trip_id"] in trip_ids],
        "transfers": [r for r in rows(z, "transfers.txt")
                      if r.get("from_stop_id") in stop_ids | parents
                      and r.get("to_stop_id") in stop_ids | parents],
        "pathways": [r for r in rows(z, "pathways.txt")
                     if r.get("from_stop_id") in stop_ids | parents
                     and r.get("to_stop_id") in stop_ids | parents],
    }


def scan(feed, scope, *, focus=False):
    url, source, expected = FEEDS[feed]
    raw, final = download_feed(feed, source=(url, source))
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected or (not verified_redirect(feed, final) if feed in SOURCES
                              else stable_final_url(final) != url):
        raise ValueError("Unreviewed archive identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        cal = calendar_metadata(z, DAY)
        if not cal["date_covered"] or not cal["active_services"]:
            raise ValueError("Sample date not covered")
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        mapping = endpoint_inventory(feed, stops)
        if focus:
            # Exact station, not Stetten, Museum or bus station. Both German
            # and Swiss catalog station numbers occur in source metadata.
            related = []
            for sid, stop in stops.items():
                label = norm(stop["stop_name"])
                if "lorrach" in label or "loerrach" in label:
                    related.append({k: stop.get(k) for k in ("stop_id", "stop_name", "parent_station", "stop_lat", "stop_lon", "didok", "location_type")})
                    if (label in {"lorrachhbf", "lorrachhauptbahnhof", "lorrachbhf", "lorrachbahnhof", "lorrach", "loerrachhbf"}
                            and batch_endpoint_allowed("lorrach", stop)
                            and abs(float(stop["stop_lat"]) - 47.614053) <= .004
                            and abs(float(stop["stop_lon"]) - 7.66542) <= .004):
                        mapping[sid] = "lorrach"
            print("DATA56_LORRACH_STOP_INVENTORY", json.dumps(related, ensure_ascii=False, separators=(",", ":")), flush=True)
        identities = set(mapping.values())
        results = {}
        all_candidates = []
        for role, pairs in scope.items():
            subset = {(a, b) for a, b in pairs if {a, b} <= identities}
            candidates, stats = collect(z, DAY, subset, max_transfers=2, rail_only=True,
                                       include_metadata=True, endpoint_aliases={},
                                       station_matches=mapping, endpoint_filter=batch_endpoint_allowed,
                                       transfer_links={}, departure_window=WINDOWS[role]) if subset else ([], {})
            # No cross-feed stitching, no inferred reverse service, no same-city transfer.
            for candidate in candidates:
                key = (candidate["base_id"], candidate["destination_id"])
                if key not in subset or candidate["valid_for_2027"] or candidate["return_verified"]:
                    raise ValueError("Out-of-scope candidate")
                if mapping.get(candidate["legs"][0]["origin_stop_id"]) != key[0] or mapping.get(candidate["legs"][-1]["destination_stop_id"]) != key[1]:
                    raise ValueError("Endpoint identity mismatch")
                candidate["direction_role"] = role
                candidate["station_only"] = "oeschinen" in key
                print("DATA56_CANDIDATE", json.dumps(candidate, ensure_ascii=False, separators=(",", ":")), flush=True)
            all_candidates.extend(candidates)
            results[role] = {"scope": sorted(pairs), "mapped_scope": sorted(subset),
                             "candidates": candidates, "diagnostics": stats}
        retained = retain(z, all_candidates, stops, DAY)
    return {"schema_version": 1, "feed": feed, "service_date": DAY.isoformat(),
            "source_url": source, "archive_url": url, "final_url": stable_final_url(final),
            "sha256": digest, "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "calendar": cal, "roles": results, "source_rows": retained,
            "promotion_count": 0, "valid_for_2027": False,
            "limitations": ["Bounded rail-only same-feed candidates, at most two transfers.",
                            "Endpoint labels need review against retained raw station IDs.",
                            "Kandersteg station is not Oeschinensee; no last-mile confirmation.",
                            "No candidate does not imply no service. No booking, fare, or 2027 guarantee."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=FEEDS, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--focus", action="store_true", help="Lörrach and unconfirmed Swiss corridor directions")
    a = p.parse_args()
    scope = research_scope(json.loads(BASELINE.read_text(encoding="utf-8")))
    if a.focus:
        scope = {role: {pair for pair in pairs if "lorrach" in pair or "oeschinen" in pair or (role == "inbound" and "lucerne" in pair)} for role, pairs in scope.items()}
    result = scan(a.feed, scope, focus=a.focus)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("DATA56_RESULT", json.dumps({role: {"mapped": len(r["mapped_scope"]),
          "candidates": len(r["candidates"])} for role, r in result["roles"].items()}))


if __name__ == "__main__":
    main()
