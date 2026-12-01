"""Recheck exported DATA40B candidates against original GTFS source bytes.

Read-only; a new feed digest is not proof of the old snapshot. Preserve source rows
and distinguish reproducibility from REC06 admission.
"""
import argparse
from collections import defaultdict
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import zipfile
from tools.data37_gtfs_candidates import (
    download_feed, check_archive, rows, minutes, active_services, allowed
)
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url

def pair(c):
    return c["base_id"], c["destination_id"]

def audit(report, baseline, raw, final):
    day = dt.date.fromisoformat(report["service_date"])
    date_key = day.strftime("%Y%m%d")
    weekday = day.strftime("%A").lower()
    feed = report["feed"]
    digest = hashlib.sha256(raw).hexdigest()
    out = {"feed": feed, "service_date": day.isoformat(), "old_sha256": report["sha256"],
           "fresh_sha256": digest, "download_url": stable_final_url(final),
           "candidate_count": len(report["candidates"]), "promotions": 0, "results": []}
    if digest != report["sha256"]:
        out["status"] = "snapshot_changed_not_reproduced"
        return out
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        calendar = calendar_metadata(z, day)
        active = active_services(z, day)
        candidates = report["candidates"]
        trip_ids = {l["trip_id"] for c in candidates for l in c["legs"]}
        stop_ids = {l[k] for c in candidates for l in c["legs"]
                    for k in ("origin_stop_id", "destination_stop_id")}
        trips = {r["trip_id"]: r for r in rows(z, "trips.txt") if r["trip_id"] in trip_ids}
        routes = {r["route_id"]: r for r in rows(z, "routes.txt")
                  if r["route_id"] in {t["route_id"] for t in trips.values()}}
        stops = {r["stop_id"]: r for r in rows(z, "stops.txt") if r["stop_id"] in stop_ids}
        service_ids = {t["service_id"] for t in trips.values()}
        regular = defaultdict(list)
        exceptions = defaultdict(list)
        for r in rows(z, "calendar.txt"):
            if r["service_id"] in service_ids:
                regular[r["service_id"]].append(r)
        for r in rows(z, "calendar_dates.txt"):
            if r["service_id"] in service_ids and r["date"] == date_key:
                exceptions[r["service_id"]].append(r)
        times = defaultdict(list)
        for r in rows(z, "stop_times.txt"):
            if r["trip_id"] in trip_ids:
                times[r["trip_id"]].append(r)
        frequency = {r["trip_id"] for r in rows(z, "frequencies.txt") if r["trip_id"] in trip_ids}
        transfers = defaultdict(list)
        for r in rows(z, "transfers.txt"):
            if r.get("from_stop_id") in stop_ids and r.get("to_stop_id") in stop_ids:
                transfers[r["from_stop_id"], r["to_stop_id"]].append(r)
        inventory = {r["stop_id"]: r for r in report["station_inventory"]}
        for c in candidates:
            problems = []
            evidence = []
            key = pair(c)
            def need(ok, reason):
                if not ok:
                    problems.append(reason)
            need(key in baseline and not baseline[key]["documented"] and not baseline[key]["usable"], "already_covered_or_missing_baseline")
            need(c["service_date"] == day.isoformat() and calendar["date_covered"], "date")
            legs = c["legs"]
            need(c["duration_seconds"] == legs[-1]["arrival_seconds"] - legs[0]["departure_seconds"], "duration")
            need(c["transfers"] == len(legs)-1 == len(c["connections"]), "transfer_count")
            need(len({l["trip_id"] for l in legs}) == len(legs), "repeat_trip")
            for l in legs:
                t = trips.get(l["trip_id"])
                if t is None:
                    problems.append("missing_trip")
                    continue
                route = routes[t["route_id"]]
                sid = t["service_id"]
                reg, exc = regular[sid], exceptions[sid]
                calendar_ok = (any(r["start_date"] <= date_key <= r["end_date"] and r[weekday] == "1" for r in reg)
                               or any(r["exception_type"] == "1" for r in exc)) and not any(r["exception_type"] == "2" for r in exc)
                need(sid in active and calendar_ok and sid == l["service_id"], "inactive_or_wrong_service")
                need(t["route_id"] == l["route_id"] and route["route_type"] == l["route_type"], "route_mismatch")
                need(route["route_type"] == "2" or 100 <= int(route["route_type"]) <= 117, "nonrail")
                need(t["trip_id"] not in frequency, "frequency_template")
                actual = times[t["trip_id"]]
                start = [r for r in actual if r["stop_id"] == l["origin_stop_id"] and int(r["stop_sequence"]) == l["origin_stop_sequence"]]
                end = [r for r in actual if r["stop_id"] == l["destination_stop_id"] and int(r["stop_sequence"]) == l["destination_stop_sequence"]]
                need(len(start) == len(end) == 1, "ambiguous_or_missing_stop_time")
                if len(start) != 1 or len(end) != 1:
                    continue
                x, y = start[0], end[0]
                need(minutes(x["departure_time"]) == l["departure_seconds"] and minutes(y["arrival_time"]) == l["arrival_seconds"], "clock_mismatch")
                need(int(x["stop_sequence"]) < int(y["stop_sequence"]) and l["arrival_seconds"] > l["departure_seconds"], "sequence")
                need(allowed(x, "pickup_type") and allowed(y, "drop_off_type"), "boarding_restriction")
                for role, point in (("origin", x), ("destination", y)):
                    s = stops[point["stop_id"]]
                    need(s["stop_name"] == l[role+"_stop"] and s.get("location_type", "") in ("", "0"), "stop_identity")
                evidence.append({"trip": t, "route": route, "calendar": reg, "exceptions": exc,
                                 "origin_time": x, "destination_time": y,
                                 "origin_stop": stops[x["stop_id"]], "destination_stop": stops[y["stop_id"]]})
            for identity, sid in ((key[0], legs[0]["origin_stop_id"]), (key[1], legs[-1]["destination_stop_id"])):
                entry = inventory.get(sid, {})
                need(identity in entry.get("routing_labels", []), "endpoint_label")
                if identity == "luxembourg":
                    s = stops[sid]
                    need(abs(float(s["stop_lat"])-49.59997) <= .015 and abs(float(s["stop_lon"])-6.13424) <= .015, "luxembourg_homonym")
            connection_evidence = []
            for l, r, conn in zip(legs, legs[1:], c["connections"]):
                a, b = l["destination_stop_id"], r["origin_stop_id"]
                wait = r["departure_seconds"]-l["arrival_seconds"]
                published = transfers[a,b]
                need(a == b == conn["from_stop_id"] == conn["to_stop_id"], "different_stop")
                need(wait == conn["wait_seconds"] and 1200 <= wait <= 10800 and wait >= conn["minimum_seconds"], "wait_outside_review_bounds")
                # Fail closed on explicit prohibitions and minimum times.
                need(not any(x.get("transfer_type") == "3" for x in published), "prohibited_transfer")
                need(all(wait >= int(x.get("min_transfer_time") or 0) for x in published), "published_transfer_minimum")
                connection_evidence.append({"from_stop_id": a, "to_stop_id": b, "wait_seconds": wait, "published_rules": published})
            out["results"].append({"pair": key, "duration_seconds": c["duration_seconds"], "transfers": c["transfers"],
                 "status": "raw_rows_reproduced" if not problems else "held",
                 "problems": sorted(set(problems)), "legs": evidence, "connections": connection_evidence})
        out["status"] = "raw_snapshot_reproduced"
        out["calendar"] = calendar
        return out

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", type=Path, required=True)
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report = json.loads(a.report.read_text())
    baseline = {pair(c): c for c in json.loads(a.baseline.read_text())["pairs"]}
    assert report["run_id"] == "46553604823" and report["commit"] == "83a51d0e731cc2974753c8e7546170c26d8a3784"
    assert len(baseline) == 2006
    raw, final = download_feed(report["feed"], source=(report["requested_download_url"], report["source_url"]))
    result = audit(report, baseline, raw, final)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
    print("DATA40B_RAW_AUDIT", json.dumps({k:v for k,v in result.items() if k!="results"}))
    for r in result["results"]:
        print("DATA40B_RAW_PAIR", json.dumps({k:r[k] for k in ("pair","duration_seconds","status","problems")}))
if __name__ == "__main__":
    main()
