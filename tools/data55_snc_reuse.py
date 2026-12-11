"""Collect exact original SNCF rows for previously reviewed chains, candidate-only."""
import datetime as dt
import hashlib
import io
import json
import zipfile
from tools.data37_gtfs_candidates import download_feed, check_archive, rows, active_services
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect
from rec06_data52_crossfeed import CAPTURES as D52
from rec06_data53_crossfeed import CAPTURES as D53

DAY = dt.date(2026, 12, 20)
CODES = {"87214056", "87212027", "85000109", "87212225", "87182063"}
FIXED = {D52["ter96281"]["trip_id"], D53["ter38s"]["trip_id"]}


def main():
    raw, final = download_feed("sncf", source=SOURCES["sncf"])
    digest = hashlib.sha256(raw).hexdigest()
    if digest != PINNED["sncf"] or not verified_redirect("sncf", final):
        raise ValueError("Unreviewed archive")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, "sncf")
        active = active_services(z, DAY)
        trips = {r["trip_id"]: r for r in rows(z, "trips.txt") if r["service_id"] in active}
        routes = {r["route_id"]: r for r in rows(z, "routes.txt") if r["route_type"] == "2"}
        trips = {k: v for k, v in trips.items() if v["route_id"] in routes}
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
        endpoint_ids = {k for k in stops if any(k.endswith("-" + c) for c in CODES)}
        selected = {}
        for r in rows(z, "stop_times.txt"):
            if r["trip_id"] in trips and r["stop_id"] in endpoint_ids:
                selected.setdefault(r["trip_id"], []).append(r)
        keep = set(FIXED)
        for tid, ss in selected.items():
            for a in ss:
                if a["pickup_type"] != "0" or not a["stop_id"].endswith("-87212027"):
                    continue
                if not "19:59:00" <= a["departure_time"] <= "22:30:00":
                    continue
                for b in ss:
                    if (b["drop_off_type"] == "0" and b["stop_id"].endswith("-87212225")
                            and int(a["stop_sequence"]) < int(b["stop_sequence"])
                            and a["departure_time"] < b["arrival_time"] < "24:00:00"):
                        keep.add(tid)
        if not keep <= set(selected):
            raise ValueError("Missing exact earlier trip")
        t = [trips[k] for k in sorted(keep)]
        services = {r["service_id"] for r in t}
        routeids = {r["route_id"] for r in t}
        times = [r for k in sorted(keep) for r in selected[k]]
        stopids = {r["stop_id"] for r in times}
        stopids |= {stops[k].get("parent_station") for k in stopids}
        out = {"sha256": digest, "service_date": DAY.isoformat(), "trips": t,
               "routes": [routes[k] for k in sorted(routeids)],
               "calendar": [r for r in rows(z, "calendar.txt") if r["service_id"] in services],
               "calendar_dates": [r for r in rows(z, "calendar_dates.txt") if r["service_id"] in services and r["date"] == DAY.strftime("%Y%m%d")],
               "frequencies": [r for r in rows(z, "frequencies.txt") if r["trip_id"] in keep],
               "stops": [stops[k] for k in sorted(stopids - {None, ""})],
               "stop_times": times,
               "transfer_rules": [r for r in rows(z, "transfers.txt") if r.get("from_stop_id") in stopids and r.get("to_stop_id") in stopids],
               "promotion_count": 0}
    with open("data55-snc-reuse.json", "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    for key, value in out.items():
        print("DATA55_REUSE", key, json.dumps(value, ensure_ascii=False))


if __name__ == "__main__":
    main()
