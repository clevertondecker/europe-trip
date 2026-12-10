"""DATA37 research-only cross-feed rail candidates.

Join bounded direct samples at reviewed station identities, never by city name.
The feeds can share operator data: this is not independent corroboration.
"""
import argparse
import bisect
import datetime as dt
import hashlib
import io
import json
import re
import zipfile
from urllib.parse import urlsplit, urlunsplit
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

from tools.data37_gtfs_candidates import (
    FEEDS, MANIFEST, active_services, check_archive, collect, download_feed, norm, rows,
)

NETWORKS = ("sncf", "swiss")
MIN_WAIT = 20 * 60
MAX_WAIT = 180 * 60
LONG_WAIT = 120 * 60
MAX_SEGMENTS = 100_000
MAX_VISITS = 2_000_000
RAIL_TARGETS = {"basel", "belfort", "colmar", "freiburg", "interlaken",
                "obernai", "paris", "strasbourg"}
# Explicit pairs of station identifiers, not a general UIC conversion.
# The Swiss profile publishes DIDOK / legacy IDs; Basel also has a SLOID.
HUBS = {
    "basel": ("85000109", "8500010", ("Basel SBB", "Bâle SBB", "Bâle CFF", "Basel Sbb"),
              "https://www.ter.sncf.com/grand-est/se-deplacer/prochains-departs/bale-sbb-85000109"),
    "mulhouse": ("87182063", "8718206", ("Mulhouse", "Mulhouse Ville"),
                 "https://www.ter.sncf.com/grand-est/se-deplacer/prochains-departs/mulhouse-87182063"),
    "strasbourg": ("87212027", "8721202", ("Strasbourg", "Strasbourg Gare Centrale", "Strasbourg Ville"),
                   "https://www.ter.sncf.com/grand-est/se-deplacer/prochains-departs/strasbourg-87212027"),
    "colmar": ("87182014", "8718201", ("Colmar", "Colmar Gare"),
               "https://www.ter.sncf.com/grand-est/se-deplacer/prochains-departs/colmar-87182014"),
    "belfort": ("87184002", "8718400", ("Belfort", "Belfort-Ville"),
                "https://www.ter.sncf.com/grand-est/se-deplacer/gares/Belfort-Ville-87184002"),
    "angers": ("87484006", "8748400", ("Angers Saint-Laud", "Angers St Laud"),
               "https://www.ter.sncf.com/pays-de-la-loire/se-deplacer/gares/Angers%20Saint-Laud-87484006"),
}
SWISS_PROFILE = "https://opentransportdata.swiss/en/cookbook/timetable-cookbook/gtfs/"
SNCF_PROFILE = "https://transport.data.gouv.fr/resources/83582"
SWISS_2027 = (
    "https://data.opentransportdata.swiss/dataset/10155d9d-5625-43a4-988c-88a69b3874ac/resource/022b4fd0-9f4a-47cb-aa88-af4d71f5ce94/download/gtfs_fp2027_20261129.zip",
    "https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020",
)


def dated_feed_source(feed, day):
    """Select reviewed timetable edition, not a prediction of operations."""
    if feed == "swiss":
        if dt.date(2026, 12, 13) <= day <= dt.date(2027, 12, 11):
            return SWISS_2027
        if not dt.date(2025, 12, 14) <= day <= dt.date(2026, 12, 12):
            raise ValueError("no reviewed Swiss timetable edition for date")
    return FEEDS[feed]


def stable_final_url(url):
    """Keep origin/path only; never persist temporary signed query tokens."""
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("invalid download URL")
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))


def final_url_matches_source(feed, day, final_url):
    """Check stable resource identity across the known redirect format."""
    requested = urlsplit(dated_feed_source(feed, day)[0])
    final = urlsplit(stable_final_url(final_url))
    if final.hostname == requested.hostname and final.path == requested.path:
        return True
    if feed == "swiss":
        parts = requested.path.split("/")
        resource = parts[parts.index("resource") + 1]
        # The official catalog redirects to its resource-specific object path.
        return (final.hostname.endswith(".r2.cloudflarestorage.com")
                and final.path.endswith("/resources/" + resource + "/" + parts[-1]))
    return False


def sample_days(value, *, require_swiss=True):
    days = [dt.date.fromisoformat(part.strip()) for part in value.split(",")]
    if not 1 <= len(days) <= 4 or len(set(days)) != len(days):
        raise ValueError("choose one to four distinct sample dates")
    if require_swiss:
        for day in days:
            dated_feed_source("swiss", day)
    return [day.isoformat() for day in days]


def calendar_metadata(z, day):
    """Record actual calendar coverage, including calendar_dates-only feeds."""
    # Track bounds without storing millions of calendar_dates entries.
    first_raw = last_raw = None
    def include(value):
        nonlocal first_raw, last_raw
        first_raw = value if first_raw is None else min(first_raw, value)
        last_raw = value if last_raw is None else max(last_raw, value)
    for r in rows(z, "calendar.txt"):
        include(r["start_date"])
        include(r["end_date"])
    for r in rows(z, "calendar_dates.txt"):
        if r["exception_type"] == "1":
            include(r["date"])
    first, last = (dt.datetime.strptime(x, "%Y%m%d").date() if x else None
                   for x in (first_raw, last_raw))
    info = [{"start": r.get("feed_start_date") or None,
             "end": r.get("feed_end_date") or None,
             "version": r.get("feed_version") or None}
            for r in rows(z, "feed_info.txt")]
    declared = []
    for item in info:
        if item["start"] and item["end"]:
            declared.append(dt.datetime.strptime(item["start"], "%Y%m%d").date()
                            <= day <= dt.datetime.strptime(item["end"], "%Y%m%d").date())
    covered = bool(first and first <= day <= last and (not declared or any(declared)))
    return {"calendar_start": first.isoformat() if first else None,
            "calendar_end": last.isoformat() if last else None,
            "date_covered": covered, "active_services": len(active_services(z, day)),
            "feed_info": info}


def scan_status(scan):
    if not scan["calendar"]["date_covered"] or not scan["calendar"]["active_services"]:
        return "inconclusive_calendar"
    if not scan["active_trips"] or not scan["hub_stop_ids"]:
        return "inconclusive_rail_or_hub_mapping"
    if not scan["segments"]:
        return "inconclusive_no_sampled_legs"
    return "sample_read"


def identifies_hub(feed, stop, hub, *, hub_specs=None):
    french, swiss, names, _ = (HUBS if hub_specs is None else hub_specs)[hub]
    if norm(stop.get("stop_name", "")) not in {norm(n) for n in names}:
        return False
    sid = stop.get("stop_id", "")
    if feed == "sncf":
        return bool(re.fullmatch(r"Stop(?:Point:OCE[^:]+-|Area:OCE)" + french, sid)
                    or sid == french)
    if feed != "swiss":
        return False
    original = stop.get("original_stop_id", "")
    didok = stop.get("didok", "")
    if hub_specs is not None and hub in ("lauterbrunnen", "interlaken_ost", "kandersteg", "spiez", "bern", "wengen"):
        sloid = "ch:1:sloid:" + str(int(swiss[-4:]))
        if (sid == sloid or sid.startswith(sloid + ":") or sid.startswith(sloid + "_gen:")
                or original == sloid or original.startswith(sloid + ":")):
            return True
    return (didok == swiss or original == swiss or original == french
            or bool(re.fullmatch(swiss + r"(?:P|:[0-9A-Za-z:-]+)?", sid))
            or (hub == "basel" and
                (sid == "ch:1:sloid:10" or sid.startswith("ch:1:sloid:10_gen:")
                 or original.startswith("ch:1:sloid:10:") or original == "ch:1:sloid:10")))


def hub_mapping(feed, stops, *, hub_specs=None):
    specs = HUBS if hub_specs is None else hub_specs
    mapping = {}
    for sid, stop in stops.items():
        matches = []
        parent = stops.get(stop.get("parent_station"))
        for hub, (_, _, names, _) in specs.items():
            # Child must also have a reviewed label. Parent IDs may establish
            # station identity, but an unrelated bus / peripheral stop cannot.
            if norm(stop.get("stop_name", "")) not in {norm(n) for n in names}:
                continue
            if identifies_hub(feed, stop, hub, hub_specs=hub_specs) or (parent and identifies_hub(feed, parent, hub, hub_specs=hub_specs)):
                matches.append(hub)
        if len(matches) == 1:
            mapping[sid] = matches[0]
    return mapping


def offset_seconds(z, day):
    zones = {r.get("agency_timezone", "") for r in rows(z, "agency.txt")}
    if not zones or "" in zones:
        raise ValueError("missing agency timezone")
    offsets = {int(dt.datetime.combine(day + dt.timedelta(days=delta), dt.time(hour),
                                      tzinfo=ZoneInfo(zone)).utcoffset().total_seconds())
               for zone in zones for delta in (0, 1, 2) for hour in (0, 6, 12, 18, 23)}
    if len(offsets) != 1:
        raise ValueError("incompatible timezone offsets or DST transition")
    return offsets.pop()


def transfer_requirements(z, mapping):
    # Conservatively fold all same-hub rules into a hub-wide restriction.
    # This may exclude otherwise valid connections; never ignores prohibition.
    limits = {hub: MIN_WAIT for hub in set(mapping.values())}
    for rule in rows(z, "transfers.txt"):
        first = mapping.get(rule.get("from_stop_id"))
        second = mapping.get(rule.get("to_stop_id"))
        if not first or first != second or limits[first] is None:
            continue
        try:
            kind = int(rule.get("transfer_type") or 0)
            seconds = int(rule.get("min_transfer_time") or 0)
            if kind not in range(6) or seconds < 0 or (kind == 2 and not rule.get("min_transfer_time")):
                raise ValueError("invalid transfer")
        except (ValueError, TypeError):
            limits[first] = None
            continue
        if kind == 3:
            limits[first] = None
        else:
            limits[first] = max(limits[first], seconds)
    return limits


def commercial_number(leg):
    """A numeric public label or a narrowly recognized SNCF identifier.
    The latter is an identification hypothesis, never a date or verification.
    """
    public = leg.get("trip_short_name") or ""
    if re.fullmatch(r"[0-9]{1,8}", public):
        return {"number": public, "origin": "trip_short_name"}
    if leg.get("feed") == "sncf":
        match = re.match(r"^OCESN([0-9]{1,8})F[0-9]+_", leg.get("trip_id", ""))
        if match:
            return {"number": match[1], "origin": "sncf_trip_id_pattern_unverified"}
    return {"number": None, "origin": "unresolved"}


def endpoint_signature(candidate):
    first, last = candidate["legs"][0], candidate["legs"][-1]
    def endpoint(leg, side):
        hub = leg.get(side + "_hub")
        return ("hub", hub) if hub else ("label", norm(leg[side + "_stop"]))
    return endpoint(first, "origin"), endpoint(last, "destination")


def candidate_score(candidate):
    return (candidate["duration_seconds"], len(candidate["legs"]),
            candidate["legs"][0]["departure_seconds"])


def quality_flags(candidate, alternative=None):
    flags = []
    if any(c["wait_seconds"] > LONG_WAIT for c in candidate["connections"]):
        flags.append("long_transfer_wait")
    path = []
    for leg in candidate["legs"]:
        for hub in leg.get("reviewed_hub_path", []):
            if not path or path[-1] != hub:
                path.append(hub)
    if len(set(path)) < len(path):
        flags.append("reviewed_hub_revisited")
    if alternative is not None and candidate_score(alternative) < candidate_score(candidate):
        flags.append("better_single_network_sample")
    return flags


def scan_segments(z, feed, day, pending, *, hub_specs=None, rail_targets=None, departure_window=(21600, 72000)):
    targets_allowed = RAIL_TARGETS if rail_targets is None else rail_targets
    if feed not in NETWORKS:
        raise ValueError("unreviewed network")
    offset = offset_seconds(z, day)
    stops = {r["stop_id"]: r for r in rows(z, "stops.txt")}
    mapping = hub_mapping(feed, stops, hub_specs=hub_specs)
    limits = transfer_requirements(z, mapping)
    bases = {b for b, d in pending if d in targets_allowed}
    targets = {d for _, d in pending if d in targets_allowed}
    hubs = set(mapping.values())
    scope = ({(b, h) for b in bases for h in hubs if b != h}
             | {(h, d) for h in hubs for d in targets if h != d}
             | {(h, k) for h in hubs for k in hubs if h != k}
             | {(b, d) for b, d in pending if d in targets_allowed and b != d})
    segments = []
    def observe(b, d, leg):
        origin = mapping.get(leg["origin_stop_id"])
        destination = mapping.get(leg["destination_stop_id"])
        # The existing label aliases locate endpoints. Transfer eligibility
        # additionally requires station identity on the actual leg endpoint.
        if not ((origin == b and d in targets) or (destination == d and b in bases)
                or (origin == b and destination == d)
                or ((b, d) in pending and d in targets_allowed)):
            return
        if len(segments) >= MAX_SEGMENTS:
            raise ValueError("segment count limit exceeded")
        segment = dict(leg, feed=feed, base_id=b, destination_id=d,
                       origin_hub=origin, destination_hub=destination)
        segment["commercial_number"] = commercial_number(segment)
        segments.append(segment)
    _, stats = collect(z, day, scope, max_transfers=0, rail_only=True, direct_observer=observe,
                       station_matches=mapping,
                       endpoint_aliases={} if hub_specs is not None else None,
                       departure_window=departure_window)
    result = {"feed": feed, "service_date": day.isoformat(), "utc_offset_seconds": offset,
              "hub_stop_ids": mapping, "transfer_min_seconds": limits,
              "segments": segments, "calendar": calendar_metadata(z, day), **stats}
    result["scan_status"] = scan_status(result)
    return result


def join_segments(scans, pending, day, max_transfers=2, *, hub_specs=None, rail_targets=None, departure_window=(21600, 72000)):
    targets_allowed = RAIL_TARGETS if rail_targets is None else rail_targets
    specs = HUBS if hub_specs is None else hub_specs
    if (len(departure_window) != 2 or any(type(x) is not int for x in departure_window)
            or not 0 <= departure_window[0] < departure_window[1] <= 86400):
        raise ValueError("invalid departure window")
    if max_transfers not in (1, 2):
        raise ValueError("unsupported transfer limit")
    if len({s["feed"] for s in scans}) != len(scans):
        raise ValueError("duplicate feed")
    if any(s["feed"] not in NETWORKS or s["service_date"] != day.isoformat() for s in scans):
        raise ValueError("unexpected feed or service date")
    if len({s["utc_offset_seconds"] for s in scans}) > 1:
        raise ValueError("incompatible network timezones")
    if len(scans) < 2:
        return []
    scope = {(b, d) for b, d in pending if d in targets_allowed}
    by_base = defaultdict(set)
    for b, d in scope:
        by_base[b].add(d)
    feeds = {s["feed"]: s for s in scans}
    outgoing = defaultdict(list)
    starts = []
    for s in scans:
        if len(s["segments"]) > MAX_SEGMENTS:
            raise ValueError("segment count limit exceeded")
        for leg in s["segments"]:
            if leg["feed"] != s["feed"]:
                raise ValueError("segment feed mismatch")
            for field, side in (("origin_hub", "origin"), ("destination_hub", "destination")):
                if leg[field] != s["hub_stop_ids"].get(leg[side + "_stop_id"]):
                    raise ValueError("segment hub mismatch")
            route = leg["route_type"]
            if route != "2" and not (route.isdigit() and 100 <= int(route) <= 117):
                raise ValueError("nonrail segment")
            if not (0 <= leg["departure_seconds"] < leg["arrival_seconds"] < 172800):
                raise ValueError("invalid segment time")
            if leg["origin_hub"] and leg["origin_hub"] == leg["base_id"]:
                outgoing[leg["origin_hub"]].append(leg)
            if (leg["base_id"] in by_base
                    and (leg["destination_id"] in by_base[leg["base_id"]]
                         or (leg["destination_hub"] and leg["destination_hub"] == leg["destination_id"]))
                    and departure_window[0] <= leg["departure_seconds"] < departure_window[1]):
                starts.append(leg)
    index = {}
    for hub, legs in outgoing.items():
        legs.sort(key=lambda x: x["departure_seconds"])
        index[hub] = ([x["departure_seconds"] for x in legs], legs)
    best = {}
    single = {}
    visits = 0
    def extend(legs, transfers, visited):
        nonlocal visits
        first, last = legs[0], legs[-1]
        b, d = first["base_id"], last["destination_id"]
        duration = last["arrival_seconds"] - first["departure_seconds"]
        if not 0 < duration <= 86400:
            return
        networks = sorted({l["feed"] for l in legs})
        if d in by_base[b]:
            candidate = {"base_id": b, "destination_id": d, "service_date": day.isoformat(),
                         "duration_seconds": duration, "legs": legs, "connections": transfers,
                         "transfers": len(transfers), "source_feeds": networks,
                         "status": "candidate_only", "valid_for_2027": False,
                         "return_verified": False, "promoted": False}
            key = (b, d)
            if len(networks) == 1:
                endpoint_key = (key, endpoint_signature(candidate))
                old = single.get(endpoint_key)
                if old is None or candidate_score(candidate) < candidate_score(old):
                    single[endpoint_key] = candidate
            else:
                old = best.get(key)
                if old is None or candidate_score(candidate) < candidate_score(old):
                    best[key] = candidate
        hub = last["destination_hub"]
        if len(transfers) == max_transfers or not hub or hub in visited or hub not in index:
            return
        deps, choices = index[hub]
        arrival = last["arrival_seconds"]
        for nxt in choices[bisect.bisect_left(deps, arrival + MIN_WAIT):
                           bisect.bisect_right(deps, arrival + MAX_WAIT)]:
            visits += 1
            if visits > MAX_VISITS:
                raise ValueError("bounded search limit exceeded; narrow research scope")
            if any((l["feed"], l["trip_id"]) == (nxt["feed"], nxt["trip_id"]) for l in legs):
                continue
            if nxt["destination_id"] == b or nxt["destination_hub"] in visited | {hub}:
                continue
            left = feeds[last["feed"]]["transfer_min_seconds"].get(hub)
            right = feeds[nxt["feed"]]["transfer_min_seconds"].get(hub)
            if left is None or right is None:
                continue
            minimum = max(MIN_WAIT, left, right)
            wait = nxt["departure_seconds"] - arrival
            if wait < minimum:
                continue
            conn = {"hub": hub, "from_feed": last["feed"], "to_feed": nxt["feed"],
                    "from_stop_id": last["destination_stop_id"], "to_stop_id": nxt["origin_stop_id"],
                    "wait_seconds": wait, "minimum_seconds": minimum,
                    "identity_source": specs[hub][3], "status": "hypothetical_transfer"}
            extend([*legs, nxt], [*transfers, conn], visited | {hub})
    for first in starts:
        extend([first], [], set())
    result = []
    for key in sorted(best):
        candidate = best[key]
        alternative = single.get((key, endpoint_signature(candidate)))
        candidate["single_network_alternative"] = alternative
        candidate["quality_flags"] = quality_flags(candidate, alternative)
        candidate["selection_status"] = ("prefer_single_network_sample"
            if "better_single_network_sample" in candidate["quality_flags"]
            else "cross_network_sample_retained")
        result.append(candidate)
    return result


def scope():
    manifest = json.loads(MANIFEST.read_text())
    recovered = {(r["base_id"], r["destination_id"]) for r in manifest["reconciliations"]}
    return {(r["base_id"], r["destination_id"]) for r in manifest["pending"]} - recovered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--day", required=True, type=dt.date.fromisoformat)
    parser.add_argument("--output", required=True, type=Path)
    commands = parser.add_subparsers(dest="action", required=True)
    scan = commands.add_parser("scan")
    scan.add_argument("--feed", choices=NETWORKS, required=True)
    join = commands.add_parser("join")
    join.add_argument("--inputs", required=True, type=Path)
    args = parser.parse_args()
    pending = scope()
    if args.action == "scan":
        source = dated_feed_source(args.feed, args.day)
        data, url = download_feed(args.feed, source=source)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            check_archive(z, args.feed)
            result = scan_segments(z, args.feed, args.day, pending)
        result.update(source_url=source[1], requested_download_url=source[0], download_url=stable_final_url(url),
                      sha256=hashlib.sha256(data).hexdigest(),
                      retrieved_at=dt.datetime.now(dt.timezone.utc).isoformat())
        print("DATA37 segments:", args.feed, len(result["segments"]))
    else:
        scans = [json.loads(p.read_text()) for p in sorted(args.inputs.rglob("data37-segments-*.json"))]
        if len(scans) != len(NETWORKS):
            raise ValueError("both reviewed feeds required; no coverage claim")
        candidates = join_segments(scans, pending, args.day)
        result = {"service_date": args.day.isoformat(), "promotion_count": 0,
                  "scope_size": len(pending), "rail_scope_size": sum(d in RAIL_TARGETS for _, d in pending),
                  "candidate_pairs": len(candidates), "candidates": candidates,
                  "collection_status": ("complete_sample_read" if all(s["scan_status"] == "sample_read" for s in scans)
                                        else "inconclusive_feed_sample"),
                  "feeds": [{k: v for k, v in s.items() if k != "segments"} for s in scans],
                  "station_profile_sources": [SWISS_PROFILE, SNCF_PROFILE],
                  "limitations": ["sampled direct legs departing 06:00–20:00",
                                  "at most two reviewed-hub transfers, 20–180 minute waits",
                                  "single-feed comparison uses the same bounded hub graph and equivalent endpoints only",
                                  "quality flags are advisory, not proof of an optimal itinerary",
                                  "shared operator data; not independent confirmation",
                                  "no guaranteed connection, fare, return or 2027 schedule"]}
        print("DATA37 cross-feed candidate pairs:", len(candidates), "; promotions: 0")
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
