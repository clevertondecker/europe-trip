"""DATA54: final bounded DELFI source check, candidate only.

The manual Transitous lot 3 reports the two through trains from DELFI.
The smaller GTFS.de archives truncate or omit the international services.
Use a date-specific Mobility Database archive of DELFI (CC BY 4.0).
No production writes, inferred through service, or automatic admission.
"""
import argparse
import csv
from datetime import date, datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen
import zipfile

from tools.data37_gtfs_candidates import active_services, rows, norm
from tools.data37_crossfeed_candidates import stable_final_url, calendar_metadata

DAY = date(2026, 12, 20)
URL = "https://files.mobilitydatabase.org/mdb-3215/mdb-3215-202612060002/mdb-3215-202612060002.zip"
SOURCE = "https://mobilitydatabase.org/feeds/gtfs/mdb-3215"
ATTRIBUTION = "Data source: DELFI e.V. (www.delfi.de), via www.opendata-oepnv.de, CC BY 4.0."
MAX_DOWNLOAD = 700_000_000
MAX_EXPANDED = 6_000_000_000
IDS = {"3506040368", "3506006951"}
ENDPOINTS = {
    "offenburg": ({"offenburg", "offenburg bahnhof", "offenburg bf"}, 48.476498, 7.946668),
    "karlsruhe": ({"karlsruhe hauptbahnhof", "karlsruhe hbf"}, 48.993347, 8.401036),
    "interlaken_ost": ({"interlaken ost"}, 46.6906, 7.8690),
    "basel_bad": ({"basel bad bf", "basel badischer bahnhof"}, 47.567287, 7.607805),
    "basel": ({"basel sbb"}, 47.547413, 7.589563),
}
SCOPE = (
    ("ice279_offenburg", "offenburg", "12:31:00", "interlaken_ost", "15:59:00"),
    ("ice279_karlsruhe", "karlsruhe", "12:01:00", "interlaken_ost", "15:59:00"),
    ("ice100_offenburg", "interlaken_ost", "16:59:00", "offenburg", "20:26:00"),
    ("ice279_offenburg_bad", "offenburg", "12:31:00", "basel_bad", "13:36:00"),
    ("ice279_karlsruhe_bad", "karlsruhe", "12:01:00", "basel_bad", "13:36:00"),
    ("ice100_bad_offenburg", "basel_bad", "19:26:00", "offenburg", "20:26:00"),
    ("ice100_basel_offenburg", "basel", "19:16:00", "offenburg", "20:26:00"),
)


def download(path):
    digest = hashlib.sha256()
    size = 0
    req = Request(URL, headers={"User-Agent": "EuropeTripResearch/1.0 (+https://github.com/clevertondecker/europe-trip)"})
    with urlopen(req, timeout=120) as response, path.open("wb") as out:
        final = stable_final_url(response.geturl())
        if final != URL:
            raise ValueError("Unexpected archive redirect")
        while chunk := response.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_DOWNLOAD:
                raise ValueError("Archive exceeds reviewed bound")
            digest.update(chunk)
            out.write(chunk)
    return digest.hexdigest(), size


def retain(z):
    if sum(x.file_size for x in z.infolist()) > MAX_EXPANDED:
        raise ValueError("Expanded archive exceeds reviewed bound")
    cal = calendar_metadata(z, DAY)
    if not cal["date_covered"] or not cal["active_services"]:
        raise ValueError("No active sampled calendar")
    stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
    station = {}
    for sid, row in stops.items():
        for identity, (labels, lat, lon) in ENDPOINTS.items():
            if norm(row["stop_name"]) not in {norm(n) for n in labels}:
                continue
            try:
                close = abs(float(row["stop_lat"])-lat) < .008 and abs(float(row["stop_lon"])-lon) < .012
            except (ValueError, TypeError):
                close = False
            if close:
                station[sid] = identity
    active = active_services(z, DAY)
    agency = {r["agency_id"]: r for r in rows(z, "agency.txt")}
    routes = {r["route_id"]: r for r in rows(z, "routes.txt")
              if r.get("route_type") in ("2", "101", "102", "106")
              and ("fernverkehr" in agency.get(r.get("agency_id"), {}).get("agency_name", "").lower()
                   or r.get("route_short_name") in ("12", "ICE", "ICE 12", "100", "279"))}
    # Retain every active exact-number candidate; the earlier feed scan
    # intentionally exposed raw IDs but omitted type 101 (high-speed rail).
    trips = {r["trip_id"]: r for r in rows(z, "trips.txt")
             if r["service_id"] in active
             and (r["trip_id"] in IDS or (r["route_id"] in routes
                  and (r.get("trip_short_name") or "").lstrip("0") in {"100", "279"}))}
    # CSV tuple iteration avoids allocating a dict for each of ~56M stop times.
    hits = {}
    with z.open("stop_times.txt") as file:
        reader = csv.reader(io.TextIOWrapper(file, encoding="utf-8-sig", newline=""))
        header = next(reader)
        ti, si = header.index("trip_id"), header.index("stop_id")
        for row in reader:
            if row[ti] in trips and row[si] in station:
                hits.setdefault(row[ti], []).append(dict(zip(header, row)))
    matches = []
    for label, a, dep, b, arr in SCOPE:
        for tid, times in hits.items():
            for start in times:
                if station[start["stop_id"]] != a or start["departure_time"] != dep:
                    continue
                for end in times:
                    if (station[end["stop_id"]] == b and end["arrival_time"] == arr
                            and int(start["stop_sequence"]) < int(end["stop_sequence"])):
                        matches.append({"candidate_id": label, "trip_id": tid,
                                        "origin": start, "destination": end})
    ids = set(trips)
    if len(ids) > 100:
        raise ValueError("Too many matched services")
    selected = [trips[t] for t in sorted(ids)]
    times = []
    with z.open("stop_times.txt") as file:
        reader = csv.reader(io.TextIOWrapper(file, encoding="utf-8-sig", newline=""))
        header = next(reader)
        ti = header.index("trip_id")
        for row in reader:
            if row[ti] in ids:
                times.append(dict(zip(header, row)))
    services = {r["service_id"] for r in selected}
    route_ids = {r["route_id"] for r in selected}
    stop_ids = {r["stop_id"] for r in times}
    parents = {stops[s].get("parent_station") for s in stop_ids} - {None, ""}
    endpoints = {r[k]["stop_id"] for r in matches for k in ("origin", "destination")}
    endpoint_parents = endpoints | {stops[s].get("parent_station") for s in endpoints}
    return {"calendar_coverage": cal, "matches": matches,
            "unmatched": sorted({r[0] for r in SCOPE} - {r["candidate_id"] for r in matches}),
            "manual_ids_found": sorted(IDS & trips.keys()), "trips": selected,
            "routes": [r for r in rows(z, "routes.txt") if r["route_id"] in route_ids],
            "agencies": [r for r in agency.values() if r["agency_id"] in
                         {r.get("agency_id") for r in rows(z, "routes.txt") if r["route_id"] in route_ids}],
            "stops": [stops[s] for s in sorted(stop_ids | parents) if s in stops],
            "stop_times": times, "calendar": [r for r in rows(z, "calendar.txt") if r["service_id"] in services],
            "calendar_dates": [r for r in rows(z, "calendar_dates.txt")
                               if r["service_id"] in services and r["date"] == DAY.strftime("%Y%m%d")],
            "frequencies": [r for r in rows(z, "frequencies.txt") if r["trip_id"] in ids],
            "transfer_rules": [r for r in rows(z, "transfers.txt")
                               if r.get("from_stop_id") in endpoint_parents and r.get("to_stop_id") in endpoint_parents]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "delfi.zip"
        digest, size = download(path)
        retrieved = datetime.now(timezone.utc).isoformat()
        with zipfile.ZipFile(path) as z:
            result = retain(z)
    result.update(source_url=SOURCE, download_url=URL, archive_sha256=digest,
                  archive_bytes=size, retrieved_at=retrieved, attribution=ATTRIBUTION,
                  service_date=DAY.isoformat(), promotion_count=0, valid_for_2027=False)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DATA54 DELFI", len(result["matches"]), result["unmatched"], result["manual_ids_found"])


if __name__ == "__main__":
    main()
