"""Prepare Transitous batches and inspect local captures; no HTTP client."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode

from destination_identity import canonical_destination_id as identity
from tools.transitous_pilot import capture_context, instant, point, require, same_point, url_context, unique_json_object
from tools.transitous_quality import attach_quality

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://api.transitous.org/api/experimental/one-to-many-intermodal"
# Explicit surface modes; TRANSIT would also permit aircraft.
PARAMETERS = {"transitModes": "RAIL,HIGHSPEED_RAIL,LONG_DISTANCE,NIGHT_RAIL,REGIONAL_FAST_RAIL,REGIONAL_RAIL,SUBURBAN,SUBWAY,BUS,COACH,TRAM,FERRY,FUNICULAR,AERIAL_LIFT,CABLE_CAR",
              "preTransitModes": "WALK", "postTransitModes": "WALK", "directMode": "WALK",
              "arriveBy": "false", "maxPreTransitTime": "900", "maxPostTransitTime": "900",
              "maxDirectTime": "1800"}
ATTRIBUTION = ["https://transitous.org/sources/", "https://www.openstreetmap.org/copyright"]
COORDINATE_SOURCES = (
    ("data/attractions_2027.json", "destinations"),
    ("data/trip01_supplemental_destinations_2027.json", "destinations"),
    ("data/data23_france_base_candidates_2026_11.json", "cities"),
    ("data/exploration_bases_2027.json", "bases"),
    ("data/exploration_bases_2027.json", "destinations"),
    ("data/itinerary_options_2027.json", "places"),
    ("docs/audits/data42_routing_points_2026_12.json", "places"),
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def coordinate_index(root=ROOT):
    """First existing catalog reference wins; no geocoding or station inference."""
    index = {}
    for path, field in COORDINATE_SOURCES:
        for row in read(root / path)[field]:
            if "lat" not in row or "lon" not in row:
                continue
            coords = {"lat": row["lat"], "lon": row["lon"]}
            point(coords)
            index.setdefault(identity(row["id"]), {**coords, "source_file": path,
                             "source_field": field, "source_id": row["id"],
                             "precision": row.get("coordinates_precision", "catalog_point"),
                             "routing_point_verified": False,
                             "source_url": row.get("source_url"),
                             "source_note": row.get("source_note"),
                             "checked_at": row.get("checked_at")})
    return index


def unique(rows):
    ids = [row["id"] for row in rows]
    require(len(ids) == len(set(ids)) == len(set(map(identity, ids))), "duplicate identity")
    return sorted(ids)


def make_request(base, origin, destinations, query_time, parameters, scope):
    body = {"base_id": base, "origin": origin, "destinations": destinations,
            "query_time": query_time, "parameters": parameters, "scope": scope}
    return {**body, "request_id": digest(body)}


def query_profile(walk_minutes=15):
    require(type(walk_minutes) is int and walk_minutes in {15, 30, 45},
            "walk experiment must be 15, 30 or 45 minutes")
    return {**PARAMETERS, "maxPreTransitTime": str(walk_minutes*60),
            "maxPostTransitTime": str(walk_minutes*60),
            "maxDirectTime": str(max(30, walk_minutes)*60)}


def prepare(bases, destinations, coordinates, query_time, batch_size=3, walk_minutes=15):
    """Every catalog pair appears, even local and unqueryable pairs."""
    instant(query_time)
    require(type(batch_size) is int and batch_size > 0, "invalid batch size")
    parameters = query_profile(walk_minutes)
    base_ids, dest_ids = unique(bases), unique(destinations)
    pairs, requests = [], []
    for base in base_ids:
        origin = coordinates.get(identity(base))
        origin = dict(origin) if origin is not None else None
        eligible = []
        for dest in dest_ids:
            target = coordinates.get(identity(dest))
            target = dict(target) if target is not None else None
            row = {"base_id": base, "destination_id": dest, "origin": origin,
                   "destination": target}
            if identity(base) == identity(dest):
                row["status"] = "local"
            elif origin is None or target is None or origin.get("precision") == "site":
                row["status"] = "missing_coordinate"
            else:
                point(origin)
                point(target)
                row["status"] = "awaiting_capture"
                eligible.append((row, {**target, "id": dest}))
            pairs.append(row)
        for start in range(0, len(eligible), batch_size):
            batch = eligible[start:start+batch_size]
            req = make_request(base, origin, [target for _, target in batch], query_time,
                               dict(parameters), "centre_to_destination")
            requests.append(req)
            for row, _ in batch:
                row["request_id"] = req["request_id"]
    return {"experimental_only": True, "query_time": query_time, "batch_size": batch_size,
            "source_url": SOURCE, "attribution": ATTRIBUTION, "pairs": pairs, "requests": requests,
            "parameters": parameters, "walk_minutes": walk_minutes,
            "coordinate_review_required": True,
            "base_count": len(base_ids), "destination_count": len(dest_ids),
            "admission": False, "valid_for_2027": False, "return_verified": False}


def prepare_catalog(query_time, batch_size=3, full=False, walk_minutes=15):
    from base_research_expanded_model import load_research
    from trip01_supplemental_discovery import build_exploration_discovery
    bases = load_research(include_candidates=True)["cities"]
    destinations = build_exploration_discovery()["destinations"]
    if not full:
        wanted = read(ROOT / "docs/audits/data39a_documentary_recovery_2026_11.json")["scope"]
        require(set(wanted) <= {d["id"] for d in destinations}, "priority outside discovery")
        destinations = [d for d in destinations if d["id"] in wanted]
    return prepare(bases, destinations, coordinate_index(), query_time, batch_size, walk_minutes)


def request_url(req):
    def coord(p):
        return f"{p['lat']};{p['lon']}"
    return SOURCE + "?" + urlencode({"one": coord(req["origin"]),
                "many": ",".join(coord(p) for p in req["destinations"]),
                "time": req["query_time"], **req["parameters"]})


def seconds(value):
    # JSON scientific notation decodes as float. Preserve integer seconds exactly.
    require(type(value) in (int, float) and math.isfinite(value) and value >= 0
            and int(value) == value, "invalid duration seconds")
    return int(value)


def validate_request(req):
    body = {k: v for k, v in req.items() if k != "request_id"}
    require(req["request_id"] == digest(body), "request fingerprint mismatch")
    instant(req["query_time"])
    point(req["origin"])
    require(req["scope"] in {"centre_to_destination", "station_to_station"}, "invalid scope")
    destinations = req["destinations"]
    require(bool(destinations) and len({identity(d["id"]) for d in destinations}) == len(destinations),
            "empty or duplicate destination list")
    for d in destinations:
        point(d)
        require(identity(d["id"]) != identity(req["base_id"]), "local destination in request")


def inspect_batch(req, raw, metadata=None):
    validate_request(req)
    require(isinstance(raw, bytes), "capture must be bytes")
    if metadata is not None:
        require(capture_context(raw, metadata, SOURCE) == url_context(request_url(req), SOURCE),
                "capture URL does not match request")
    payload = json.loads(raw, object_pairs_hook=unique_json_object)
    require(isinstance(payload, dict), "invalid response")
    street, transit = payload.get("street_durations"), payload.get("transit_durations")
    n = len(req["destinations"])
    require(isinstance(street, list) and isinstance(transit, list)
            and len(street) == len(transit) == n, "response cardinality mismatch")
    results = []
    for target, direct, options in zip(req["destinations"], street, transit):
        require(isinstance(direct, dict) and isinstance(options, list), "invalid response row")
        walking = None if not direct else seconds(direct.get("duration"))
        valid = []
        for option in options:
            require(isinstance(option, dict), "invalid transit alternative")
            transfers = option.get("transfers")
            require(type(transfers) is int and transfers >= 0, "invalid transfers")
            valid.append({"duration_seconds": seconds(option.get("duration")), "transfers": transfers})
        results.append({"destination_id": target["id"], "walking_seconds": walking,
                        "transit_options": valid,
                        "status": "transit_returned" if valid else
                                  "walking_only" if walking is not None else "no_result"})
    return {"request_id": req["request_id"], "capture_sha256": hashlib.sha256(raw).hexdigest(),
            "identity_basis": "recorded_request_url_order_not_echoed" if metadata else
                              "caller_associated_capture_order_not_echoed",
            "capture_metadata": metadata,
            "duration_semantics": "router_aggregate_unconfirmed", "results": results}


def load_captures(folder, *, errors=None):
    """Read each file independently for audit; strict by default for other callers."""
    captures, metadata = {}, {}
    require(folder.is_dir() and not folder.is_symlink(), "unsafe capture directory")
    for file in sorted(folder.glob("*.json")):
        is_meta = file.name.endswith(".meta.json")
        key = file.name.removesuffix(".meta.json") if is_meta else file.stem
        try:
            require(file.is_file() and not file.is_symlink(), "unsafe capture entry")
            if is_meta:
                metadata[key] = json.loads(file.read_text(encoding="utf-8"),
                                           object_pairs_hook=unique_json_object)
            else:
                captures[key] = file.read_bytes()
        except (OSError, ValueError) as exc:
            if errors is None:
                raise
            errors[key] = f"{'metadata' if is_meta else 'body'} read error: {exc}"
    for key in set(metadata) - set(captures):
        if errors is None:
            raise ValueError("metadata without capture")
        errors.setdefault(key, "metadata without capture")
    return captures, metadata


def summarize(plan, captures, metadata=None, *, load_errors=None):
    """Mapping request_id -> raw bytes; missing capture is not missing service."""
    metadata = {} if metadata is None else metadata
    load_errors = {} if load_errors is None else load_errors
    require(set(metadata) <= set(captures) | set(load_errors), "metadata without capture")
    require(plan.get("experimental_only") is True and all(plan.get(k) is False for k in
            ("admission", "valid_for_2027", "return_verified")), "nonexperimental plan")
    require(plan["parameters"] == query_profile(plan["walk_minutes"]), "invalid query profile")
    reqs = {r["request_id"]: r for r in plan["requests"]}
    require(len(reqs) == len(plan["requests"]), "duplicate request")
    require(set(captures) | set(load_errors) <= set(reqs), "capture for unknown request")
    # Protect against stale or accidentally edited plans, even without captures.
    instant(plan["query_time"])
    pairs = {(r["base_id"], r["destination_id"]): r for r in plan["pairs"]}
    require(len(pairs) == len(plan["pairs"]) == plan["base_count"] * plan["destination_count"],
            "incomplete pair matrix")
    bases = {b for b, _ in pairs}
    destinations = {d for _, d in pairs}
    require(len(bases) == plan["base_count"] and len(destinations) == plan["destination_count"]
            and set(pairs) == {(b, d) for b in bases for d in destinations}, "nonrectangular matrix")
    for (base, dest), row in pairs.items():
        local = identity(base) == identity(dest)
        origin, target = row["origin"], row["destination"]
        missing = origin is None or target is None or origin.get("precision") == "site"
        expected_status = "local" if local else "missing_coordinate" if missing else "awaiting_capture"
        require(row["status"] == expected_status, "incorrect planned pair status")
    expected = {}
    for key, req in reqs.items():
        validate_request(req)
        require(req["scope"] == "centre_to_destination"
                and req["query_time"] == plan["query_time"]
                and req["parameters"] == plan["parameters"], "mixed query methodology")
        for target in req["destinations"]:
            pair = (req["base_id"], target["id"])
            require(pair in pairs and pair not in expected, "unknown or duplicated request pair")
            row = pairs[pair]
            require(row.get("request_id") == key and row["status"] == "awaiting_capture"
                    and row["origin"] == req["origin"]
                    and {**row["destination"], "id": target["id"]} == target, "request/pair mismatch")
            expected[pair] = key
    require(set(expected) == {pair for pair, row in pairs.items()
                              if row["status"] == "awaiting_capture"}, "unassigned pair")
    require(all((row.get("request_id") is None and row["status"] in {"local", "missing_coordinate"})
                or pair in expected for pair, row in pairs.items()), "unexpected pair state")
    observed, failures = {}, dict(load_errors)
    for key, raw in captures.items():
        if key in failures:
            continue
        try:
            require(key in metadata and metadata[key] is not None, "missing capture metadata")
            observed[key] = inspect_batch(reqs[key], raw, metadata[key])
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
            failures[key] = str(exc)
    hashes = {}
    for key, capture in observed.items():
        hashes.setdefault(capture["capture_sha256"], []).append(key)
    duplicate_hashes = {h: sorted(keys) for h, keys in hashes.items() if len(keys) > 1}
    rows = []
    for original in plan["pairs"]:
        row = dict(original)
        key = row.get("request_id")
        if key in failures:
            row.update(status="invalid_capture", error=failures[key])
        elif key in observed:
            capture = observed[key]
            found = next(r for r in capture["results"] if r["destination_id"] == row["destination_id"])
            row.update(found, capture_sha256=capture["capture_sha256"],
                       identity_basis=capture["identity_basis"], duration_semantics=capture["duration_semantics"],
                       capture_metadata=capture["capture_metadata"],
                       duplicate_capture_review=capture["capture_sha256"] in duplicate_hashes)
        rows.append(row)
    return attach_quality({**plan, "pairs": rows, "counts": dict(Counter(r["status"] for r in rows)),
            "request_count": len(reqs), "captured_requests": len(captures),
            "valid_captures": len(observed), "invalid_captures": failures,
            "duplicate_capture_hashes_review": duplicate_hashes})


def comparable_parameters(batch_params, detail_params):
    # Only explicit common parameters, with endpoint-specific direct mode spelling.
    if not isinstance(detail_params, dict):
        return False
    detail = dict(detail_params)
    if "directMode" in detail or "directModes" not in detail:
        return False
    detail["directMode"] = detail.pop("directModes")
    if set(batch_params) != set(PARAMETERS) or set(detail) != set(PARAMETERS):
        return False
    for key in ("transitModes", "preTransitModes", "postTransitModes"):
        if set(batch_params[key].split(",")) != set(detail[key].split(",")):
            return False
    return all(batch_params[k] == detail[k] for k in PARAMETERS
               if k not in {"transitModes", "preTransitModes", "postTransitModes"})


def compare_control(req, batch, destination_id, report):
    """Exploratory matched comparison; no claim of exact service or proven semantics."""
    require(batch["request_id"] == req["request_id"], "different batch")
    target = next(d for d in req["destinations"] if d["id"] == destination_id)
    require(req["base_id"] == report["base_id"] and destination_id == report["destination_id"]
            and same_point(req["origin"], report["origin"]) and same_point(target, report["destination"])
            and req["scope"] == report["scope"]
            and instant(req["query_time"]) == instant(report["query_time"])
            and batch.get("capture_metadata") is not None
            and report.get("capture_metadata") is not None
            and comparable_parameters(req["parameters"], report.get("query_parameters")),
            "incomparable control: missing recorded or equivalent parameters")
    options = next(r for r in batch["results"] if r["destination_id"] == destination_id)["transit_options"]
    detailed = [r for r in report["itineraries"] if r["in_window"]]
    # Every aggregate alternative gets an explicit exploratory comparison.
    # Missing correspondence is not a proof of invalidity: the search horizons differ.
    alternatives = []
    for i, option in enumerate(options):
        candidates = [{"detail_index": r.get("index", j),
                       "difference_seconds": option["duration_seconds"] - r["arrival_from_query_seconds"],
                       "transfers_match": option["transfers"] == r["transfers"]}
                      for j, r in enumerate(detailed)]
        matches = [c for c in candidates if abs(c["difference_seconds"]) <= 300
                   and c["transfers_match"]]
        alternatives.append({"batch_index": i, **option,
                             "status": "within_5min_exploratory" if matches else
                                       "no_correspondence_in_window" if candidates else "no_eligible_detail",
                             "matches": matches,
                             "closest": min(candidates, key=lambda c: (
                                 abs(c["difference_seconds"]), not c["transfers_match"],
                                 c["detail_index"])) if candidates else None})
    common = {"alternative_comparisons": alternatives,
              "alternatives_with_correspondence": sum(bool(a["matches"]) for a in alternatives),
              "alternatives_without_correspondence": sum(not a["matches"] for a in alternatives),
              "detail_window_minutes": report.get("window_minutes"),
              "window_equivalence_confirmed": False,
              "itinerary_identity_confirmed": False,
              "duration_semantics_confirmed": False,
              "detailed_capture_sha256": report["capture_sha256"]}
    if not options or not detailed:
        status = ("detail_transit_batch_empty" if not options and detailed else
                  "batch_transit_detail_empty" if options and report.get("returned_count") == 0 else
                  "no_matched_result")
        return {**common, "status": status}
    best = min(options, key=lambda r: (r["duration_seconds"], r["transfers"]))
    control = min(detailed, key=lambda r: (r["arrival_from_query_seconds"], r["transfers"]))
    delta = best["duration_seconds"] - control["arrival_from_query_seconds"]
    duration_agrees = abs(delta) <= 300
    transfers_agree = best["transfers"] == control["transfers"]
    return {**common, "status": "within_5min_exploratory" if duration_agrees and transfers_agree
                      else "review_difference",
            "duration_within_5min": duration_agrees, "transfers_match": transfers_agree,
            "aggregate_seconds": best["duration_seconds"],
            "detailed_arrival_from_query_seconds": control["arrival_from_query_seconds"],
            "detailed_elapsed_seconds": control["elapsed_seconds"], "difference_seconds": delta,
            "aggregate_transfers": best["transfers"], "detailed_transfers": control["transfers"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--query-time", required=True)
    prep.add_argument("--batch-size", type=int, default=3)
    prep.add_argument("--full", action="store_true")
    prep.add_argument("--walk-minutes", type=int, choices=(15,30,45), default=15)
    prep.add_argument("--output", type=Path, required=True)
    summary = sub.add_parser("summarize")
    summary.add_argument("--plan", type=Path, required=True)
    summary.add_argument("--captures", type=Path, required=True)
    summary.add_argument("--output", type=Path, required=True)
    control = sub.add_parser("compare", help="compare one batch capture to a detailed pilot report")
    control.add_argument("--plan", type=Path, required=True)
    control.add_argument("--request-id", required=True)
    control.add_argument("--destination-id", required=True)
    control.add_argument("--capture", type=Path, required=True)
    control.add_argument("--detail", type=Path, required=True)
    control.add_argument("--metadata", type=Path, required=True)
    control.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "prepare":
        result = prepare_catalog(args.query_time, args.batch_size, args.full, args.walk_minutes)
        result["request_urls"] = {r["request_id"]: request_url(r) for r in result["requests"]}
    elif args.action == "compare":
        req = next((r for r in read(args.plan)["requests"] if r["request_id"] == args.request_id), None)
        require(req is not None, "unknown request")
        require(any(d["id"] == args.destination_id for d in req["destinations"]), "unknown destination")
        result = compare_control(req, inspect_batch(req, args.capture.read_bytes(), read(args.metadata)),
                                 args.destination_id, read(args.detail))
    else:
        plan = read(args.plan)
        require(args.captures.is_dir(), "capture directory missing")
        errors = {}
        captures, metadata = load_captures(args.captures, errors=errors)
        result = summarize(plan, captures, metadata, load_errors=errors)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                           encoding="utf-8")


if __name__ == "__main__":
    main()
