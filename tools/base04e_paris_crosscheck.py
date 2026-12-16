"""Read-only Paris pilot crosscheck against retained BASE04A GTFS extracts.

Usage: python tools/base04e_paris_crosscheck.py DIRECTORY
DIRECTORY contains the 30 original Transitous JSONs and the two corridor ZIPs.
This is a research screen, not a REC06 admission or independent confirmation.
"""
import collections
import hashlib
import json
import re
import sys
import unicodedata
import zipfile
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Paris")
BASES = ("benfeld", "brumath", "barr", "rouffach", "chatenois")
DAYS = (("2026-12-19", ""), ("2026-12-20", "(2)"), ("2026-12-22", "(1)"))
RAIL = {"REGIONAL_RAIL", "HIGHSPEED_RAIL", "LONG_DISTANCE_RAIL", "RAIL"}
PINS = {"sncf": "6f2a6664464e643828bf9018ed26d09041c3dca37695a61d709d1e76a8b8c05f",
        "fluo": "7f88111ed241a31c16c825cbf43e9cd620696cea8299e07873f63fdf3e77538e"}


def norm(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower())


def seconds(t):
    h, m, s = map(int, t.split(":"))
    return h * 3600 + m * 60 + s


def dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(TZ)


def local_sec(s):
    d = dt(s)
    return d.hour * 3600 + d.minute * 60 + d.second


def index(directory, feed):
    path = directory / f"base04e-{feed}-corridors.zip"
    pin = hashlib.sha256(path.read_bytes()).hexdigest()
    if pin != PINS[feed]:
        raise ValueError(f"Unexpected archive hash: {feed}")
    with zipfile.ZipFile(path) as z:
        data = json.loads(z.read(z.namelist()[0]))
    out = {}
    for day in data["days"]:
        key = day["service_date"]
        raw = day["source_rows"]
        stops = {s["stop_id"]: s for s in raw["stops"]}
        routes = {r["route_id"]: r for r in raw["routes"]}
        cal = {c["service_id"]: c for c in raw["calendar"]}
        exc, times = collections.defaultdict(list), collections.defaultdict(list)
        for e in raw["calendar_dates"]:
            if e["date"] == key.replace("-", ""):
                exc[e["service_id"]].append(e["exception_type"])
        for t in raw["stop_times"]:
            times[t["trip_id"]].append(t)
        freq = {f["trip_id"] for f in raw["frequencies"]}
        by = collections.defaultdict(list)
        for t in raw["trips"]:
            tid, sid = t["trip_id"], t["service_id"]
            m = re.match(r"(?:SNCF:)?OCESN(\d+)F\d+", tid)
            if not m or tid in freq or routes[t["route_id"]]["route_type"] != "2":
                continue
            c = cal.get(sid)
            daystr = key.replace("-", "")
            wd = date.fromisoformat(key).strftime("%A").lower()
            active = exc[sid] == ["1"] or (not exc[sid] and c and c["start_date"] <= daystr <= c["end_date"] and c[wd] == "1")
            if not active:
                continue
            no = str(int(m[1]))
            for a in times[tid]:
                if a["pickup_type"] not in ("", "0"):
                    continue
                for b in times[tid]:
                    if int(b["stop_sequence"]) <= int(a["stop_sequence"]) or b["drop_off_type"] not in ("", "0"):
                        continue
                    sa, sb = stops[a["stop_id"]], stops[b["stop_id"]]
                    dep, arr = seconds(a["departure_time"]), seconds(b["arrival_time"])
                    if not 0 <= dep < arr < 86400:
                        continue
                    k = (no, norm(sa["stop_name"]), norm(sb["stop_name"]), dep, arr)
                    by[k].append({"trip_id": tid, "service_id": sid, "route_id": t["route_id"],
                                  "from_stop": a["stop_id"], "to_stop": b["stop_id"],
                                  "from_sequence": a["stop_sequence"], "to_sequence": b["stop_sequence"]})
        out[key] = by
    return out


def replay(directory):
    idx = {f: index(directory, f) for f in PINS}
    rows = []
    counts = collections.Counter()
    for base in BASES:
        for day, suffix in DAYS:
            for direction, stem in (("outbound", base + "_paris"), ("inbound", "paris_" + base)):
                p = directory / (stem + suffix + ".json")
                raw = p.read_bytes()
                for n, i in enumerate(json.loads(raw)["itineraries"]):
                    rail = [l for l in i["legs"] if l["mode"] != "WALK"]
                    matches = []
                    all_rail = all(l["mode"] in RAIL for l in rail)
                    for l in rail:
                        if l["mode"] not in RAIL:
                            matches.append({"mode": l["mode"], "service": l.get("displayName"), "status": "non_rail"})
                            continue
                        no = l.get("tripShortName", "")
                        k = (str(int(no)) if no.isdigit() else no, norm(l["from"]["name"]), norm(l["to"]["name"]),
                             local_sec(l["startTime"]), local_sec(l["endTime"]))
                        same_day = dt(l["startTime"]).date().isoformat() == day and dt(l["endTime"]).date().isoformat() == day
                        found = {f: idx[f][day].get(k, []) if same_day else [] for f in idx}
                        status = "both" if all(len(v) == 1 for v in found.values()) else "one" if any(len(v) == 1 for v in found.values()) else "unmatched"
                        counts[status] += 1
                        matches.append({"service": l.get("displayName"), "key": k, "status": status, "matches": found})
                    gaps = [int((dt(b["startTime"]) - dt(a["endTime"])).total_seconds() / 60) for a, b in zip(rail, rail[1:])]
                    same = all(a["to"].get("stopId") == b["from"].get("stopId") for a, b in zip(rail, rail[1:]))
                    valid = (all_rail and bool(rail) and all(m["status"] == "both" for m in matches)
                             and all(g >= 20 for g in gaps) and same
                             and all(l.get("scheduled") and not l.get("cancelled") for l in rail)
                             and dt(i["endTime"]).date().isoformat() == day)
                    rows.append({"base": base, "date": day, "direction": direction, "file": p.name,
                                 "sha256": hashlib.sha256(raw).hexdigest(), "index": n,
                                 "elapsed_min": i["duration"] // 60, "start": dt(i["startTime"]).isoformat(),
                                 "end": dt(i["endTime"]).isoformat(), "gaps_min": gaps, "same_stop": same,
                                 "all_rail": all_rail, "matches": matches, "both_feed_chain": valid})
    return rows, counts


def main():
    directory = Path(sys.argv[1])
    rows, counts = replay(directory)
    result = {"schema_version": 1, "archive_sha256": PINS,
              "source": "user Transitous responses and retained GTFS extracts; same operator not independent",
              "admitted_count": 0, "valid_for_2027": False, "return_verified": False, "rows": rows}
    (directory / "base04e_paris_crosscheck.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(dict(counts), "chains", sum(r["both_feed_chain"] for r in rows))


if __name__ == "__main__":
    main()
