"""Additive 2026 research for the live REC comparison, not historical audits or budget."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from datetime import date, time
import json
import re
import unicodedata
from evidence_validation import is_https_url, parse_iso_date
from rec06_composed_rail import COMPOSED_KIND, COMPOSED_DURATION, validate_composed_rail
from rec06_data52_multimodal import KIND as COMPOSED_MULTIMODAL_KIND, validate_multimodal_composition
from destination_identity import canonical_destination_id

DATA = Path(__file__).resolve().parent / "data" / "rec06_base_research_2026_11.json"
KINDS = {
    "rail": {"official_dated_rail", "secondary_rail_summary", "official_dated_rail_service", COMPOSED_KIND},
    "multimodal": {"official_bus_timetable", "secondary_complete_option", "official_dated_multimodal", COMPOSED_MULTIMODAL_KIND},
    "noncomparable": {"secondary_route_summary"},
}

def _validate_quality_review(row):
    """Optional audit of an updated reference; keep provenance and fail closed."""
    review = row.get("quality_review")
    if review is None:
        return
    if not isinstance(review, dict) or review.get("status") not in ("revised", "inconclusive"):
        raise ValueError("Invalid REC06 quality review")
    parse_iso_date(review["checked_at"])
    if review["source_url"] != row["source_url"] or not review.get("notes"):
        raise ValueError("Invalid REC06 quality review source")
    original, rechecked = review["original"], review["rechecked"]
    if (type(original["duration_min"]) is not int or original["duration_min"] <= 0
            or original["kind"] not in KINDS.get(original["mode"], set())
            or not original.get("notes")):
        raise ValueError("Invalid REC06 original observation")
    parse_iso_date(original["checked_at"])
    if review["status"] == "revised":
        if (row["mode"] not in ("rail", "multimodal")
                or any(row[k] != rechecked[k] for k in ("duration_min", "average_min", "mode"))):
            raise ValueError("REC06 revised observation must match recheck")
    elif (row["mode"] != "noncomparable" or row["duration_min"] != original["duration_min"]
          or rechecked["duration_min"] is not None or rechecked["average_min"] is not None):
        raise ValueError("REC06 inconclusive review cannot be used as journey duration")


def _endpoint_key(value):
    """Normalize spelling only; never collapse distinct stations to a city."""
    return " ".join(value.casefold().split())


def _city_key(value):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", value.casefold())
                  .encode("ascii", "ignore").decode("ascii"))


def _equivalent_crosscheck_endpoints(row, selected, other):
    if selected["endpoint_status"] != "named_endpoints":
        return False
    if other["endpoint_status"] == "named_endpoints":
        return all(_endpoint_key(selected[k]) == _endpoint_key(other[k])
                   for k in ("origin_station", "destination_station"))
    # A direct bus with city-level endpoints supports city-to-city duration,
    # not equivalence of arbitrary stops or an exclusively rail journey.
    return (row["mode"] == "multimodal" and other["endpoint_status"] == "city_pair"
            and other["transfers"] == 0
            and all(_city_key(other[k]) == _city_key(row[ident])
                    and _endpoint_key(selected[k]).startswith(_endpoint_key(other[k]) + " ")
                    for k, ident in (("origin_station", "base_id"),
                                     ("destination_station", "destination_id"))))


def _agreement_kind(selected, other):
    if selected["duration_kind"] == "dated_service":
        # A service sample is not a route/day minimum. Require the exact
        # service, calendar date and local departure/arrival in both sources.
        if (other["duration_kind"] == "dated_service" and selected.get("service_id")
                and all(selected.get(k) is not None and selected[k] == other.get(k)
                        for k in ("service_id", "service_date", "departure_local",
                                  "arrival_local", "transfers"))):
            return "exact_dated_service"
        return None
    minima = {"published_day_minimum", "published_route_minimum"}
    if selected["duration_kind"] in minima and other["duration_kind"] in minima:
        return "published_minima"
    if other["duration_kind"] == "dated_service" and other["service_date"] and (
            other["departure_local"] and other["arrival_local"]):
        return "service_duration_only"
    return None


def _validate_direct_gtfs_capture(item, *, base04b_candidate_scope=False):
    """DATA52: strict direct-service capture, not a webpage or operational proof.

    Only the two reviewed SNCF/Fluo feed formats are supported. Keep raw
    trip/stop identifiers and archive provenance; calendar membership and
    stop times were extracted by the read-only DATA37 collector.
    """
    if "base04e_week_capture_id" in item:
        if not base04b_candidate_scope:
            raise ValueError("BASE04E capture requires isolated candidate scope")
        from rec06_base04e_weekly import validate_observation
        validate_observation(item)
        return
    if "base04b_capture_id" in item:
        if not base04b_candidate_scope:
            raise ValueError("BASE04B capture requires isolated candidate scope")
        from rec06_base04b_direct import validate_observation
        validate_observation(item)
        return
    if "data62_capture_id" in item:
        from rec06_data62_direct import validate_observation
        validate_observation(item)
        return
    capture = item.get("gtfs_capture")
    fields = {"feed", "archive_sha256", "retrieved_at", "run_id", "artifact_id",
              "trip_id", "calendar_service_id", "origin_stop_id", "destination_stop_id",
              "origin_stop_sequence", "destination_stop_sequence", "departure_seconds",
              "arrival_seconds", "route_type", "service_date"}
    if not isinstance(capture, dict) or set(capture) != fields:
        raise ValueError("Incomplete direct GTFS capture")
    from data52_research_manifest import validate_retained_direct
    from rec06_data54_direct import is_retained_data54_direct
    data54_direct = is_retained_data54_direct(capture)
    if not data54_direct:
        validate_retained_direct(capture)
    feed = capture["feed"]
    formats = {
        "sncf": ("https://transport.data.gouv.fr/datasets/horaires-sncf",
                 "SNCF GTFS", "operator",
                 r"OCESN(\d+)F\d+_F:TER:FR:Line::[^:]+::.*",
                 "StopPoint:OCETrain TER-"),
        "fluo_integrated": ("https://transport.data.gouv.fr/resources/83634",
                            "Fluo Grand Est GTFS", "same_operator_feed",
                            r"SNCF:OCESN(\d+)F\d+:\d+",
                            "SNCF:OCETrainTER"),
    }
    if feed not in formats:
        raise ValueError("Unreviewed direct GTFS feed")
    url, provider, relation, pattern, prefix = formats[feed]
    trip = capture["trip_id"]
    match = re.fullmatch(pattern, trip) if isinstance(trip, str) else None
    # Exact station code bindings reviewed for this pilot, not fuzzy names.
    station_codes = {"Obernai": "87214288", "Strasbourg": "87212027",
                     "Mulhouse": "87182063"}
    if data54_direct:
        station_codes["Sélestat"] = "87214056"
    origin = station_codes.get(item["origin_station"])
    destination = station_codes.get(item["destination_station"])
    if (not origin or not destination or origin == destination
            or capture["origin_stop_id"] != prefix + origin
            or capture["destination_stop_id"] != prefix + destination
            or not match or str(int(match.group(1))) != item.get("service_id")
            or item["source_url"] != url or item["provider"] != provider
            or item["feed_relation"] != relation or item["mode"] != "rail"
            or item["duration_kind"] != "dated_service" or item["transfers"] != 0
            or item["endpoint_status"] != "named_endpoints"
            or item["average_min"] is not None or capture["route_type"] != "2"
            or capture["service_date"] != item["service_date"]
            or not re.fullmatch(r"[0-9a-f]{64}", str(capture["archive_sha256"]))
            or not all(type(capture[k]) is int and capture[k] > 0
                       for k in ("run_id", "artifact_id"))
            or not isinstance(capture["calendar_service_id"], str)
            or not capture["calendar_service_id"].strip()
            or not isinstance(capture["retrieved_at"], str)
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?\+00:00",
                                capture["retrieved_at"])
            or parse_iso_date(capture["retrieved_at"][:10]) != parse_iso_date(item["checked_at"])):
        raise ValueError("Invalid direct GTFS provenance")
    start, end = (capture[k] for k in ("departure_seconds", "arrival_seconds"))
    a, b = (capture[k] for k in ("origin_stop_sequence", "destination_stop_sequence"))
    if (type(start) is not int or type(end) is not int
            or not 0 <= start < end < 86400 or start % 60 or end % 60
            or type(a) is not int or type(b) is not int or not 0 <= a < b
            or end - start != item["duration_min"] * 60
            or any(item[k] != f"{v // 3600:02d}:{v % 3600 // 60:02d}"
                   for k, v in (("departure_local", start), ("arrival_local", end)))):
        raise ValueError("Direct GTFS service clocks do not match")


def _validate_source_crosscheck(row, *, base04b_candidate_scope=False):
    """Validate explicit source observations; do not infer concordance from URLs."""
    review = row.get("source_crosscheck")
    if "base04e_international_review_id" in row:
        if not base04b_candidate_scope:
            raise ValueError("International review requires isolated candidate scope")
        from rec06_base04e_international import validate_review
        validate_review(row)
    elif "base04e_village_review_id" in row:
        if not base04b_candidate_scope:
            raise ValueError("Village review requires isolated candidate scope")
        from rec06_base04e_villages import validate_review
        validate_review(row)
    elif "base04e_chatenois_review_id" in row:
        if not base04b_candidate_scope:
            raise ValueError("Chatenois review requires isolated candidate scope")
        from rec06_base04e_chatenois import validate_review
        validate_review(row)
    elif "base04e_week_review_id" in row:
        if not base04b_candidate_scope:
            raise ValueError("BASE04E review requires isolated candidate scope")
        from rec06_base04e_weekly import validate_review
        validate_review(row)
    elif base04b_candidate_scope or "base04b_direct_review_id" in row:
        if not base04b_candidate_scope:
            raise ValueError("BASE04B review requires isolated candidate scope")
        from rec06_base04b_direct import validate_review
        validate_review(row)
    if ("data62_direct_review_id" in row
            or isinstance(review, dict) and isinstance(review.get("observations"), list)
            and any(isinstance(o, dict) and "data62_capture_id" in o for o in review["observations"])):
        from rec06_data62_direct import validate_review
        validate_review(row)
    if review is None:
        return
    if not isinstance(review, dict) or review.get("status") not in ("pending", "corroborated"):
        raise ValueError("Invalid REC06 source crosscheck")
    parse_iso_date(review["checked_at"])
    observations = review["observations"]
    if not isinstance(observations, list) or not observations:
        raise ValueError("Missing REC06 source observations")
    for item in observations:
        if (not is_https_url(item.get("source_url"))
                or not all(isinstance(item.get(k), str) and item[k].strip()
                           for k in ("provider", "origin_station", "destination_station",
                                     "endpoint_status", "duration_kind", "capture_origin", "feed_relation"))
                or item["mode"] not in ("rail", "multimodal")
                or item["duration_kind"] not in ("published_day_minimum", "published_route_minimum",
                                                 "dated_service", "published_option_duration")
                or item["capture_origin"] not in ("current_page", "historical_cache", "current_gtfs")
                or item["feed_relation"] not in ("unknown", "operator", "same_operator_feed", "independent")
                or type(item["duration_min"]) is not int or not 1 <= item["duration_min"] <= 1440):
            raise ValueError("Invalid REC06 source observation")
        parse_iso_date(item["checked_at"])
        if item["capture_origin"] == "current_gtfs":
            _validate_direct_gtfs_capture(item, base04b_candidate_scope=base04b_candidate_scope)
        elif "gtfs_capture" in item:
            raise ValueError("GTFS capture requires explicit provenance")
        if item["service_date"] is not None:
            parse_iso_date(item["service_date"])
        if item["average_min"] is not None and (type(item["average_min"]) is not int
                or item["average_min"] < item["duration_min"]):
            raise ValueError("Invalid REC06 source average")
        if item["departure_local"] is not None or item["arrival_local"] is not None:
            if not item["service_date"] or not item["departure_local"] or not item["arrival_local"]:
                raise ValueError("Incomplete dated REC06 source sample")
            start, end = (time.fromisoformat(item[k]) for k in ("departure_local", "arrival_local"))
            elapsed = (end.hour*60+end.minute-start.hour*60-start.minute)%1440
            if (elapsed != item["duration_min"] or type(item["transfers"]) is not int
                    or item["transfers"] < 0):
                raise ValueError("Invalid REC06 crosscheck sample")
    selected = observations[0]
    if any(selected[k] != row[k] for k in ("source_url", "mode", "duration_min",
                                          "origin_station", "destination_station",
                                          "average_min", "service_date")):
        raise ValueError("REC06 crosscheck selected observation mismatch")
    if selected["capture_origin"] not in ("current_page", "current_gtfs"):
        if review["status"] == "corroborated":
            raise ValueError("Cached observation cannot qualify REC06 crosscheck")
    matching = [x for x in observations[1:]
                if x["provider"] != selected["provider"]
                and x["source_url"] != selected["source_url"]
                and x["mode"] == selected["mode"]
                and x["duration_min"] == selected["duration_min"]
                and x["capture_origin"] in ("current_page", "current_gtfs")
                and _equivalent_crosscheck_endpoints(row, selected, x)
                and _agreement_kind(selected, x) == review.get("agreement_kind")
                and _agreement_kind(selected, x) is not None]
    if review["status"] == "corroborated" and (not matching
            or review["concordance"] not in ("same_duration_shared_operator_feed",
                                             "same_duration_independent_source")):
        raise ValueError("REC06 crosscheck not corroborated")
    if review["status"] == "corroborated":
        if review["concordance"] == "same_duration_independent_source" and not any(
                x["feed_relation"] == "independent" for x in matching):
            raise ValueError("REC06 independent source not demonstrated")
        if review["concordance"] == "same_duration_shared_operator_feed" and (
                selected["feed_relation"] != "operator" or not any(
                    x["feed_relation"] == "same_operator_feed" for x in matching)):
            raise ValueError("REC06 shared operator feed not demonstrated")


def _validate_legacy_reconciliation(row):
    reconciliation = row.get("legacy_reconciliation")
    if row["kind"] != "official_dated_rail_service":
        if reconciliation is not None:
            raise ValueError("Legacy reconciliation requires exact dated service")
        return
    review = row.get("source_crosscheck") or {}
    if reconciliation is not None and (
            not isinstance(reconciliation, dict)
            or reconciliation.get("status") != "distinct_published_services"
            or type(reconciliation.get("historical_min")) is not int
            or reconciliation["historical_min"] <= 0
            or not is_https_url(reconciliation.get("historical_source_url"))
            or not reconciliation.get("notes")):
        raise ValueError("Invalid REC06 legacy reconciliation")
    if (review.get("status") != "corroborated"
            or review.get("agreement_kind") != "exact_dated_service"
            or row.get("average_min") is not None
            or row.get("price_range_eur") is not None):
        raise ValueError("Invalid REC06 legacy reconciliation")
    sample = row.get("service_sample") or {}
    first = review["observations"][0]
    if (first.get("duration_kind") != "dated_service"
            or first.get("transfers") != 0
            or not first.get("service_date")
            or sample.get("date") != first["service_date"]
            or any(sample.get(k) != first.get(k) for k in
                   ("departure_local", "arrival_local", "duration_min", "transfers"))):
        raise ValueError("Legacy reconciliation must match complete direct service")


def source_crosscheck_pending(row):
    review = row.get("source_crosscheck")
    return review is not None and review.get("status") != "corroborated"


@lru_cache(maxsize=1)
def _composed_rail_evidence():
    return json.loads(DATA.with_name("rec06_composed_rail_evidence_2026_12.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _multimodal_evidence():
    return json.loads(DATA.with_name("rec11d_multimodal_evidence_2026_11.json").read_text(encoding="utf-8"))


def validate_official_multimodal(row, evidence):
    """REC11D: validate a dated official option against its retained service evidence.

    The collector checks the full feed; this compact contract verifies only
    the admitted sample, never guarantees a connection or future operation.
    """
    def require(condition):
        if not condition:
            raise ValueError("Invalid REC06 official multimodal evidence")

    day = row["service_date"]
    key = row["base_id"], row["destination_id"]
    # DATA52: only the explicitly retained line-816 return via Colmar.
    # Do not broaden the old rail-first contract or infer a reverse service.
    bus_first = (row.get("direction_scope") == "destination_to_base"
                 and key in (("riquewihr", "mulhouse"), ("riquewihr", "strasbourg")))
    if bus_first:
        captures = [c for c in evidence.get("reviewed_return_captures", [])
                    if c["service_date"] == day
                    and any((j["base_id"], j["destination_id"]) == key for j in c["journeys"])]
        require(len(captures) == 1)
        evidence = captures[0]
        from data52_research_manifest import validate_retained_riquewihr
        validate_retained_riquewihr(evidence)
        require(evidence["source_url"] == "https://transport.data.gouv.fr/resources/83634"
                and evidence["final_url"] == "https://tsi.grandest2.cityway.fr/ftp/opendata/REGION_GRANDEST.gtfs.zip"
                and re.fullmatch(r"[0-9a-f]{64}", evidence["raw_gtfs_sha256"])
                and re.fullmatch(r"[0-9a-f]{64}", evidence["artifact_zip_sha256"])
                and type(evidence["artifact_id"]) is int and evidence["artifact_id"] > 0
                and type(evidence["run_id"]) is int and evidence["run_id"] > 0
                and not evidence["service_calendars"] and not evidence["frequency_templates"]
                and row["valid_for_2027"] is False and row["return_verified"] is False)
    require(day == evidence["service_date"] and row["source_url"] == evidence["source_url"]
            and row["average_min"] is None and row["price_range_eur"] is None
            and not row.get("source_crosscheck") and row["mode"] == "multimodal")
    key = row["base_id"], row["destination_id"]
    matches = [j for j in evidence["journeys"] if (j["base_id"], j["destination_id"]) == key]
    require(len(matches) == 1)
    journey = matches[0]
    by_trip = {l["trip_id"]: l for l in evidence["legs"]}
    stops = {s["stop_id"]: s for s in evidence["stops"]}
    require(len(by_trip) == len(evidence["legs"]) and len(stops) == len(evidence["stops"]))
    legs = [by_trip[t] for t in journey["trip_ids"]]
    require(len(legs) in (2, 3) and len(set(journey["trip_ids"])) == len(legs)
            and len(journey["connections"]) == len(legs)-1)
    # The retained feed is calendar_dates-only for these specific services.
    # Do not infer availability from the feed's overall date range.
    active = {r["service_id"] for r in evidence["service_exceptions"]
              if r["date"] == day.replace("-", "") and r["exception_type"] == "1"}
    active -= {r["service_id"] for r in evidence["service_exceptions"]
               if r["date"] == day.replace("-", "") and r["exception_type"] == "2"}
    def seconds(clock):
        t = time.fromisoformat(clock)
        return t.hour * 3600 + t.minute * 60 + t.second
    for leg in legs:
        origin, dest = leg["origin"], leg["destination"]
        require(leg["service_id"] in active and leg["route_type"] in (("2", "204") if bus_first else ("2", "3"))
                and origin["pickup_type"] in ("0", "") and dest["drop_off_type"] in ("0", "")
                and origin["stop_sequence"] < dest["stop_sequence"]
                and seconds(origin["departure_time"]) < seconds(dest["arrival_time"])
                and stops[origin["stop_id"]]["location_type"] == stops[dest["stop_id"]]["location_type"] == "0")
    if bus_first:
        require(len(legs) == 2
                and (legs[0]["route_type"], legs[0]["agency_id"], legs[0]["route_id"],
                     legs[0]["route_short_name"]) == ("204", "CG68", "CG68:1003228", "816")
                and legs[1]["route_type"] == "2" and legs[1]["agency_id"] == "SNCF"
                and legs[0]["origin"]["stop_id"] == "CG68:575"
                and legs[0]["destination"]["stop_id"] == "CG68:130"
                and legs[1]["origin"]["stop_id"] == "SNCF:OCETrainTER87182014"
                and legs[1]["destination"]["stop_id"] == {
                    "mulhouse": "SNCF:OCETrainTER87182063",
                    "strasbourg": "SNCF:OCETrainTER87212027"}[key[1]]
                and stops["CG68:130"]["parent_station"] == "ST:139982")
    else:
        require(all(l["route_type"] == "2" for l in legs[:-1]) and legs[-1]["route_type"] == "3")
    first, last = legs[0]["origin"], legs[-1]["destination"]
    require(stops[first["stop_id"]]["label"] == key[0] and stops[last["stop_id"]]["label"] == key[1]
            and stops[first["stop_id"]]["stop_name"] == row["origin_station"]
            and stops[last["stop_id"]]["stop_name"] == row["destination_station"])
    for left, right, link in zip(legs, legs[1:], journey["connections"]):
        a, b = left["destination"]["stop_id"], right["origin"]["stop_id"]
        wait = seconds(right["origin"]["departure_time"]) - seconds(left["destination"]["arrival_time"])
        require((a, b) == (link["from_stop_id"], link["to_stop_id"])
                and wait == link["wait_seconds"] and wait >= link["minimum_seconds"] >= 1200)
        rules = [r for r in evidence["transfer_rules"]
                 if (r["from_stop_id"], r["to_stop_id"]) == (a, b)]
        require(not any(r["transfer_type"] not in ("0", "2")
                        or int(r["min_transfer_time"] or 0) > link["minimum_seconds"] for r in rules))
        if a != b:
            require(bool(rules) and stops[a]["parent_station"] == stops[b]["parent_station"])
    duration = seconds(last["arrival_time"]) - seconds(first["departure_time"])
    sample = row["service_sample"]
    require(duration == row["duration_min"] * 60 == sample["duration_min"] * 60
            and sample["date"] == day and sample["transfers"] == len(legs)-1
            and seconds(sample["departure_local"]) == seconds(first["departure_time"])
            and seconds(sample["arrival_local"]) == seconds(last["arrival_time"]))
    return journey


def _validate_connection_review(row):
    """Optional published connection caveats; no change to qualification."""
    review = row.get("connection_review")
    if review is None:
        return
    def require(condition):
        if not condition:
            raise ValueError("Invalid REC06 connection review")
    status = review.get("status")
    if status == "published_short_connection":
        require(row["kind"] == "official_dated_rail" and row.get("capture_origin") == "live"
                and not source_crosscheck_pending(row) and row.get("service_sample")
                and row["service_sample"]["transfers"] > 0
                and review.get("editorial_threshold_min") == 15
                and type(review.get("minimum_wait_min")) is int
                and 0 < review["minimum_wait_min"] < 15)
        alternative = review["alternative"]
        require(alternative["date"] == row["service_date"]
                and type(alternative["minimum_wait_min"]) is int
                and alternative["minimum_wait_min"] >= 15
                and type(alternative["transfers"]) is int and alternative["transfers"] > 0
                and type(alternative["duration_min"]) is int
                and alternative["duration_min"] >= row["duration_min"])
        start, end = (time.fromisoformat(alternative[key]) for key in ("departure_local", "arrival_local"))
        require((end.hour*60+end.minute-start.hour*60-start.minute)%1440 == alternative["duration_min"])
    elif status == "estimated_interstation_transfer":
        require(row["kind"] == "secondary_complete_option" and row["mode"] == "multimodal"
                and row["service_date"] is None and row["service_sample"] is None
                and review.get("urban_service_timed") is False
                and review.get("editorial_threshold_min") == 30
                and type(review.get("minimum_nominal_slack_min")) is int
                and review["minimum_nominal_slack_min"] >= 30)
        if "eurostar_editorial_slack_min" in review:
            require(review["eurostar_editorial_slack_min"] == 60
                    and review["minimum_nominal_slack_min"] >= 60)
    elif status == "coach_duration_only":
        require(row["kind"] == "secondary_complete_option" and row["mode"] == "multimodal"
                and row["service_date"] is None and row["service_sample"] is None
                and type(review.get("local_clock_verified")) is bool
                and (not review["local_clock_verified"] or review.get("agency_timezone") == "UTC"))
    else:
        require(False)


def directed_route_scope(origin, destination, bases, destinations):
    """Return the permitted role for exact directed catalog identities.

    Existing outbound pairs take precedence. A reversed catalog role is not
    evidence of a reversed journey; it requires an explicit reviewed record.
    """
    if canonical_destination_id(origin) == canonical_destination_id(destination):
        return None
    if origin in bases and destination in destinations:
        return "base_to_destination"
    if origin in destinations and destination in bases:
        return "destination_to_base"
    return None


def _validate_explicit_return(row):
    """Return extension: stricter than the legacy outbound record contract."""
    if row["direction_scope"] != "destination_to_base" or row.get("price_range_eur") is not None:
        raise ValueError("Invalid explicit REC06 return")
    kind = row["kind"]
    if kind == "official_bus_timetable":
        if "base04e_chatenois_review_id" in row:
            from rec06_base04e_chatenois import validate_review
            validate_review(row)
            return
        from rec06_data55_bus import validate_reviewed_bus_return
        validate_reviewed_bus_return(row)
        return
    if kind in (COMPOSED_KIND, "official_dated_multimodal", COMPOSED_MULTIMODAL_KIND):
        # Existing registered chain validators bind exact endpoints and calendars.
        return
    review = row.get("source_crosscheck") or {}
    sample = row.get("service_sample") or {}
    if (kind != "official_dated_rail_service" or review.get("status") != "corroborated"
            or review.get("agreement_kind") != "exact_dated_service"
            or not row.get("service_date") or sample.get("date") != row["service_date"]
            or sample.get("duration_min") != row["duration_min"]):
        raise ValueError("Explicit return requires reviewed complete dated evidence")
    selected = (review.get("observations") or [{}])[0]
    if (selected.get("endpoint_status") != "named_endpoints"
            or selected.get("duration_kind") != "dated_service"
            or selected.get("feed_relation") != "operator"
            or not selected.get("service_id")
            or any(sample.get(k) != selected.get(k) for k in
                   ("departure_local", "arrival_local", "transfers"))):
        raise ValueError("Explicit return sample does not match reviewed service")


def validate_research(data, *, base04b_candidate_scope=False):
    if data.get("schema_version") != 1 or data.get("scope") != "rec06_directional_base_research":
        raise ValueError("Invalid REC06 research schema")
    parse_iso_date(data["checked_at"])
    from base_research_expanded_model import load_research
    from trip01_supplemental_discovery import build_exploration_discovery
    bases = {r["id"] for r in load_research(include_candidates=True)["cities"]}
    destinations = {r["id"] for r in build_exploration_discovery()["destinations"]}
    if base04b_candidate_scope:
        from base04b_candidate_evidence_model import SCOPE
        candidate_scope = json.loads(SCOPE.read_text(encoding="utf-8"))
        candidate_ids = set(candidate_scope["base_ids"])
        if candidate_ids & bases or data["housing"] or data["urban"]:
            raise ValueError("BASE04B scope must remain isolated and logistics-only")
        bases = candidate_ids
        destinations = set(candidate_scope["destination_ids"])
    def source(row, allowed_origins=bases):
        if not is_https_url(row.get("source_url")) or row["base_id"] not in allowed_origins:
            raise ValueError("Invalid REC06 evidence source/base")
        parse_iso_date(row["checked_at"])
    pairs = {}
    canonical_pairs = set()
    for row in data["routes"]:
        key = row["base_id"], row["destination_id"]
        role = directed_route_scope(*key, bases, destinations)
        declared = row.get("direction_scope", "base_to_destination")
        if role is None or declared != role:
            raise ValueError("Invalid REC06 route direction scope")
        source(row, destinations if role == "destination_to_base" else bases)
        canonical_key = tuple(canonical_destination_id(x) for x in key)
        if (key in pairs or canonical_key in canonical_pairs
                or row["kind"] not in KINDS.get(row["mode"], set())
                or type(row["duration_min"]) is not int or not 1 <= row["duration_min"] <= 1440
                or row["valid_for_2027"] is not False or row["return_verified"] is not False
                or not all(isinstance(row.get(k), str) and row[k].strip()
                           for k in ("origin_station", "destination_station", "notes"))):
            raise ValueError("Invalid REC06 route")
        expected_kind = {COMPOSED_KIND: COMPOSED_DURATION,
                         COMPOSED_MULTIMODAL_KIND: COMPOSED_DURATION,
                         "official_dated_rail":"published_day_minimum",
                         "official_dated_rail_service":"service_duration",
                         "secondary_rail_summary":"published_route_minimum",
                         "official_bus_timetable":"service_duration",
                         "official_dated_multimodal":"service_duration",
                         "secondary_complete_option":"published_option_duration",
                         "secondary_route_summary":"inconclusive_summary"}[row["kind"]]
        if row["duration_kind"] != expected_kind:
            raise ValueError("Invalid REC06 duration provenance")
        sample = row.get("service_sample")
        if sample is not None:
            if sample["date"] is not None:
                parse_iso_date(sample["date"])
            start, end = (time.fromisoformat(sample[k]) for k in ("departure_local","arrival_local"))
            elapsed = (end.hour*60+end.minute-start.hour*60-start.minute)%1440
            if row["kind"] == COMPOSED_MULTIMODAL_KIND:
                elapsed = ((end.hour*3600+end.minute*60+end.second
                            -start.hour*3600-start.minute*60-start.second)+59)//60
            if (type(sample["duration_min"]) is not int or sample["duration_min"] != elapsed
                    or type(sample["transfers"]) is not int or sample["transfers"] < 0
                    or (row["service_date"] is not None and sample["date"] != row["service_date"])
                    or (row["mode"] == "rail" and sample["duration_min"] < row["duration_min"])):
                raise ValueError("Invalid REC06 service sample")
        avg = row["average_min"]
        if avg is not None and (type(avg) is not int or avg < row["duration_min"]):
            raise ValueError("Invalid average")
        if row["service_date"] is not None:
            parse_iso_date(row["service_date"])
        if row["kind"] == "official_dated_rail" and not row["service_date"]:
            raise ValueError("Dated sample requires date")
        price = row["price_range_eur"]
        if role == "destination_to_base" and price is not None:
            raise ValueError("Explicit return cannot carry an outbound price estimate")
        if price is not None and (len(price) != 2 or not all(type(x) in (int,float) for x in price)
                                  or not 0 <= price[0] <= price[1]
                                  or row["price_scope"] != "outbound_estimate_unit_unverified"):
            raise ValueError("Invalid indicative price")
        if "capture_origin" in row or "weekday_sample" in row:
            service = row.get("service_date")
            capture = row.get("capture_origin")
            review = row.get("capture_review")
            if (row["kind"] != "official_dated_rail" or not service
                    or capture not in ("live", "cache")
                    or row.get("weekday_sample") != ("monday", "tuesday", "wednesday", "thursday",
                                                     "friday", "saturday", "sunday")[date.fromisoformat(service).weekday()]
                    or review not in (("not_reproduced", "cache_reread") if capture == "cache"
                                      else ("current_table",))):
                raise ValueError("Invalid REC06 dated capture provenance")
        if row["kind"] == COMPOSED_KIND:
            validate_composed_rail(row, _composed_rail_evidence())
        if row["kind"] == "official_dated_multimodal":
            validate_official_multimodal(row, _multimodal_evidence())
        if row["kind"] == COMPOSED_MULTIMODAL_KIND:
            validate_multimodal_composition(row)
        _validate_quality_review(row)
        _validate_source_crosscheck(row, base04b_candidate_scope=base04b_candidate_scope)
        _validate_legacy_reconciliation(row)
        _validate_connection_review(row)
        if role == "destination_to_base":
            _validate_explicit_return(row)
        canonical_pairs.add(canonical_key)
        pairs[key] = deepcopy(row)
    seen = set()
    for row in data["housing"]:
        source(row)
        key = row["base_id"], row["source_url"]
        if (key in seen or not 0 < row["monthly_eur_incl_charges"] < 15000
                or not 0 < row["size_m2"] < 1000 or row["advertised_capacity"] < 2
                or row["availability_2027_confirmed"] is not False
                or row["internet_verified"] is not False or row["all_fees_verified"] is not False
                or row["quote_total_eur"] is not None):
            raise ValueError("Invalid REC06 housing observation")
        if (row["advertised_internet"] not in ("included","excluded","unknown")
                or row["internet_speed_mbps"] is not None
                or row["remote_work_suitability"] != "unverified"
                or set(row["utilities_included"]) & set(row["utilities_excluded"])
                or not row["remote_work_note"] or type(row["minimum_months"]) is not int
                or row["minimum_months"] < 1
                or (row.get("maximum_months") is not None and
                    (type(row["maximum_months"]) is not int
                     or row["maximum_months"] < row["minimum_months"]))
                or (row["short_stay_surcharge_eur_month"] is not None
                    and (row["short_stay_surcharge_eur_month"] <= 0
                         or row["short_stay_threshold_months"] <= row["minimum_months"]))):
            raise ValueError("Invalid REC06 housing conditions")
        seen.add(key)
    for row in data["urban"]:
        source(row)
        if (row["kind"] not in ("monthly_pass", "monthly_bus_cap") or not 0 < row["amount_eur"] < 1000
                or row["valid_for_2027"] is not False or row["eligibility_confirmed"] is not False
                or not all(is_https_url(url) for url in row.get("additional_source_urls", []))):
            raise ValueError("Invalid REC06 urban reference")
    return {"by_pair": pairs, "housing": deepcopy(data["housing"]), "urban": deepcopy(data["urban"])}

@lru_cache(maxsize=1)
def _cached():
    return validate_research(json.loads(DATA.read_text(encoding="utf-8")))

def load_rec06():
    return deepcopy(_cached())

def living_for_base(base_id):
    data = _cached()
    return {k: [deepcopy(r) for r in data[k] if r["base_id"] == base_id]
            for k in ("housing", "urban")}


def current_projection_options():
    """Explicit live-only overlay: historical audit callers retain their frozen inputs."""
    return {"rec06_overlay": load_rec06()}


def complete_nonrail_reference(cell):
    """Only a complete published nonrail option, never a sum or ambiguous mode."""
    if cell.get("category") != "no_time":
        return False
    extra = cell.get("rec06_reference") or {}
    village = (cell.get("village_connection") or {}).get("full_journey_review") or {}
    return ((extra.get("mode") == "multimodal" and not source_crosscheck_pending(extra))
            or village.get("accepted_for_display") is True)


def composed_rail_detail(row):
    """Presentation derived from the same evidence validated by REC06."""
    if row.get("kind") != COMPOSED_KIND:
        return None
    evidence = _composed_rail_evidence()
    journey = validate_composed_rail(row,evidence)
    from rec06_data52_crossfeed import is_reviewed_crossfeed
    if is_reviewed_crossfeed(row) or "base04e_week_review_id" in row or "base04e_international_review_id" in row:
        return deepcopy(journey)
    captures = {c["id"]:c for c in evidence["captures"]}
    return {**deepcopy(journey), "legs": [
        {**deepcopy(leg), "source_url":captures[leg["capture_id"]]["source_url"],
         "access_method":captures[leg["capture_id"]]["access_method"],
         "opened_table_date":captures[leg["capture_id"]].get("opened_table_date"),
         **({k:deepcopy(captures[leg["capture_id"]][k])
             for k in ("annual_sections", "annual_calendar_pages", "annual_calendar",
                       "calendar_note", "operation_context", "operation_notice_url")
             if k in captures[leg["capture_id"]]} if
            captures[leg["capture_id"]]["access_method"]=="official_annual_timetable" else {})}
        for leg in journey["legs"]]}


def rec06_duration_label(row):
    if row.get("kind") == COMPOSED_MULTIMODAL_KIND:
        return "composição multimodal datada · não é mínimo · conexão não garantida"
    if row.get("kind") == COMPOSED_KIND:
        return "composição datada de horários oficiais · não é mínimo · conexão não garantida"
    connection = row.get("connection_review") or {}
    if connection.get("status") == "published_short_connection":
        return f'mínimo publicado · conexão curta ({connection["minimum_wait_min"]} min) · fim de semana não confirmado'
    if connection.get("status") == "estimated_interstation_transfer":
        return "opção integral · transferência urbana estimada"
    if connection.get("status") == "coach_duration_only":
        return ("opção rodoviária · duração publicada, relógios convertidos do GTFS"
                if connection.get("local_clock_verified") else
                "opção rodoviária · duração publicada, horário local não confirmado")
    if row.get("kind") == "official_dated_rail_service":
        return "serviço datado corroborado · não é mínimo geral"
    if source_crosscheck_pending(row):
        return "mínimo publicado · confirmação cruzada pendente"
    review = row.get("source_crosscheck") or {}
    if review.get("agreement_kind") == "service_duration_only":
        return "mínimo publicado · duração corroborada em serviço, não o mínimo"
    weekday = row.get("weekday_sample") in ("monday","tuesday","wednesday","thursday","friday")
    if row.get("capture_origin") == "cache":
        return ("captura histórica em cache · sem reprodução ao vivo"
                + (" · dia útil, fim de semana não confirmado" if weekday else ""))
    if weekday:
        return "mínimo publicado · dia útil, fim de semana não confirmado"
    return {"published_day_minimum":"mínimo publicado no dia da amostra",
            "published_route_minimum":"mínimo publicado na página",
            "service_duration":"duração de um serviço",
            "published_option_duration":"duração de uma opção integral",
            "inconclusive_summary":"resumo não comparável"}[row["duration_kind"]]
