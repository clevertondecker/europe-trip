"""BASE04A round 2: targeted Paris and Châtenois station interchange research.

Use only explicit directed GTFS transfer rules at reviewed physical stations;
never infer a reverse rule, station equality from names, or a guaranteed transfer.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from tools.base04a_gtfs_pilot import SCOPE, SOURCES, DAYS, WINDOWS, inventory, plan
from tools import data56_directed_scan as common
from tools.data37_gtfs_candidates import (
    check_archive, collect, download_feed, norm, rows, validate_batch_source,
)
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url

# Existing SNCF station identities corroborated by raw first-round endpoints.
HUBS = {"87214056": ("Sélestat",), "87212027": ("Strasbourg",),
        "87182014": ("Colmar",), "87182063": ("Mulhouse", "Mulhouse Ville"),
        "87212225": ("Saverne",), "87191007": ("Thionville",),
        "87141002": ("Nancy", "Nancy Ville"), "87192039": ("Metz", "Metz Ville"),
        "87113001": ("Paris Est",), "85000109": ("Basel SBB",),
        "87214288": ("Obernai",)}


def hub_code(feed, stop):
    sid = stop["stop_id"]
    pattern = (r"StopPoint:OCE[^:]+-([0-9]{8})" if feed == "sncf"
               else r"SNCF:OCE[A-Za-z]+([0-9]{8})")
    match = re.fullmatch(pattern, sid)
    if not match or stop.get("location_type") not in ("0", "", None):
        return None
    code = match.group(1)
    return code if norm(stop["stop_name"]) in {norm(n) for n in HUBS.get(code, ())} else None


def directed_links(feed, stops, rules):
    station = {sid: hub_code(feed, stop) for sid, stop in stops.items()}
    grouped = defaultdict(list)
    for row in rules:
        a, b = row.get("from_stop_id"), row.get("to_stop_id")
        if a == b or not station.get(a) or station.get(a) != station.get(b):
            continue
        # When both parents are published, they must identify the same complex.
        pa, pb = stops[a].get("parent_station"), stops[b].get("parent_station")
        if pa and pb and pa != pb:
            continue
        grouped[a,b].append(row)
    links = {}
    for key, entries in grouped.items():
        minimum = 1200
        for r in entries:
            if r.get("transfer_type") not in ("0", "2") or any(
                r.get(k) for k in ("from_route_id", "to_route_id", "from_trip_id", "to_trip_id")):
                break
            try:
                seconds = int(r.get("min_transfer_time") or 0)
            except (TypeError, ValueError):
                break
            if seconds < 0 or (r["transfer_type"] == "2" and not r.get("min_transfer_time")):
                break
            minimum = max(minimum, seconds)
        else:
            links[key] = minimum
    return links, [{"from_stop_id": a, "to_stop_id": b, "rules": entries,
                    "minimum_seconds": links.get((a,b))}
                   for (a,b), entries in sorted(grouped.items())]


def targeted(scope):
    full = plan(scope, "all")
    return {role: {p for p in pairs if "chatenois" in p or "paris" in p}
            for role, pairs in full.items()}


def scan(feed, scope):
    url, source = SOURCES[feed]
    raw, final = download_feed(feed, source=(url, source))
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        if feed == "fluo_integrated":
            final = validate_batch_source(feed, final, z)
        elif stable_final_url(final) != url:
            raise ValueError("Unexpected SNCF download redirect")
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        mapping = inventory(feed, stops)
        links, evidence = directed_links(feed, stops, list(rows(z, "transfers.txt")))
        identities = set(mapping.values())
        results = []
        for day in DAYS:
            cal = calendar_metadata(z, day)
            roles, retained = {}, []
            for role, pairs in targeted(scope).items():
                mapped = {p for p in pairs if set(p) <= identities}
                candidates, stats = collect(
                    z, day, mapped, max_transfers=2, rail_only=feed == "sncf",
                    public_only=True, include_metadata=True, station_matches=mapping,
                    endpoint_aliases={}, transfer_links=links, departure_window=WINDOWS[role],
                ) if mapped and cal["date_covered"] and cal["active_services"] else ([], {})
                for c in candidates:
                    if (c["base_id"], c["destination_id"]) not in mapped:
                        raise ValueError("Out-of-scope candidate")
                    if c["valid_for_2027"] is not False or c["return_verified"] is not False:
                        raise ValueError("Unexpected promotion")
                    for conn in c["connections"]:
                        a,b = conn["from_stop_id"],conn["to_stop_id"]
                        if a != b and links.get((a,b)) != conn["minimum_seconds"]:
                            raise ValueError("Unreviewed cross-stop connection")
                roles[role] = {"planned": sorted(pairs), "mapped": sorted(mapped),
                               "candidates": candidates, "diagnostics": stats}
                retained.extend(candidates)
            results.append({"service_date": day.isoformat(), "calendar": cal,
                            "roles": roles, "source_rows": common.retain(z, retained, stops, day)})
    return {"schema_version": 1, "feed": feed, "source_url": source, "download_url": url,
            "final_url": stable_final_url(final), "sha256": hashlib.sha256(raw).hexdigest(),
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "transfer_evidence": evidence, "days": results, "promotion_count": 0,
            "valid_for_2027": False, "return_verified": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=SOURCES, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    data = scan(args.feed, json.loads(SCOPE.read_text(encoding="utf-8")))
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("BASE04A_INTERCHANGE", json.dumps({
        "feed": args.feed, "links": sum(e["minimum_seconds"] is not None for e in data["transfer_evidence"]),
        "days": [{"date": d["service_date"], "roles": {role: {
            "mapped": len(r["mapped"]), "candidate_count": len(r["candidates"]),
            "chatenois": sum("chatenois" in (c["base_id"],c["destination_id"]) for c in r["candidates"]),
            "paris_minutes": {c["base_id"] if role == "outbound" else c["destination_id"]:
                              c["duration_seconds"] // 60 for c in r["candidates"]
                              if "paris" in (c["base_id"],c["destination_id"])}
        } for role,r in d["roles"].items()}} for d in data["days"]]
    }), flush=True)


if __name__ == "__main__":
    main()
