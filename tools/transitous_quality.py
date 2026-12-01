"""DATA43A: descriptive offline quality checks, never transport admission."""
import math
from collections import Counter

from tools.transitous_pilot import point

# Review thresholds, not proof of impossibility or service availability.
MAX_SURFACE_SPEED_KMH = 350
MAX_WALK_SPEED_KMH = 8
LONG_DURATION_SECONDS = 24 * 3600
MANY_TRANSFERS = 5


def distance_km(origin, destination):
    a, b = map(math.radians, point(origin))
    c, d = map(math.radians, point(destination))
    h = math.sin((c-a)/2)**2 + math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
    return 6371.0088 * 2 * math.asin(math.sqrt(min(1, max(0, h))))


def speed(distance, seconds):
    return round(distance * 3600 / seconds, 2) if seconds else None


def diagnose_pair(row, parameters):
    status = row["status"]
    result = {"status": status, "flags": [], "distance_km": None, "alternatives": [],
              "walking": None, "metadata_checked": False, "control_status": "not_checked",
              "independently_confirmed": False, "admission": False}
    if status not in {"transit_returned", "walking_only", "no_result"}:
        return result
    distance = distance_km(row["origin"], row["destination"])
    result["distance_km"] = round(distance, 3)
    result["metadata_checked"] = row.get("capture_metadata") is not None
    flags = result["flags"]
    if not result["metadata_checked"]:
        flags.append("missing_capture_metadata")
    if row.get("duplicate_capture_review"):
        flags.append("identical_capture_other_request")
    if distance < 0.001:
        flags.append("coincident_nonlocal_coordinates")
    options = row["transit_options"]
    counts = Counter((o["duration_seconds"], o["transfers"]) for o in options)
    for i, option in enumerate(options):
        duration, transfers = option["duration_seconds"], option["transfers"]
        lower_speed = speed(distance, duration)
        issues = []
        if duration == 0:
            issues.append("zero_transit_duration")
        if duration and distance * 3600 / duration > MAX_SURFACE_SPEED_KMH:
            issues.append("high_surface_speed_lower_bound")
        if duration > LONG_DURATION_SECONDS:
            issues.append("long_aggregate_duration")
        if transfers >= MANY_TRANSFERS:
            issues.append("many_transfers")
        if counts[(duration, transfers)] > 1:
            issues.append("duplicate_alternative")
        if any(other["duration_seconds"] <= duration and other["transfers"] <= transfers
               and (other["duration_seconds"] < duration or other["transfers"] < transfers)
               for other in options):
            issues.append("dominated_alternative")
        result["alternatives"].append({"index": i, **option, "speed_lower_bound_kmh": lower_speed,
                                       "flags": issues})
        flags.extend(issues)
    walking = row["walking_seconds"]
    if walking is not None:
        issues = []
        if walking == 0 and distance >= 0.001:
            issues.append("zero_walk_duration_noncoincident")
        if walking and distance * 3600 / walking > MAX_WALK_SPEED_KMH:
            issues.append("high_walk_speed_lower_bound")
        if "maxDirectTime" in parameters and walking > int(parameters["maxDirectTime"]):
            issues.append("walk_exceeds_requested_direct_limit")
        result["walking"] = {"duration_seconds": walking, "speed_lower_bound_kmh": speed(distance, walking),
                             "flags": issues}
        flags.extend(issues)
    result["flags"] = sorted(set(flags))
    result["coordinate_review_required"] = not all(
        p.get("routing_point_verified") is True for p in (row["origin"], row["destination"]))
    # A result can be structurally valid without being logistically confirmed.
    result["status"] = ("review_required" if flags else
                        "plausible_unconfirmed" if options else "inconclusive")
    return result


def quality_summary(rows):
    counts = Counter(r["quality"]["status"] for r in rows)
    flags = Counter(f for r in rows for f in r["quality"]["flags"])
    returned = [r for r in rows if r["status"] in {"transit_returned", "walking_only", "no_result"}]
    control_counts = Counter(r["quality"]["control_status"] for r in rows)
    comparisons = [r["control"]["comparison"] for r in rows
                   if "comparison" in r.get("control", {})]
    invalid = sum(r["status"] == "invalid_capture" for r in rows)
    return {"pair_count": len(rows), "planned_pairs": len(rows), "classified_pairs": len(rows),
            "pairs_with_capture_or_read_error": len(returned) + invalid,
            "structurally_valid_pairs": len(returned), "invalid_capture_pairs": invalid,
            "audited_pairs": len(returned), "returned_pairs_screened": len(returned),
            "control_pairs_attempted": len(rows) - control_counts["not_checked"],
            "control_pairs_compared": len(comparisons),
            "control_pairs_with_correspondence": sum(c["alternatives_with_correspondence"] > 0 for c in comparisons),
            "control_alternatives_with_correspondence": sum(c["alternatives_with_correspondence"] for c in comparisons),
            "control_status_counts": dict(control_counts),
            "alternatives_screened": sum(len(r["quality"]["alternatives"]) for r in rows),
            "status_counts": dict(counts), "flagged_pairs_by_reason": dict(flags),
            "independently_confirmed_pairs": 0, "admitted_pairs": 0,
            "duration_semantics_confirmed": False, "valid_for_2027": False,
            "thresholds": {"surface_speed_kmh": MAX_SURFACE_SPEED_KMH,
                           "walk_speed_kmh": MAX_WALK_SPEED_KMH,
                           "long_duration_seconds": LONG_DURATION_SECONDS,
                           "many_transfers": MANY_TRANSFERS},
            "limitations": ["straight-line speed is a lower bound; modes and actual paths are unknown",
                            "thresholds are review heuristics, not admission rules",
                            "response order is caller-associated, not echoed",
                            "no result does not establish absence of service",
                            "aggregate duration and transfer semantics not confirmed",
                            "no independent operator verification or 2027 schedule"]}


def attach_quality(report):
    for row in report["pairs"]:
        row["quality"] = diagnose_pair(row, report["parameters"])
    report["quality"] = quality_summary(report["pairs"])
    return report
