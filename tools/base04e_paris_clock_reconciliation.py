"""Explain the 33 exact-clock mismatches using frozen BASE04A captures.

Only a shared-operator departure-clock concordance. Never replace an
arrival with a departure or infer a general Fluo transformation.
"""
import argparse
import collections
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import zipfile

from tools.base04e_paris_fluo_gap import QUEUE, STATIONS, load_queue, seconds

PINS = {
    "sncf": "6f2a6664464e643828bf9018ed26d09041c3dca37695a61d709d1e76a8b8c05f",
    "fluo": "7f88111ed241a31c16c825cbf43e9cd620696cea8299e07873f63fdf3e77538e",
}


def read(path, feed):
    if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[feed]:
        raise ValueError("Unexpected retained artifact hash")
    with zipfile.ZipFile(path) as z:
        if len(z.namelist()) != 1:
            raise ValueError("Unexpected archive entries")
        return json.loads(z.read(z.namelist()[0]))


def endpoint(stop, feed):
    pattern = (r"StopPoint:OCE(?:Train TER-|TGV INOUI-|ICE-|OUIGO-)(\d{8})"
               if feed == "sncf" else r"SNCF:OCE(?:TrainTER|TGVINOUI|ICE|OUIGO)(\d{8})")
    m = re.fullmatch(pattern, stop["stop_id"])
    if not m:
        return None
    for ident, (uic, parent) in STATIONS.items():
        expected = "StopArea:OCE"+uic if feed == "sncf" else parent
        if m[1] == uic and stop.get("parent_station") == expected:
            return ident
    return None


def capture_index(data, feed):
    result = collections.defaultdict(list)
    for day in data["days"]:
        d = day["service_date"]
        raw = day["source_rows"]
        stops = {s["stop_id"]: s for s in raw["stops"]}
        routes = {r["route_id"]: r for r in raw["routes"]}
        cal = {c["service_id"]: c for c in raw["calendar"]}
        exc, times = collections.defaultdict(list), collections.defaultdict(list)
        for e in raw["calendar_dates"]:
            if e["date"] == d.replace("-", ""):
                exc[e["service_id"]].append(e["exception_type"])
        for t in raw["stop_times"]:
            times[t["trip_id"]].append(t)
        freq = {f["trip_id"] for f in raw["frequencies"]}
        for t in raw["trips"]:
            tid, sid = t["trip_id"], t["service_id"]
            m = re.match(r"(?:SNCF:)?OCESN(\d+)F\d+", tid)
            if not m or tid in freq or routes[t["route_id"]]["route_type"] != "2":
                continue
            no = str(int(m[1]))
            if str(t.get("trip_headsign","")).lstrip("0") != no:
                continue
            c = cal.get(sid)
            daystr = d.replace("-", "")
            wd = date.fromisoformat(d).strftime("%A").lower()
            if not (exc[sid] == ["1"] or (not exc[sid] and c and
                    c["start_date"] <= daystr <= c["end_date"] and c[wd] == "1")):
                continue
            for a in times[tid]:
                sa = stops[a["stop_id"]]
                origin = endpoint(sa, feed)
                if not origin or a.get("pickup_type","") not in ("","0"):
                    continue
                for b in times[tid]:
                    sb = stops[b["stop_id"]]
                    dest = endpoint(sb, feed)
                    if (not dest or dest == origin or b.get("drop_off_type","") not in ("","0")
                            or int(a["stop_sequence"]) >= int(b["stop_sequence"])):
                        continue
                    dep, arr, end_dep = (seconds(a["departure_time"]),
                                         seconds(b["arrival_time"]), seconds(b["departure_time"]))
                    if not 0 <= dep < arr <= end_dep < 86400:
                        continue
                    result[d,no,origin,dest,dep].append({
                        "trip": t, "route": routes[t["route_id"]],
                        "origin": sa, "destination": sb, "origin_time": a,
                        "destination_time": b, "calendar": c,
                        "calendar_exceptions": [e for e in raw["calendar_dates"]
                                                if e["service_id"] == sid and e["date"] == daystr],
                        "arrival_seconds": arr, "destination_departure_seconds": end_dep,
                    })
    return result


def line(c):
    return c["route"]["route_id"].removeprefix("FR:Line::").removeprefix("SNCF::").rstrip(":").lower()


def reconcile(key, left, right):
    # No fuzzy duration match, no tolerance based solely on service number.
    s = [c for c in left if c["arrival_seconds"] == key[-1]]
    if len(s) != 1 or len(right) != 1:
        return None
    s, f = s[0], right[0]
    dwell = s["destination_departure_seconds"] - s["arrival_seconds"]
    if (not 0 < dwell <= 480 or line(s) != line(f)
            or f["arrival_seconds"] != f["destination_departure_seconds"]
            or f["arrival_seconds"] != s["destination_departure_seconds"]):
        return None
    return {"key": list(key), "status": "same_service_different_arrival_semantics",
            "dwell_seconds": dwell, "conservative_arrival_seconds": f["arrival_seconds"],
            "sncf": s, "fluo": f}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sncf", type=Path, required=True)
    p.add_argument("--fluo", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    queue = load_queue(json.loads(QUEUE.read_text(encoding="utf-8")))
    left = capture_index(read(a.sncf, "sncf"), "sncf")
    right = capture_index(read(a.fluo, "fluo"), "fluo")
    captures = [reconcile(k, left[k[:-1]], right[k[:-1]]) for k in sorted(queue)]
    result = {"schema_version": 1, "source_archive_sha256": PINS,
              "records": [c for c in captures if c is not None],
              "unresolved": [list(k) for k,c in zip(sorted(queue), captures) if c is None],
              "independent_corroboration": False, "admitted_count": 0,
              "valid_for_2027": False, "return_verified": False}
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("BASE04E_CLOCK_RECONCILIATION", json.dumps({
        "matched": len(result["records"]), "unresolved": result["unresolved"],
        "dwell_min": dict(collections.Counter(c["dwell_seconds"]//60 for c in result["records"]))}), flush=True)


if __name__ == "__main__":
    main()
