"""Read-only DATA40C replay. Never writes production data or admits candidates.

A live page can change its date or reject automated access. Such observations
are explicitly inconclusive, not proof that the original record was false.
GTFS comparison requires the original feed digest and exact service/stop rows.
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import zipfile
from zoneinfo import ZoneInfo

from tools.data37_gtfs_candidates import active_services, allowed, check_archive, download_feed, minutes, rows
from tools.data37_crossfeed_candidates import dated_feed_source, stable_final_url

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/audits/data40c_low_coverage_2026_12.json"
MONTHS = ("janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet",
          "aout", "septembre", "octobre", "novembre", "decembre")


def norm(s):
    s = unicodedata.normalize("NFKD", s.casefold())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"(?<!\d)(\d{1,2})\s*[h:]\s*(\d{2})(?!\d)",
               lambda m: f"{int(m[1]):02d}:{m[2]}", s)
    return " ".join(s.split())


def clock(s):
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", norm(s))
    return int(match[1])*60 + int(match[2]) if match else None


def duration_minutes(value):
    value = norm(value)
    parsed = clock(value)
    if parsed is not None:
        return parsed
    match = re.fullmatch(r"(\d+)\s*min(?:utes?)?", value)
    return int(match[1]) if match else None


def exact_sequence(group, legs):
    """Verify ordered departure station, train number(s), and arrival station
    within a single summary row plus its own detail rows, never across options."""
    group = norm(group)
    pos = 0
    for service, origin, dep, dest, arr in legs:
        depart = re.search(r"(?<!\d)" + re.escape(norm(dep)) + r"\s+" +
                           re.escape(norm(origin)) + r"(?![\w-])", group[pos:])
        if not depart:
            return False
        start = pos + depart.end()
        end = re.search(r"(?<!\d)" + re.escape(norm(arr)) + r"\s+" +
                        re.escape(norm(dest)) + r"(?![\w-])", group[start:])
        if not end:
            return False
        # Service numbers must occur at boarding, not on a later leg.
        boarding = group[start:start+end.start()]
        first_next_clock = re.search(r"(?<!\d)\d{2}:\d{2}(?!\d)", boarding)
        if first_next_clock:
            boarding = boarding[:first_next_clock.start()]
        numbers = re.findall(r"\d+", service)
        if not numbers or not all(re.search(r"(?<!\d)" + n + r"(?!\d)", boarding)
                                  for n in numbers):
            return False
        pos = start + end.end()
    return True


def check_page(raw, day, legs, duration, minimum=None, average=None):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(raw, "html.parser")
    date_text = f"{day.day} {MONTHS[day.month-1]} {day.year}"
    headings = [norm(h.get_text(" ", strip=True)) for h in soup.find_all(["h2", "h3"])]
    if not any("horaires des trains" in h and date_text in h for h in headings):
        return {"status":"date_not_reproduced", "expected_date":day.isoformat()}
    body = norm(soup.get_text(" ", strip=True))
    def summary(label, value):
        if value is None:
            return True
        pattern = re.escape(label) + r"\s+(\d{2}:\d{2}|\d+\s*min(?:utes?)?)"
        match = re.search(pattern, body)
        return bool(match and duration_minutes(match[1]) == value)
    if (not summary("duree du trajet le plus court", minimum)
            or not (summary("duree moyenne d’un trajet", average)
                    or summary("duree moyenne d'un trajet", average))):
        return {"status":"summary_not_reproduced"}
    for table in soup.find_all("table"):
        groups, current = [], None
        for tr in table.find_all("tr"):
            if tr.find_parent("table") is not table:
                continue
            cells = tr.find_all(["td","th"], recursive=False)
            values = [norm(c.get_text(" ", strip=True)) for c in cells]
            if (len(values) >= 3 and clock(values[0]) is not None
                    and clock(values[1]) is not None and duration_minutes(values[2]) is not None):
                if current:
                    groups.append(current)
                current = {"summary":values[:3], "parts":[tr.get_text(" ",strip=True)]}
            elif current:
                current["parts"].append(tr.get_text(" ",strip=True))
        if current:
            groups.append(current)
        for group in groups:
            dep, arr, length = group["summary"]
            if [clock(dep), clock(arr), duration_minutes(length)] != [clock(legs[0][2]), clock(legs[-1][4]), duration]:
                continue
            if exact_sequence(" ".join(group["parts"]), legs):
                return {"status":"reproduced", "table_date":day.isoformat(),
                        "summary":group["summary"], "legs":legs}
    return {"status":"journey_not_reproduced"}


def replay_pages(manifest, out):
    reports = []
    for entry in manifest["additions"]:
        row = entry["row"]
        option = entry.get("published_interstation_option")
        if not option and row["kind"] not in ("official_dated_rail", "official_dated_rail_service"):
            continue
        pair = row["base_id"], row["destination_id"]
        record = {"pair":pair, "source_url":row["source_url"]}
        try:
            if urlsplit(row["source_url"]).hostname != "www.sncf-connect.com":
                raise ValueError("unexpected source host")
            req = Request(row["source_url"], headers={"User-Agent":"EuropeTripResearch/1.0"})
            with urlopen(req, timeout=18) as res:
                if urlsplit(res.geturl()).hostname != "www.sncf-connect.com":
                    raise ValueError("unexpected final host")
                raw = res.read(5_000_001)
                if len(raw) > 5_000_000:
                    raise ValueError("page size limit")
                record["final_url"] = stable_final_url(res.geturl())
            record["sha256"] = hashlib.sha256(raw).hexdigest()
            record["retrieved_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
            path = out / ("--".join(pair)+".html")
            path.write_bytes(raw)
            record["artifact_file"] = path.name
            day = dt.date.fromisoformat(option["table_date"] if option else row["service_date"])
            record.update(check_page(raw, day, option["legs"] if option else entry["legs"],
                                     row["duration_min"], row["duration_min"] if row["kind"] == "official_dated_rail" and not option else None,
                                     None if option else row["average_min"]))
            if entry.get("connection_alternative"):
                alt = row["connection_review"]["alternative"]
                record["alternative"] = check_page(raw, day, entry["connection_alternative"]["legs"], alt["duration_min"])
        except (OSError, ValueError, KeyError, TimeoutError) as exc:
            record.update(status="source_unavailable", error=str(exc)[:250])
        reports.append(record)
        print("DATA40C_SOURCE_REPLAY", json.dumps({k:v for k,v in record.items() if k != "legs"}, ensure_ascii=False), flush=True)
    return reports


def local_clock(day, seconds, agency_timezone, local_timezone):
    # GTFS uses noon minus 12 hours as the service-day origin; Dec samples are
    # not DST transitions. Preserve +24h arrivals, then convert explicitly.
    zone = ZoneInfo(agency_timezone)
    noon = dt.datetime.combine(day, dt.time(12), zone)
    anchor = noon.astimezone(dt.timezone.utc) - dt.timedelta(hours=12)
    return (anchor + dt.timedelta(seconds=seconds)).astimezone(ZoneInfo(local_timezone))


def replay_direct(manifest, feed):
    field = "gtfs_candidate" if feed == "flix" else "rail_gtfs_candidate"
    entries = [e for e in manifest["additions"] if field in e]
    day = dt.date(2026,12,2)
    raw, final = download_feed(feed, source=dated_feed_source(feed, day))
    digest = hashlib.sha256(raw).hexdigest()
    result = {"feed":feed, "sha256":digest, "final_url":stable_final_url(final),
              "retrieved_at":dt.datetime.now(dt.timezone.utc).isoformat(), "records":[]}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        wanted = {e[field]["legs"][0]["trip_id"] for e in entries}
        trips = {r["trip_id"]:r for r in rows(z,"trips.txt") if r["trip_id"] in wanted}
        route_ids = {r["route_id"] for r in trips.values()}
        routes = {r["route_id"]:r for r in rows(z,"routes.txt") if r["route_id"] in route_ids}
        agencies = list(rows(z,"agency.txt"))
        calendars = active_services(z, day)
        frequencies = {r["trip_id"] for r in rows(z,"frequencies.txt") if r["trip_id"] in wanted}
        stop_ids = {e[field]["legs"][0][key] for e in entries for key in ("origin_stop_id","destination_stop_id")}
        stops = {r["stop_id"]:r for r in rows(z,"stops.txt") if r["stop_id"] in stop_ids}
        stop_times = {}
        for raw_row in rows(z,"stop_times.txt"):
            if raw_row["trip_id"] in wanted and raw_row["stop_id"] in stop_ids:
                stop_times.setdefault((raw_row["trip_id"],raw_row["stop_id"],int(raw_row["stop_sequence"])),[]).append(raw_row)
        for e in entries:
            c = e[field]; leg = c["legs"][0]; row = e["row"]
            rec = {"pair":c["pair"], "expected_sha256":c["sha256"], "status":"not_reproduced"}
            try:
                if digest != c["sha256"]:
                    raise ValueError("feed_digest_changed")
                trip = trips[leg["trip_id"]]; route = routes[trip["route_id"]]
                agency_matches = [a for a in agencies if a.get("agency_id") == route.get("agency_id")]
                if not agency_matches and not route.get("agency_id") and len(agencies)==1:
                    agency_matches = agencies
                if len(agency_matches)!=1:
                    raise ValueError("agency_identity_unresolved")
                agency = agency_matches[0]
                tz = agency["agency_timezone"]
                origin, dest = stops[leg["origin_stop_id"]], stops[leg["destination_stop_id"]]
                start, = stop_times[(leg["trip_id"],leg["origin_stop_id"],leg["origin_stop_sequence"])]
                end, = stop_times[(leg["trip_id"],leg["destination_stop_id"],leg["destination_stop_sequence"])]
                if not (trip["service_id"] == leg["service_id"] and trip["service_id"] in calendars
                        and leg["trip_id"] not in frequencies and route["route_id"] == leg["route_id"]
                        and route["route_type"] == leg["route_type"] and allowed(start,"pickup_type") and allowed(end,"drop_off_type")
                        and origin["stop_name"] == leg["origin_stop"] and dest["stop_name"] == leg["destination_stop"]
                        and int(start["stop_sequence"]) < int(end["stop_sequence"])
                        and minutes(start["departure_time"]) == leg["departure_seconds"]
                        and minutes(end["arrival_time"]) == leg["arrival_seconds"]
                        and minutes(end["arrival_time"])-minutes(start["departure_time"]) == row["duration_min"]*60):
                    raise ValueError("raw_service_mismatch")
                rec.update(status="raw_rows_reproduced", agency_timezone=tz,
                           agency={k:agency.get(k) for k in ("agency_id","agency_name","agency_timezone")},
                           trip=trip, route=route, origin=origin, destination=dest,
                           origin_stop_time=start, destination_stop_time=end)
                local_start = local_clock(day, leg["departure_seconds"], tz, "Europe/Paris")
                local_end = local_clock(day, leg["arrival_seconds"], tz, "Europe/Berlin" if feed=="flix" else "Europe/Paris")
                rec.update(local_departure=local_start.isoformat(),local_arrival=local_end.isoformat())
                if feed == "flix":
                    p=e["published_option"]
                    rec["published_clock_matches_after_conversion"] = (
                        local_start.date()==day and local_start.strftime("%H:%M")==p["departure_local"]
                        and local_end.date()==day+dt.timedelta(days=p["arrival_day_offset"])
                        and local_end.strftime("%H:%M")==p["arrival_local"])
            except (KeyError, ValueError, TypeError) as exc:
                rec["reason"]=str(exc)
            result["records"].append(rec)
            print("DATA40C_RAW_REPLAY", json.dumps({k:v for k,v in rec.items() if k not in ("trip","route","origin","destination","origin_stop_time","destination_stop_time")},ensure_ascii=False),flush=True)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--kind", choices=["pages","sncf","flix"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    a=parser.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    result = replay_pages(manifest,a.output) if a.kind=="pages" else replay_direct(manifest,a.kind)
    (a.output/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
