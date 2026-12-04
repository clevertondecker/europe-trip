"""Shared historical-pair input for the authoritative rail display projection."""
from __future__ import annotations


def pair_projection_row(base_id: str, destination_id: str, evidence: dict) -> dict:
    """Preserve the exact directed pair and distinguish sourced divergence.

    This does not choose a source: evidence_query_model already resolved
    historical precedence; rail_reference_projection_model applies overlays.
    """
    times = {r.get("minimum_oneway_min") for r in evidence["observations"]
             if type(r.get("minimum_oneway_min")) is int
             and r["minimum_oneway_min"] > 0}
    dated = {r.get("evidence_date") for r in evidence["observations"]
             if r.get("evidence_date")}
    services = {r.get("observation_type") for r in evidence["observations"]
                if r.get("observation_type")}
    return {
        "base_id": base_id,
        "destination_id": destination_id,
        "evidence_status": evidence["status"],
        "minimum_oneway_min": evidence["minimum_oneway_min"],
        "source_url": evidence["source_url"],
        "source_date": evidence.get("source_date"),
        "source_dataset": evidence.get("source_dataset"),
        "observations": evidence["observations"],
        "divergent_sources": len(times) > 1,  # legacy flag: variation, not contradiction
        "variation_status": ("multiple_dates" if len(times) > 1 and len(dated) > 1
                             else "different_observation_types" if len(times) > 1 and len(services) > 1
                             else "conditions_unresolved" if len(times) > 1 else "not_observed"),
        "contradiction_confirmed": False,
    }


def selected_duration(cell: dict, row: dict) -> dict | None:
    """Describe the observation already selected by the live projection.

    This is presentation/provenance, not another selection or eligibility
    policy. A disputed duration may be displayed but cannot be qualified.
    """
    from rec10_recommendation_policy import select_integral_option, usable_time
    category = cell["category"]
    if category == "local":
        return None
    if category == "no_time":
        integral = select_integral_option(cell)
        if integral is None:
            return None
        kind, option = integral
        # REC10's integral bucket is a comparison category, not a
        # transportation mode. The village review is independent of
        # the parent corridor's separate, unsynchronised segments.
        mode = option.get("mode")
        if kind == "rec06_nonrail" and option.get("kind") == "official_bus_timetable":
            mode = "bus"
        if mode not in {"rail", "bus", "rail_bus", "multimodal"}:
            mode = "unknown"
        return {
            "reference_type": "integral", "mode": mode, "minutes": option["duration_min"],
            "source_url": option["source_url"],
            "checked_at": option.get("checked_at") or option.get("source_checked_at"),
            "service_date": option.get("service_date"),
            "duration_kind": option["duration_kind"],
            "source_kind": option.get("kind") or option.get("source_kind"),
            "origin_station": option.get("origin_station"),
            "destination_station": option.get("destination_station"),
            "scope": "integral_option_not_rail_minimum",
            "comparability": "not_comparable_as_rail_minimum",
            "qualified": True, "provenance": kind,
        }
    minutes = cell.get("display_min")
    if category not in ("historical", "reference_only") or type(minutes) is not int or minutes <= 0:
        return None
    historical = cell.get("display_basis") == "legacy_historical"
    if historical:
        # ROUTES7 may include rechecked metadata belonging to a different
        # observation. Only use the historically selected row's own fields.
        candidates = [o for o in row.get("observations", ())
                      if o.get("minimum_oneway_min") == minutes
                      and o.get("source_url") == row.get("source_url")
                      and o.get("evidence_date") == row.get("source_date")
                      and o.get("source_dataset") == row.get("source_dataset")]
        observation = candidates[0] if len(candidates) == 1 else {}
        source = row.get("source_url")
        date = row.get("source_date")
        origin = observation.get("origin_station")
        destination = observation.get("destination_station")
        service = observation.get("service_date")
        source_kind = observation.get("observation_type")
        semantics = source_kind or "historical_minimum"
        scope = "historical_station_to_station"
    else:
        source = cell.get("source_url")
        date = cell.get("gap_checked_at") or cell.get("checked_at")
        origin = cell.get("published_origin_station")
        destination = cell.get("published_arrival_station") or cell.get("arrival_station")
        basis = cell.get("display_basis")
        # Some additive overlays retain ROUTES7 metadata for the source
        # panel. Never borrow the old snapshot's fastest_provenance for a
        # newly selected minimum or sample.
        if basis == "rec06_rail_reference":
            extra = cell["rec06_reference"]
            service = extra.get("service_date")
            semantics = extra.get("duration_kind")
            source_kind = extra.get("kind")
        elif basis == "gap_reference":
            service = cell.get("gap_service_date")
            semantics = cell.get("gap_evidence_type")
            source_kind = semantics
        elif basis == "indicative_published_city_minimum":
            service = None
            semantics = cell.get("fastest_provenance")
            source_kind = cell.get("source_kind")
        else:
            service = None
            source_kind = cell.get("source_kind")
            semantics = source_kind or basis
        scope = cell.get("station_comparability", "unknown")
    return {
        "reference_type": "rail_time", "mode": "rail", "minutes": minutes, "source_url": source,
        "checked_at": date, "service_date": service, "duration_kind": semantics,
        "source_kind": source_kind,
        "origin_station": origin, "destination_station": destination,
        "scope": scope, "comparability": cell.get("comparability", "unknown"),
        "qualified": usable_time(cell),
        "provenance": row.get("source_dataset") if historical else cell.get("display_basis"),
    }
