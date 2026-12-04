#!/usr/bin/env python3
"""LOG01A: offline diagnostic of logistics evidence vs official route consumers.

Read-only. REC10 supplies qualification; no new eligibility, scoring, dates,
prices, source admission, route promotion, or changes to production modules.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from attractions_model import load_attractions, load_base_routes, route_for
from base_research_expanded_model import load_research
from destination_identity import canonical_destination_id
from rail_reference_projection_model import decorate_comparison
from rec06_base_research_model import current_projection_options
from rec10_recommendation_policy import (select_integral_option, time_evidence_disputed,
                                         usable_time)
from trip01_supplemental_discovery import build_exploration_discovery
from trip_plan_model import BASES
from ux503_destination_base_comparison_model import build_destination_matrix
from ux62_supplemental_outings import supplemental_choices


def positive_minutes(value):
    return type(value) is int and value > 0


def audit_pair(base, destination, cell, *, scope, route=None, kind=None):
    """Compare the canonical cell and actual route_for primary field.

    Consumer flags are static input-gate diagnostics, not execution of the
    complete UI, recommendation algorithm, calendar or financial calculation.
    """
    if scope not in {"core", "supplemental", "discovery_only"}:
        raise ValueError("Invalid catalog scope")
    if (scope == "core") != (route is not None):
        raise ValueError("Only core pairs have a route_for contract")
    integral = select_integral_option(cell)
    option = integral[1] if integral else None
    category = cell["category"]
    disputed = time_evidence_disputed(cell)
    if category == "local":
        evidence = "local"
        minutes = None
    elif usable_time(cell) and positive_minutes(cell.get("display_min")):
        evidence = "qualified_rail"
        minutes = cell["display_min"]
    elif integral:
        evidence = "qualified_integral"
        minutes = option["duration_min"]
    elif disputed:
        evidence = "disputed"
        minutes = None
    else:
        evidence = "unresolved"
        minutes = None
    qualified = evidence in {"qualified_rail", "qualified_integral"}
    primary = route.get("train_minutes_one_way") if route else None
    primary_positive = positive_minutes(primary)
    local = route.get("mode") == "local" if route else False
    nested = route.get("planning_reference") is not None if route else False
    if route is None:
        primary_state = "outside_core"
    elif local:
        primary_state = "local"
    elif primary_positive:
        primary_state = "positive_rail"
    else:
        primary_state = "unknown"
    hidden = scope == "core" and qualified and not primary_positive and not local
    mismatched = (scope == "core" and evidence == "qualified_rail"
                  and primary_positive and primary != minutes)
    # A legacy field can contain a time even when the selected live cell is
    # disputed or lacks a qualified time. Flag for review, do not invalidate it.
    legacy_review = (scope == "core" and primary_positive
                     and evidence != "qualified_rail")
    ordinary = kind != "overnight"
    return {
        "base_id": base, "destination_id": destination, "scope": scope,
        "catalog_kind": kind, "evidence": evidence, "category": category,
        "status": cell.get("status"), "comparability": cell.get("comparability"),
        "reference_minutes": minutes,
        "reference_source": option.get("source_url") if option else cell.get("source_url"),
        "reference_basis": ((option.get("checked_at") or option.get("source_checked_at"))
                            if option else (cell.get("gap_checked_at") or cell.get("checked_at"))),
        "primary_state": primary_state, "primary_minutes": primary,
        "primary_source": route.get("source_url") if route else None,
        "primary_basis": route.get("retrieved_at") if route else None,
        "nested_reference_attached": nested,
        "qualified_without_primary_time": hidden,
        "qualified_time_differs_from_primary": mismatched,
        "primary_time_needs_evidence_review": legacy_review,
        "local_identity_mismatch": scope == "core" and (local != (evidence == "local")),
        "consumer_gaps": {
            # Only the documented-time filter / main metric, not all UI views.
            "discovery_documented_time_filter": hidden,
            "guide_primary_duration": hidden,
            "advisor_unknown_route_input": hidden,
            "recommender_verified_time_filter": hidden,
            "recommender_non_overnight_filter": hidden and ordinary,
            "smart_calendar_time_gate": hidden and ordinary,
            "optimizer_time_gate": hidden and ordinary,
        },
        "fare_reference_in_primary": bool(route and route.get("fare_eur_person_oneway") is not None),
        "return_verified_in_primary": bool(route and route.get("weekend_return_verified")),
    }


def summarize(rows):
    counts = Counter(row["evidence"] for row in rows)
    core = [r for r in rows if r["scope"] == "core"]
    outside = [r for r in rows if r["scope"] != "core"]
    qualified = {"qualified_rail", "qualified_integral"}
    return {
        "pairs": len(rows),
        "core_pairs": len(core),
        "supplemental_pairs": sum(r["scope"] == "supplemental" for r in outside),
        "discovery_only_pairs": sum(r["scope"] == "discovery_only" for r in outside),
        "evidence": {k: counts[k] for k in ("local", "qualified_rail",
                                             "qualified_integral", "disputed", "unresolved")},
        "core_qualified_pairs": sum(r["evidence"] in qualified for r in core),
        "core_primary_positive_pairs": sum(r["primary_state"] == "positive_rail" for r in core),
        "core_qualified_without_primary_time": sum(r["qualified_without_primary_time"] for r in core),
        "core_qualified_without_primary_time_with_nested_reference": sum(
            r["qualified_without_primary_time"] and r["nested_reference_attached"] for r in core),
        "core_qualified_time_differs_from_primary": sum(r["qualified_time_differs_from_primary"] for r in core),
        "core_primary_time_needs_evidence_review": sum(r["primary_time_needs_evidence_review"] for r in core),
        "core_local_identity_mismatch": sum(r["local_identity_mismatch"] for r in core),
        "supplemental_qualified_pairs": sum(r["scope"] == "supplemental" and r["evidence"] in qualified for r in outside),
        "discovery_only_qualified_pairs": sum(r["scope"] == "discovery_only" and r["evidence"] in qualified for r in outside),
        "core_primary_fare_pairs": sum(r["fare_reference_in_primary"] for r in core),
        "core_primary_return_verified_pairs": sum(r["return_verified_in_primary"] for r in core),
        # Counts overlap across consumers: never sum them as distinct pairs.
        "consumer_gap_pairs": dict(sorted(Counter(
            name for row in core for name, affected in row["consumer_gaps"].items()
            if affected).items())),
    }


def build_audit():
    catalog, routes = load_attractions(), load_base_routes()
    discovery = build_exploration_discovery(catalog=catalog)
    research = load_research(include_candidates=True)
    bases = sorted(BASES)
    if set(bases) != {row["id"] for row in research["cities"]}:
        raise ValueError("Official base scope differs from current research; review audit")
    core = {canonical_destination_id(row["id"]): row for row in catalog["destinations"]}
    supplemental = {canonical_destination_id(row["id"]) for row in supplemental_choices()}
    # Italy is a separate travel stage. Keep the core and supplemental
    # catalogs explicit; discovery-only is not synonymous with unusable.
    destinations = sorted({row["id"] for row in discovery["destinations"]
                           if row["country"] != "Itália"} | set(core) | supplemental)
    matrix = build_destination_matrix(bases, destinations, discovery=discovery, research=research)
    cells = decorate_comparison(matrix, **current_projection_options())["cells"]
    rows = []
    for base in bases:
        for destination in destinations:
            cell = cells[(base, destination)]
            item = core.get(destination)
            if item:
                # route_for chooses the primary contract as in production.
                # Inject the already resolved cell only for the nested display
                # payload to avoid reloading the same overlays for every pair.
                # This audit never consumes that injected payload as a route.
                route = route_for(routes, base, item["id"],
                                  reference_resolver=lambda b, d: cells[(b, canonical_destination_id(d))])
                scope, kind = "core", item["kind"]
            else:
                route = None
                scope = "supplemental" if destination in supplemental else "discovery_only"
                kind = None
            rows.append(audit_pair(base, destination, cell, scope=scope, route=route, kind=kind))
    grouped = {base: [] for base in bases}
    for row in rows:
        grouped[row["base_id"]].append(row)
    return {"scope": {"bases": bases, "destinations": destinations,
                      "core_destination_ids": sorted(core),
                      "supplemental_destination_ids": sorted(supplemental - set(core)),
                      "excluded_stage": "Itália"},
            "totals": summarize(rows),
            "by_base": {base: summarize(grouped[base]) for base in bases},
            "pairs": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary-only", action="store_true", help="omit pair details")
    args = parser.parse_args()
    report = build_audit()
    if args.summary_only:
        report.pop("pairs")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
