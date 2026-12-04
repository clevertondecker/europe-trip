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
from rail_evidence_unified_model import canonical_place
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


def reference_view(cell, raw=None, *, legacy=False):
    """Diagnostic view of the selected cell; no new source selection."""
    raw = raw or {}
    integral = select_integral_option(cell)
    option = integral[1] if integral else None
    # Match the production resolver's display metadata separately from the
    # provenance of the actual historical duration (ROUTES7 may show a
    # different source next to the legacy minimum).
    display_source = option["source_url"] if option else cell.get("source_url")
    display_basis = ((option.get("checked_at") or option.get("source_checked_at"))
                     if option else (cell.get("gap_checked_at") or cell.get("checked_at")
                                     or raw.get("source_date")))
    historical = not option and cell.get("display_basis") == "legacy_historical"
    source = raw.get("source_url") if historical else display_source
    basis = raw.get("source_date") if historical else display_basis
    # For a nonhistorical observation, a date of an unrelated legacy
    # observation is not provenance of the selected duration.
    if not historical and not option:
        basis = cell.get("gap_checked_at") or cell.get("checked_at")
    live = not legacy and "selected_duration" in cell
    selected = cell.get("selected_duration") if live else None
    if selected is not None:
        source, basis = selected["source_url"], selected["checked_at"]
    rail_selected = (selected is not None and selected["reference_type"] == "rail_time")
    result = {
        "category": cell["category"], "status": cell.get("status"),
        "minutes": (selected["minutes"] if rail_selected else None) if live else cell.get("display_min"),
        "label": cell.get("label"),
        "planning_usable": (rail_selected and selected["qualified"]) if live else usable_time(cell),
        "integral_option": option,
        "comparability": cell.get("comparability", "unknown"),
        "display_source": display_source, "display_basis_date": display_basis,
        "source": source, "basis_date": basis,
        "duration_basis": cell.get("display_basis"),
        "station_comparability": cell.get("station_comparability"),
        "service_date": (selected["service_date"] if selected is not None
                         else option.get("service_date") if option else cell.get("service_date")),
    }
    if live:
        result["selected_duration"] = selected
    return result


def audit_pair(base, destination, cell, *, scope, route=None, kind=None,
               raw=None, comparison_cell=None, legacy=False):
    """Compare the canonical cell and actual route_for primary field.

    Consumer flags are static input-gate diagnostics, not execution of the
    complete UI, recommendation algorithm, calendar or financial calculation.
    """
    if scope not in {"core", "supplemental", "discovery_only"}:
        raise ValueError("Invalid catalog scope")
    if (scope == "core") != (route is not None):
        raise ValueError("Only core pairs have a route_for contract")
    ref = reference_view(cell, raw, legacy=legacy)
    option = ref["integral_option"]
    category = cell["category"]
    disputed = time_evidence_disputed(cell)
    if category == "local":
        evidence = "local"
        minutes = None
    elif "selected_duration" in ref:
        selected = ref["selected_duration"]
        if selected is not None and selected["qualified"]:
            evidence = ("qualified_integral" if selected["reference_type"] == "integral"
                        else "qualified_rail")
            minutes = selected["minutes"]
        else:
            evidence = "disputed" if disputed else "unresolved"
            minutes = None
    elif usable_time(cell) and positive_minutes(cell.get("display_min")):
        evidence = "qualified_rail"
        minutes = cell["display_min"]
    elif option:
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
    ordinary = kind in {"local", "excursion"}
    rail_gap = hidden and evidence == "qualified_rail"
    integral_gap = hidden and evidence == "qualified_integral"
    comparable_primary = scope == "core" and primary_positive and evidence == "qualified_rail"
    source_diff = bool(comparable_primary and route.get("source_url") and ref["source"]
                       and route["source_url"] != ref["source"])
    date_diff = bool(comparable_primary and route.get("retrieved_at") and ref["basis_date"]
                     and route["retrieved_at"] != ref["basis_date"])
    # A difference in scope is a review signal, not a contradiction.
    scope_diff = bool(comparable_primary and route.get("minutes_scope") == "station_to_station"
                      and (ref["comparability"] == "indicative_only_not_station_comparable"
                           or ref["duration_basis"] not in (None, "legacy_historical")))
    comparison_diff = (comparison_cell is not None
                       and reference_view(comparison_cell, raw, legacy=legacy) != ref)
    return {
        "base_id": base, "destination_id": destination, "scope": scope,
        "catalog_kind": kind, "evidence": evidence, "category": category,
        "status": cell.get("status"), "comparability": ref["comparability"],
        "reference_minutes": minutes,
        "reference_source": ref["source"], "reference_basis": ref["basis_date"],
        "reference_display_source": ref["display_source"],
        "reference_display_basis": ref["display_basis_date"],
        "reference_duration_basis": ref["duration_basis"],
        "reference_station_comparability": ref["station_comparability"],
        "reference_service_date": ref["service_date"],
        **({"selected_duration": ref["selected_duration"]} if "selected_duration" in ref else {}),
        "comparison_projection_differs": comparison_diff,
        "primary_state": primary_state, "primary_minutes": primary,
        "primary_source": route.get("source_url") if route else None,
        "primary_basis": route.get("retrieved_at") if route else None,
        "nested_reference_attached": nested,
        "qualified_without_primary_time": hidden,
        "qualified_time_differs_from_primary": mismatched,
        "primary_time_needs_evidence_review": legacy_review,
        "primary_source_differs": source_diff,
        "primary_date_differs": date_diff,
        "primary_scope_needs_review": scope_diff,
        "local_identity_mismatch": scope == "core" and (local != (evidence == "local")),
        "consumer_gaps": {
            # These are missing input fields, not proven UI defects or
            # automatically eligible outings. Rail-only gates are rail-only.
            "discovery_documented_time_filter": rail_gap,
            "guide_primary_duration": rail_gap,
            "advisor_unknown_route_input": rail_gap,
            "recommender_verified_time_filter": rail_gap,
            "smart_calendar_time_gate": rail_gap and ordinary,
            "optimizer_time_gate": rail_gap and ordinary,
            # Integral options need an explicit multimodal path, not a
            # value copied to a train field or a rail eligibility guard.
            "integral_reference_presentation_opportunity": integral_gap,
            "integral_non_overnight_planning_review": integral_gap and ordinary,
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
        "core_primary_source_differs": sum(r["primary_source_differs"] for r in core),
        "core_primary_date_differs": sum(r["primary_date_differs"] for r in core),
        "core_primary_scope_needs_review": sum(r["primary_scope_needs_review"] for r in core),
        "comparison_projection_difference_pairs": sum(r["comparison_projection_differs"] for r in rows),
        "core_qualified_rail_without_primary_time": sum(
            r["qualified_without_primary_time"] and r["evidence"] == "qualified_rail" for r in core),
        "core_qualified_integral_without_primary_time": sum(
            r["qualified_without_primary_time"] and r["evidence"] == "qualified_integral" for r in core),
        "core_local_identity_mismatch": sum(r["local_identity_mismatch"] for r in core),
        "supplemental_qualified_pairs": sum(r["scope"] == "supplemental" and r["evidence"] in qualified for r in outside),
        "discovery_only_qualified_pairs": sum(r["scope"] == "discovery_only" and r["evidence"] in qualified for r in outside),
        "core_primary_fare_pairs": sum(r["fare_reference_in_primary"] for r in core),
        "core_primary_return_verified_pairs": sum(r["return_verified_in_primary"] for r in core),
        # Counts overlap across consumers: never sum them as distinct pairs.
        "consumer_gap_pairs": {
            name: sum(r["consumer_gaps"][name] for r in core)
            for name in sorted({name for r in rows for name in r["consumer_gaps"]})
        },
    }


def build_audit(*, catalog=None, routes=None, legacy_planning_keys=False):
    catalog = load_attractions() if catalog is None else catalog
    routes = load_base_routes() if routes is None else routes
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
    options = current_projection_options()
    comparison_cells = decorate_comparison(matrix, **options)["cells"]
    # Reproduce the pre-LOG01B key behavior when requested; do not erase
    # the four original divergences from the diagnostic baseline.
    inputs = {(r["base_id"], r["destination_id"]): r for r in matrix["rows"]}
    planning_key = lambda b, d: (canonical_place(b),
                                 canonical_place(d) if legacy_planning_keys
                                 else canonical_destination_id(d))
    planning_rows = [{**r, "base_id": planning_key(r["base_id"], r["destination_id"])[0],
                      "destination_id": planning_key(r["base_id"], r["destination_id"])[1]}
                     for r in matrix["rows"]]
    cells = decorate_comparison({"rows": planning_rows}, **options)["cells"]
    rows = []
    for base in bases:
        for destination in destinations:
            cell = cells[planning_key(base, destination)]
            original = inputs[(base, destination)]
            raw = {"source_url": original["source_url"], "source_date": original["source_date"]}
            item = core.get(destination)
            if item:
                # route_for chooses the primary contract as in production.
                # Inject the already resolved cell only for the nested display
                # payload to avoid reloading the same overlays for every pair.
                # This audit never consumes that injected payload as a route.
                route = route_for(routes, base, item["id"],
                                  reference_resolver=lambda b, d: reference_view(
                                      cells[planning_key(b, d)], raw, legacy=legacy_planning_keys))
                scope, kind = "core", item["kind"]
            else:
                route = None
                scope = "supplemental" if destination in supplemental else "discovery_only"
                kind = None
            row = audit_pair(base, destination, cell, scope=scope, route=route, kind=kind,
                             raw=raw, comparison_cell=comparison_cells[(base, destination)],
                             legacy=legacy_planning_keys)
            if row["comparison_projection_differs"]:
                row["comparison_reference"] = reference_view(comparison_cells[(base, destination)], raw,
                                                                    legacy=legacy_planning_keys)
                row["planning_reference"] = reference_view(cell, raw, legacy=legacy_planning_keys)
            rows.append(row)
    grouped = {base: [] for base in bases}
    for row in rows:
        grouped[row["base_id"]].append(row)
    return {"scope": {"bases": bases, "destinations": destinations,
                      "core_destination_ids": sorted(core),
                      "supplemental_destination_ids": sorted(supplemental - set(core)),
                      "excluded_stage": "Itália", "legacy_planning_keys": legacy_planning_keys},
            "totals": summarize(rows),
            "by_base": {base: summarize(grouped[base]) for base in bases},
            "pairs": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary-only", action="store_true", help="omit pair details")
    parser.add_argument("--legacy-planning-keys", action="store_true",
                        help="reproduce pre-LOG01B normalized pair keys")
    args = parser.parse_args()
    report = build_audit(legacy_planning_keys=args.legacy_planning_keys)
    if args.summary_only:
        report.pop("pairs")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
