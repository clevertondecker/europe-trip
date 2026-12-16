"""Reproduce the conservative BASE04E SNCF/Fluo corridor screen.

Read-only research. ZIPs must match the retained BASE04A manifest.
No production admission, no independent corroboration or return guarantee.
"""
import argparse
import collections
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import zipfile

from tools.base04e_gap_inventory import PRIORITY

BASES = ("benfeld", "brumath", "rouffach", "barr", "chatenois")
PINS = {
    "sncf": "6f2a6664464e643828bf9018ed26d09041c3dca37695a61d709d1e76a8b8c05f",
    "fluo": "7f88111ed241a31c16c825cbf43e9cd620696cea8299e07873f63fdf3e77538e",
}
OLD = {"benfeld": {"mulhouse", "saverne", "selestat", "strasbourg"},
       "brumath": {"nancy", "saverne", "selestat", "strasbourg"},
       "rouffach": {"colmar", "mulhouse", "strasbourg"},
       "barr": {"selestat", "strasbourg"}, "chatenois": set()}


def seconds(s):
    h, m, z = map(int, s.split(":"))
    return h*3600 + m*60 + z


def uic(s):
    m = re.fullmatch(r"(?:StopPoint:OCETrain TER-|StopPoint:OCETGV INOUI-|SNCF:OCETrainTER|SNCF:OCETGVINOUI)(\d{8})", s)
    return m[1] if m else None


def read_archive(path, pin):
    if hashlib.sha256(path.read_bytes()).hexdigest() != pin:
        raise ValueError("BASE04A archive hash mismatch")
    with zipfile.ZipFile(path) as z:
        if len(z.namelist()) != 1:
            raise ValueError("Unexpected archive entries")
        return json.loads(z.read(z.namelist()[0]))


def index_day(day, feed):
    raw = day["source_rows"]
    stops = {s["stop_id"]: s for s in raw["stops"]}
    trips = {t["trip_id"]: t for t in raw["trips"]}
    routes = {r["route_id"]: r for r in raw["routes"]}
    times = {(t["trip_id"], t["stop_id"], int(t["stop_sequence"])): t for t in raw["stop_times"]}
    calendars = {c["service_id"]: c for c in raw["calendar"]}
    ex = collections.defaultdict(list)
    for e in raw["calendar_dates"]:
        ex[e["service_id"]].append(e)
    freq = {f["trip_id"] for f in raw["frequencies"]}
    day_key = day["service_date"].replace("-", "")
    weekday = date.fromisoformat(day["service_date"]).strftime("%A").lower()
    rows = collections.defaultdict(list)
    for i, seg in enumerate(day["segments"]):
        if len(seg["legs"]) != 1:
            continue
        l = seg["legs"][0]
        tid = l["trip_id"]
        a, b = l["origin_stop_id"], l["destination_stop_id"]
        ua, ub = uic(a), uic(b)
        if not ua or not ub or ua == ub or l["route_type"] != "2" or tid in freq or ":CTE:" in tid:
            continue
        m = re.match(r"(?:SNCF:)?OCESN(\d+)F\d+", tid)
        if not m:
            continue
        no = str(int(m[1]))
        t = trips[tid]
        r = routes[t["route_id"]]
        sa, sb = stops[a], stops[b]
        x, y = times[tid, a, l["origin_stop_sequence"]], times[tid, b, l["destination_stop_sequence"]]
        sid = t["service_id"]
        exceptions = [q["exception_type"] for q in ex[sid] if q["date"] == day_key]
        cal = calendars.get(sid)
        active = exceptions == ["1"] or (not exceptions and cal and cal["start_date"] <= day_key <= cal["end_date"] and cal[weekday] == "1")
        if not active or no != str(t.get("trip_headsign", "")).lstrip("0") or t["route_id"] != l["route_id"] or t["service_id"] != l["service_id"] or r["route_type"] != "2":
            continue
        if x["pickup_type"] not in ("", "0") or y["drop_off_type"] not in ("", "0") or int(x["stop_sequence"]) >= int(y["stop_sequence"]):
            continue
        if seconds(x["departure_time"]) != l["departure_seconds"] or seconds(y["arrival_time"]) != l["arrival_seconds"] or not 0 <= l["departure_seconds"] < l["arrival_seconds"] < 86400 or l["departure_seconds"] % 60 or l["arrival_seconds"] % 60:
            continue
        if not sa.get("parent_station") or not sb.get("parent_station"):
            continue
        if feed == "sncf" and (sa["parent_station"] != "StopArea:OCE"+ua or sb["parent_station"] != "StopArea:OCE"+ub):
            continue
        if feed == "fluo" and not all(s["parent_station"].startswith("ST:") for s in (sa, sb)):
            continue
        k = (seg["base_id"], seg["destination_id"], ua, ub, no, l["departure_seconds"], l["arrival_seconds"])
        rows[k].append({"index": i, "a": sa, "b": sb, "trip": tid, "path": l.get("reviewed_hub_path", []),
                        "route": r["route_id"], "a_time": x, "b_time": y, "calendar": cal, "exceptions": ex[sid]})
    return rows


def connection(a, b, rules):
    ka, kb = a["key"], b["key"]
    wait = kb[5] - ka[6]
    if not 1200 <= wait <= 7200 or ka[3] != kb[2] or ka[4] == kb[4]:
        return False
    if any(a[f]["trip"] == b[f]["trip"] or a[f]["b"]["parent_station"] != b[f]["a"]["parent_station"] or a[f]["b"]["stop_name"] != b[f]["a"]["stop_name"] for f in ("s", "f")):
        return False
    path = a["s"]["path"] + b["s"]["path"][1:]
    if len(set(path)) != len(path):
        return False
    stopa, stopb = a["f"]["b"], b["f"]["a"]
    relevant = [r for r in rules if r["from_stop_id"] in (stopa["stop_id"], stopa["parent_station"]) and r["to_stop_id"] in (stopb["stop_id"], stopb["parent_station"])]
    for r in relevant:
        if r["transfer_type"] not in ("0", "2") or int(r.get("min_transfer_time") or 0) > wait or any(r.get(k) for k in ("from_route_id", "to_route_id", "from_trip_id", "to_trip_id")):
            return False
    return True


def screen(sncf, fluo):
    found = collections.defaultdict(list)
    counts = []
    if [d["service_date"] for d in sncf["days"]] != [d["service_date"] for d in fluo["days"]]:
        raise ValueError("Mismatched service dates")
    for ds, df in zip(sncf["days"], fluo["days"]):
        service_date = ds["service_date"]
        s_index, f_index = index_day(ds, "sncf"), index_day(df, "fluo")
        adj = collections.defaultdict(list)
        allrows = []
        for k in sorted(s_index.keys() & f_index.keys()):
            if len(s_index[k]) != 1 or len(f_index[k]) != 1:
                continue
            s, f = s_index[k][0], f_index[k][0]
            if any(s[x]["stop_name"] != f[x]["stop_name"] for x in ("a", "b")) or s["path"] != f["path"]:
                continue
            if s["route"].removeprefix("FR:Line::").rstrip(":").lower() != f["route"].removeprefix("SNCF::").rstrip(":").lower():
                continue
            if len(set(s["path"])) != len(s["path"]):
                continue
            row = {"key": k, "sncf_index": s["index"], "fluo_index": f["index"], "s": s, "f": f}
            adj[k[0]].append(row)
            allrows.append(row)
        counts.append([service_date, len(s_index.keys() & f_index.keys()), len(allrows)])
        rules = df["source_rows"]["transfers"]
        for base in BASES:
            for dest in PRIORITY:
                for role, origin, target, window in (("outbound", base, dest, (21600, 43200)), ("inbound", dest, base, (54000, 79200))):
                    for a in adj[origin]:
                        k = a["key"]
                        if not window[0] <= k[5] < window[1]:
                            continue
                        if k[1] == target:
                            found[base, dest, role].append((k[6]-k[5], service_date, [a]))
                            continue
                        if target in a["s"]["path"]:
                            continue
                        for b in adj[k[1]]:
                            q = b["key"]
                            if q[1] == target and connection(a, b, rules):
                                found[base, dest, role].append((q[6]-k[5], service_date, [a, b]))
    out = []
    for (base, dest, role), candidates in sorted(found.items()):
        duration, service_date, legs = min(candidates, key=lambda x: (x[0], len(x[2]), x[1], x[2][0]["key"][5]))
        out.append({"base": base, "dest": dest, "role": role, "date": service_date, "minutes": duration//60,
                    "legs": [{"k": list(l["key"]), "sncf_index": l["sncf_index"], "fluo_index": l["fluo_index"]} for l in legs]})
    return {"counts": counts, "rows": out, "admitted_count": 0, "valid_for_2027": False, "return_verified": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sncf", required=True, type=Path)
    p.add_argument("--fluo", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    result = screen(read_archive(args.sncf, PINS["sncf"]), read_archive(args.fluo, PINS["fluo"]))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("BASE04E_REPLAY", json.dumps({"directions": len(result["rows"]), "new_outbound": {
        b: sum(r["base"] == b and r["role"] == "outbound" and r["dest"] not in OLD[b] for r in result["rows"]) for b in BASES}}), flush=True)


if __name__ == "__main__":
    main()
