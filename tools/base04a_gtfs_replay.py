"""Replay retained BASE04A GTFS extracts and reconcile directional coverage.

Offline only. Structural checks do not admit a journey or establish independent
corroboration. Pass the original Actions ZIP archives, not reconstructed files.
"""
import argparse
from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04a_gtfs_pilot import DAYS, WINDOWS, plan, SCOPE
from tools.data37_gtfs_candidates import minutes, allowed, public_route_type

LEDGER = SCOPE.with_name("base04a_gtfs_round1_coverage.json")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def direction_key(pair, role):
    a, b = pair
    return (a, b, role) if role == "outbound" else (b, a, role)


def replay(archive, meta, scope, service_dates):
    raw = archive.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == meta["zip_sha256"], "artifact hash")
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist()) == 1, "unexpected artifact entries")
        data = json.loads(z.read(z.namelist()[0]))
    require(data["feed"] == meta["feed"] and data["sha256"] == meta["archive_sha256"]
            and data["phase"] == "all" and data["promotion_count"] == 0
            and data["valid_for_2027"] is False, "artifact identity")
    require([d["service_date"] for d in data["days"]] == service_dates, "sample dates")
    found, mapped = set(), set()
    count = 0
    for sample in data["days"]:
        day = date.fromisoformat(sample["service_date"])
        stamp = day.strftime("%Y%m%d")
        source = sample["source_rows"]
        trips = {r["trip_id"]: r for r in source["trips"]}
        routes = {r["route_id"]: r for r in source["routes"]}
        stops = {r["stop_id"]: r for r in source["stops"]}
        times = {(r["trip_id"], r["stop_id"], int(r["stop_sequence"])): r
                 for r in source["stop_times"]}
        active = {r["service_id"] for r in source["calendar"]
                  if r["start_date"] <= stamp <= r["end_date"]
                  and r[day.strftime("%A").lower()] == "1"}
        active |= {r["service_id"] for r in source["calendar_dates"]
                   if r["date"] == stamp and r["exception_type"] == "1"}
        active -= {r["service_id"] for r in source["calendar_dates"]
                   if r["date"] == stamp and r["exception_type"] == "2"}
        for role, pairs in plan(scope, "all").items():
            entry = sample["roles"][role]
            planned = set(map(tuple, entry["planned"]))
            eligible = set(map(tuple, entry["mapped"]))
            require(planned == pairs and eligible <= planned
                    and set(map(tuple, entry["unmapped"])) == planned - eligible, "scope mismatch")
            mapped |= {direction_key(p, role) for p in eligible}
            seen = set()
            for c in entry["candidates"]:
                pair = (c["base_id"], c["destination_id"])
                require(pair in eligible and pair not in seen, "candidate scope/duplicate")
                seen.add(pair)
                count += 1
                legs = c["legs"]
                require(c["service_date"] == sample["service_date"] and c["status"] == "candidate_only"
                        and c["valid_for_2027"] is False and c["return_verified"] is False
                        and 1 <= len(legs) <= 3 and c["transfers"] == len(legs)-1, "candidate contract")
                require(WINDOWS[role][0] <= legs[0]["departure_seconds"] < WINDOWS[role][1]
                        and c["duration_seconds"] == legs[-1]["arrival_seconds"] - legs[0]["departure_seconds"],
                        "journey clocks")
                for l in legs:
                    trip = trips[l["trip_id"]]
                    route = routes[l["route_id"]]
                    origin = times[(l["trip_id"], l["origin_stop_id"], l["origin_stop_sequence"])]
                    dest = times[(l["trip_id"], l["destination_stop_id"], l["destination_stop_sequence"])]
                    require(trip["route_id"] == l["route_id"] and trip["service_id"] == l["service_id"]
                            and l["service_id"] in active and route["route_type"] == l["route_type"]
                            and public_route_type(l["route_type"]), "trip, route or calendar")
                    require(l["origin_stop_id"] in stops and l["destination_stop_id"] in stops
                            and l["origin_stop_sequence"] < l["destination_stop_sequence"]
                            and minutes(origin["departure_time"]) == l["departure_seconds"]
                            and minutes(dest["arrival_time"]) == l["arrival_seconds"]
                            and allowed(origin, "pickup_type") and allowed(dest, "drop_off_type"),
                            "stop times or boarding permissions")
                for left, right in zip(legs, legs[1:]):
                    require(left["destination_stop_id"] == right["origin_stop_id"]
                            and right["departure_seconds"] - left["arrival_seconds"] >= 1200,
                            "unreviewed transfer")
                found.add(direction_key(pair, role))
            require(set(map(tuple, entry["no_candidate"])) == eligible - seen, "missing outcomes")
    require((count, len(found), len(mapped)) ==
            (meta["observations"], meta["unique_candidates"], meta["mapped_relations"]), "source totals")
    return found, mapped


def reconcile(ledger, scope, archives):
    found = set()
    mapped_by_feed = {}
    for meta in ledger["sources"]:
        feed = meta["feed"]
        f, m = replay(archives[feed], meta, scope, ledger["service_dates"])
        found |= f
        mapped_by_feed[feed] = m
    expected = {(b, d, role) for b in scope["base_ids"] for d in scope["destination_ids"]
                for role in ("outbound", "inbound")}
    recorded = set()
    totals = Counter()
    for row in ledger["rows"]:
        key = row["base_id"], row["destination_id"], row["direction"]
        require(key in expected and key not in recorded, "ledger scope")
        recorded.add(key)
        feeds = [m["feed"] for m in ledger["sources"] if key in mapped_by_feed[m["feed"]]]
        status = "candidate_only" if key in found else "mapped_no_candidate" if feeds else "unmapped_in_sampled_feeds"
        require(row["mapped_feeds"] == feeds and row["status"] == status
                and row["qualified"] is False and row["return_verified"] is False
                and row["valid_for_2027"] is False, "ledger classification")
        totals[status] += 1
    require(recorded == expected and dict(totals) == ledger["status_counts"]
            and ledger["qualified_count"] == 0, "ledger completeness")
    return dict(totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sncf", type=Path, required=True)
    parser.add_argument("--fluo", type=Path, required=True)
    args = parser.parse_args()
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    scope = json.loads(SCOPE.read_text(encoding="utf-8"))
    print(json.dumps(reconcile(ledger, scope, {"sncf": args.sncf, "fluo_integrated": args.fluo}), sort_keys=True))


if __name__ == "__main__":
    main()
