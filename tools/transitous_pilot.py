"""Offline Transitous plan pilot: inspect captures; never query API or admit REC06 data."""
import argparse
import hashlib
import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

SOURCE = "https://api.transitous.org/api/v6/plan"
TRANSIT = {"BUS", "COACH", "REGIONAL_RAIL", "HIGHSPEED_RAIL", "LONG_DISTANCE",
           "SUBWAY", "TRAM", "SUBURBAN", "NIGHT_RAIL", "FERRY", "FUNICULAR",
           "CABLE_CAR", "GONDOLA", "AERIAL_LIFT", "AREAL_LIFT", "METRO",
           "REGIONAL_FAST_RAIL", "RAIL"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_json_object(items):
    require(len(items) == len(dict(items)), "duplicate JSON key")
    return dict(items)


def instant(value):
    require(isinstance(value, str), "missing timestamp")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(result.utcoffset() is not None, "timestamp must include offset")
    return result


def url_context(url, source):
    require(isinstance(url, str), "invalid capture URL")
    actual, expected = urlsplit(url), urlsplit(source)
    require((actual.scheme, actual.netloc, actual.path) ==
            (expected.scheme, expected.netloc, expected.path)
            and not actual.fragment, "unexpected capture endpoint")
    items = parse_qsl(actual.query, keep_blank_values=True, strict_parsing=True)
    require(len(items) == len(dict(items)), "duplicate query parameter")
    return dict(items)


def capture_context(raw, metadata, source):
    """Caller-recorded HTTP context, not provider authentication."""
    require(isinstance(metadata, dict), "missing capture metadata")
    instant(metadata["captured_at"])
    require(type(metadata["http_status"]) is int and metadata["http_status"] == 200,
            "capture HTTP status not 200")
    require(metadata["sha256"] == hashlib.sha256(raw).hexdigest(), "capture hash mismatch")
    params = url_context(metadata["request_url"], source)
    return params


def point(value):
    lat, lon = value["lat"], value["lon"]
    require(all(type(v) in (int, float) and math.isfinite(v) for v in (lat, lon))
            and -90 <= lat <= 90 and -180 <= lon <= 180, "invalid coordinates")
    return lat, lon


def same_point(a, b):
    return all(abs(x-y) <= 1e-5 for x, y in zip(point(a), point(b)))


def duration(row, start, end):
    seconds = row["duration"]
    require(type(seconds) is int and seconds >= 0
            and (end-start).total_seconds() == seconds, "duration mismatch")
    return seconds


def compact_place(value):
    return {k: value[k] for k in ("name", "lat", "lon", "stopId", "tz")
            if k in value}


def inspect_itinerary(row, origin, destination, requested, window):
    start, end = instant(row["startTime"]), instant(row["endTime"])
    elapsed = duration(row, start, end)
    require(elapsed > 0, "empty duration")
    legs = row["legs"]
    require(isinstance(legs, list) and legs, "missing legs")
    require(same_point(legs[0]["from"], origin) and same_point(legs[-1]["to"], destination),
            "itinerary endpoint mismatch")
    previous_end, previous_place = start, origin
    movement = walk = transit_count = 0
    compact = []
    previous_transit = None
    walked_between = False
    min_transfers = max_transfers = 0
    for leg in legs:
        a, b = instant(leg["startTime"]), instant(leg["endTime"])
        seconds = duration(leg, a, b)
        require(a >= previous_end and b <= end, "overlapping or out-of-bounds legs")
        require(same_point(previous_place, leg["from"]), "disconnected legs")
        mode = leg["mode"]
        require(mode == "WALK" or mode in TRANSIT, "unsupported mode")
        if mode != "WALK":
            require(leg.get("cancelled") is False and leg.get("scheduled") is True,
                    "cancelled or non-scheduled transport")
            require(all(isinstance(leg.get(k), str) and leg[k].strip()
                        for k in ("agencyName", "tripId", "source")), "missing transport provenance")
            require(all(isinstance(leg[p].get("stopId"), str) and leg[p]["stopId"].strip()
                        for p in ("from", "to")), "missing stop identity")
            require(leg["from"].get("pickupType") == "NORMAL"
                    and leg["to"].get("dropoffType") == "NORMAL", "nonstandard boarding/alighting")
            # A new boarding normally counts as a transfer. Same-trip adjacent
            # segments are ambiguous unless continuity is explicitly declared.
            interline = leg.get("interlineWithPreviousLeg")
            require(interline is None or type(interline) is bool, "invalid interline marker")
            if previous_transit is not None:
                same_trip = (leg["agencyName"], leg["tripId"]) == (
                    previous_transit["agencyName"], previous_transit["tripId"])
                if interline is True:
                    require(not walked_between, "interline continuity contradicts walking between services")
                    pass  # explicitly declared through-service (not independently confirmed)
                elif same_trip and not walked_between:
                    max_transfers += 1  # possible segment split or reboarding
                else:
                    min_transfers += 1
                    max_transfers += 1
            else:
                require(interline is not True, "first transport leg marked interline")
            previous_transit = leg
            walked_between = False
            transit_count += 1
            movement += seconds
        else:
            walk += seconds
            if previous_transit is not None and seconds > 0:
                walked_between = True
        compact.append({"mode": mode, "from": compact_place(leg["from"]),
                        "to": compact_place(leg["to"]), "startTime": leg["startTime"],
                        "endTime": leg["endTime"], "duration": seconds,
                        **{k: leg[k] for k in ("agencyName", "tripId", "routeId", "displayName",
                                                "source", "realTime", "scheduled", "interlineWithPreviousLeg") if k in leg}})
        previous_end, previous_place = b, leg["to"]
    require(instant(legs[0]["startTime"]) == start and previous_end == end,
            "itinerary/leg boundary mismatch")
    require(transit_count > 0, "no public transport leg")
    transfers = row["transfers"]
    require(type(transfers) is int and min_transfers <= transfers <= max_transfers,
            "transfer count inconsistent with transport legs")
    in_window = requested <= start <= requested + timedelta(minutes=window)
    return {"startTime": row["startTime"], "endTime": row["endTime"],
            "elapsed_seconds": elapsed, "wait_before_departure_seconds": int((start-requested).total_seconds()),
            "arrival_from_query_seconds": int((end-requested).total_seconds()),
            "walking_seconds": walk, "transport_seconds": movement,
            "connection_wait_seconds": elapsed-walk-movement,
            "transfers": transfers, "transfer_count_bounds": [min_transfers, max_transfers],
            "transfer_count_ambiguous": min_transfers != max_transfers,
            "in_window": in_window, "legs": compact}


def inspect_capture(raw, *, base_id, destination_id, origin, destination, query_time, scope,
                    window_minutes, capture_metadata=None):
    require(scope in {"centre_to_destination", "station_to_station"}, "unknown scope")
    require(type(window_minutes) is int and window_minutes > 0, "invalid departure window")
    require(bool(base_id) and bool(destination_id) and base_id != destination_id, "invalid pair")
    requested = instant(query_time)
    query_parameters = None
    if capture_metadata is not None:
        query_parameters = capture_context(raw, capture_metadata, SOURCE)
        require(same_point(coordinates(query_parameters.pop("fromPlace")), origin)
                and same_point(coordinates(query_parameters.pop("toPlace")), destination)
                and instant(query_parameters.pop("time")) == requested,
                "detailed capture/query mismatch")
    payload = json.loads(raw, object_pairs_hook=unique_json_object)
    require(same_point(payload["from"], origin) and same_point(payload["to"], destination),
            "capture/query endpoint mismatch")
    rows = payload["itineraries"]
    require(isinstance(rows, list), "invalid itineraries")
    accepted, rejected = [], []
    for i, row in enumerate(rows):
        try:
            accepted.append({"index": i, **inspect_itinerary(
                row, origin, destination, requested, window_minutes)})
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
            rejected.append({"index": i, "reason": str(exc)})
    eligible = [r for r in accepted if r["in_window"]]
    return {"base_id": base_id, "destination_id": destination_id, "scope": scope,
            "origin": origin, "destination": destination, "query_time": query_time,
            "window_minutes": window_minutes, "source_url": SOURCE,
            "attribution": ["https://transitous.org/sources/", "https://www.openstreetmap.org/copyright"],
            "capture_sha256": hashlib.sha256(raw).hexdigest(),
            "request_parameters_echoed": bool(payload.get("requestParameters")),
            "capture_metadata": capture_metadata, "query_parameters": query_parameters,
            "returned_count": len(rows), "validated_count": len(accepted), "rejected": rejected,
            "in_window_count": len(eligible),
            "shortest_returned_in_window_index": min(eligible, key=lambda r: (
                r["elapsed_seconds"], r["arrival_from_query_seconds"], r["index"]))["index"] if eligible else None,
            "earliest_arrival_in_window_index": min(eligible, key=lambda r: (
                r["arrival_from_query_seconds"], r["elapsed_seconds"], r["index"]))["index"] if eligible else None,
            "itineraries": accepted, "experimental_only": True, "valid_for_2027": False,
            "return_verified": False, "admission": False,
            "limitations": ["Caller supplies query context; response may not echo parameters.",
                            "No exhaustive timetable, minimum, fare or actual operation confirmed.",
                            "Compare only identical endpoint methodology, date and departure window."]}


def coordinates(value):
    lat, lon = map(float, value.split(","))
    result = {"lat": lat, "lon": lon}
    point(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--base-id", required=True)
    parser.add_argument("--destination-id", required=True)
    parser.add_argument("--origin", required=True, type=coordinates)
    parser.add_argument("--destination", required=True, type=coordinates)
    parser.add_argument("--query-time", required=True)
    parser.add_argument("--scope", required=True, choices=("centre_to_destination", "station_to_station"))
    parser.add_argument("--window-minutes", required=True, type=int)
    parser.add_argument("--metadata", type=Path, help="recorded request URL, HTTP status, timestamp, SHA-256")
    args = vars(parser.parse_args())
    capture = args.pop("capture")
    metadata = args.pop("metadata")
    if metadata is not None:
        args["capture_metadata"] = json.loads(metadata.read_text(encoding="utf-8"))
    print(json.dumps(inspect_capture(capture.read_bytes(), **args), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
