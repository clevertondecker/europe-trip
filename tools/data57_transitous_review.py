"""DATA57: corroborate selected Transitous legs against pinned GTFS archives.
Candidate-only output, never a route admission. Exact clock/stop observations
with and without commercial service match remain distinct.
"""
import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from tools.data37_gtfs_candidates import active_services, check_archive, download_feed, norm, rows
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect
from tools.data50a_supplemental_rail import ARCHIVES, ARCHIVE_SHA256
from tools.data55_final_gap_scan import SOURCES_ALL

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/audits/data57_transitous_lot1.json"
DAY = date(2026, 12, 20)
FEEDS = {**{k: (*SOURCES[k], PINNED[k]) for k in ("sncf", "swiss", "germany_long")},
         "sncb": SOURCES_ALL["sncb"], "lu": SOURCES_ALL["lu"],
         "germany_regional": (*ARCHIVES["germany_regional"], ARCHIVE_SHA256["germany_regional"])}
RAIL_MODES = {"REGIONAL_RAIL", "SUBURBAN", "LONG_DISTANCE", "HIGHSPEED_RAIL"}
# Labels are candidate search aliases, not verified cross-feed stop equivalence.
GROUPS = [
    ["Saint-Louis", "Saint-Louis (Haut-Rhin)", "Saint-Louis Haut-Rhin"],
    ["Lörrach Hauptbahnhof", "Lörrach Hbf", "Lörrach Bahnhof", "Lörrach"],
    ["Freiburg(Breisgau) Hbf", "Freiburg (Breisgau) Hbf", "Freiburg Hauptbahnhof"],
    ["Bettembourg", "Bettembourg, Gare"],
    ["Esch-sur-Alzette, Gare", "Esch-sur-Alzette", "Esch/Alzette"],
    ["Thionville", "Thionville, Gare"],
    ["Luxembourg, Gare Centrale", "Luxembourg (LU)", "Luxembourg"],
    ["Arlon", "Arlon, Gare"], ["Trier, Hauptbahnhof", "Trier Hbf"],
    ["Luzern", "Luzern Bahnhof"], ["Liège-Saint-Lambert", "Luik-Sint-Lambertus"],
    ["Namur", "Namen"], ["Saverne", "Saverne Gare"],
    ["Sélestat", "Sélestat Gare"], ["Strasbourg", "Strasbourg-Ville"],
    ["Reims", "Reims Gare"], ["Épernay", "Epernay"],
]
ALIASES = {norm(n): norm(g[0]) for g in GROUPS for n in g}

def key(name):
    return ALIASES.get(norm(name), norm(name))

def seconds(clock):
    h, m, *s = map(int, clock.split(":"))
    if not (0 <= h < 48 and 0 <= m < 60 and (not s or 0 <= s[0] < 60)):
        raise ValueError("Invalid clock")
    return h*3600 + m*60 + (s[0] if s else 0)

def services(trip, route):
    # Numeric token equality, never substring matching; clocks alone do not
    # establish commercial identity. A trip ID token is only an advisory match.
    fields = [trip.get("trip_short_name", ""), trip.get("trip_headsign", ""),
              route.get("route_short_name", "")]
    published = {int(n) for field in fields for n in re.findall(r"\d+", field or "")}
    ids = {int(n) for n in re.findall(r"\d+", trip["trip_id"])}
    return published, ids

def manifest_legs(payload):
    if payload["service_date"] != DAY.isoformat() or payload["promotion_count"] != 0:
        raise ValueError("Invalid manifest scope")
    seen = set()
    for c in payload["candidates"]:
        pair = (c["origin"], c["destination"])
        if pair in seen or not re.fullmatch(r"[a-f0-9]{64}", c["sha256"]):
            raise ValueError("Duplicate pair or invalid capture hash")
        seen.add(pair)
        if c["status"] == "data56_overlap":
            continue
        for i, l in enumerate(c["legs"]):
            if l["mode"] in RAIL_MODES:
                yield f"{pair[0]}__{pair[1]}:{i}", l

def scan_archive(z, targets):
    stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
    active = active_services(z, DAY)
    if not active:
        raise ValueError("No active service on sample date")
    frequencies = {r["trip_id"] for r in rows(z, "frequencies.txt")}
    routes = {r["route_id"]: r for r in rows(z, "routes.txt")}
    trips = {r["trip_id"]: r for r in rows(z, "trips.txt")
             if r["service_id"] in active and r["trip_id"] not in frequencies
             and routes[r["route_id"]]["route_type"] in
             {"2", "100", "101", "102", "103", "105", "106", "109", "117"}}
    expected = defaultdict(list)
    for ident, leg in targets.items():
        expected[(key(leg["from"]), seconds(leg["departure"]), "departure_time")].append((ident, "from"))
        expected[(key(leg["to"]), seconds(leg["arrival"]), "arrival_time")].append((ident, "to"))
    labels = {k[0] for k in expected}
    matches = defaultdict(lambda: {"from": [], "to": []})
    for row in rows(z, "stop_times.txt"):
        tid, sid = row["trip_id"], row["stop_id"]
        if tid not in trips or sid not in stops:
            continue
        stop = stops[sid]
        label = key(stop["stop_name"])
        if label not in labels:
            continue
        for field in ("departure_time", "arrival_time"):
            if not row.get(field):
                continue
            permission = "pickup_type" if field == "departure_time" else "drop_off_type"
            if row.get(permission, "") not in ("", "0"):
                continue
            for ident, side in expected.get((label, seconds(row[field]), field), ()):
                matches[(ident, tid)][side].append(row)
    hits = defaultdict(list)
    selected_stops, selected_services = set(), set()
    for (ident, tid), sides in matches.items():
        trip = trips[tid]
        route = routes[trip["route_id"]]
        published, ids = services(trip, route)
        target = targets[ident]["service"]
        number = int(target) if target.isdigit() else None
        relation = ("published_number_and_clock" if number in published else
                    "trip_id_token_and_clock" if number in ids else "clock_and_label_only")
        for a in sides["from"]:
            for b in sides["to"]:
                if int(a["stop_sequence"]) >= int(b["stop_sequence"]):
                    continue
                selected_stops.update((a["stop_id"], b["stop_id"]))
                selected_services.add(trip["service_id"])
                hits[ident].append({"relation": relation, "trip": trip, "route": route,
                                    "origin": a, "destination": b})
    parents = {stops[s].get("parent_station") for s in selected_stops} - {None, ""}
    stop_ids = selected_stops | parents
    return {"matches": {i: hits[i] for i in targets},
            "stops": [stops[s] for s in sorted(stop_ids) if s in stops],
            "calendar": [r for r in rows(z, "calendar.txt") if r["service_id"] in selected_services],
            "calendar_dates": [r for r in rows(z, "calendar_dates.txt")
                               if r["service_id"] in selected_services and r["date"] == DAY.strftime("%Y%m%d")],
            "transfers": [r for r in rows(z, "transfers.txt") if r.get("from_stop_id") in stop_ids
                          and r.get("to_stop_id") in stop_ids],
            "pathways": [r for r in rows(z, "pathways.txt") if r.get("from_stop_id") in stop_ids
                         and r.get("to_stop_id") in stop_ids]}

def scan(feed, targets):
    url, source, expected = FEEDS[feed]
    raw, final = download_feed(feed, source=(url, source))
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected or (not verified_redirect(feed, final) if feed in SOURCES
                              else stable_final_url(final) != url):
        raise ValueError("Unreviewed archive identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        calendar = calendar_metadata(z, DAY)
        if not calendar["date_covered"] or not calendar["active_services"]:
            raise ValueError("Sample day unavailable")
        result = scan_archive(z, targets)
    return {**result, "feed": feed, "service_date": DAY.isoformat(), "source_url": source,
            "archive_url": url, "final_url": stable_final_url(final), "sha256": digest,
            "retrieved_at": datetime.now(timezone.utc).isoformat(), "calendar_summary": calendar,
            "promotion_count": 0, "valid_for_2027": False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=FEEDS, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    targets = dict(manifest_legs(json.loads(MANIFEST.read_text(encoding="utf-8"))))
    result = scan(a.feed, targets)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DATA57_MATCHES", a.feed, json.dumps({k: len(v) for k, v in result["matches"].items()}))

if __name__ == "__main__":
    main()
