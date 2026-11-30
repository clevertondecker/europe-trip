"""REC11B: shadow evidence classification; no eligibility or ranking change.

Consumes already validated projected cells and the canonical REC10 qualification.
Never interprets a URL domain as proof or an attached record as the selected source.
"""
from datetime import time
from evidence_validation import is_https_url, parse_iso_date
from rec06_base_research_model import source_crosscheck_pending
from rec10_recommendation_policy import _integral_option

LEVELS = ("A", "B", "C", "D", "local")

def selected_provenance(cell, q, d):
    """Source actually used by REC10; an attachment is not a selection."""
    if d in q["local_ids"]:
        return {"family":"local","source_url":None,"minutes":None,"crosscheck":"not_applicable"}
    if d in q["rail_ids"]:
        row = cell.get("rec06_reference") or {}
        rec06 = cell.get("display_basis") == "rec06_rail_reference"
        return {"family":"rec06_rail" if rec06 else "other_rail_projection",
                "source_url":cell.get("source_url"),"minutes":cell["display_min"],
                "crosscheck":(row.get("source_crosscheck") or {}).get("status","absent") if rec06 else "not_in_rec06_contract",
                "kind":row.get("kind") if rec06 else cell.get("source_kind"),
                "duration_kind":row.get("duration_kind") if rec06 else cell.get("fastest_provenance")}
    if d not in q["integral_other_minutes"]:
        return None
    minutes = q["integral_other_minutes"][d]
    if _integral_option(cell) != minutes:
        raise ValueError("nonrail selection mismatch")
    # Use the canonical selector, suppressing only its village fallback.
    # Equal durations do not imply equal sources.
    if _integral_option({**cell,"village_connection":None}) is not None:
        row = cell["rec06_reference"]
        family = "rec06_nonrail"
        crosscheck = (row.get("source_crosscheck") or {}).get("status","absent")
    else:
        row = cell["village_connection"]["full_journey_review"]
        family = "village_integral"
        crosscheck = "not_in_rec06_contract"
    if row["duration_min"] != minutes or not row["source_url"]:
        raise ValueError("selected integral source mismatch")
    return {"family":family,"source_url":row["source_url"],"minutes":minutes,
            "crosscheck":crosscheck,"kind":row.get("kind"),"duration_kind":row.get("duration_kind")}



def diagnostic_flags(cell, q, d, selected):
    """Shared REC11A diagnostics; flags are descriptive, never new eligibility rules."""
    extra = cell.get("rec06_reference") or {}
    review = cell.get("data26c_quality_review") or {}
    village = cell.get("village_connection") or {}
    selected_nonrail = q["integral_other_minutes"].get(d)
    reasons = []
    if cell.get("status") == "crosscheck_pending":
        reasons.append("selected_crosscheck_pending")
    if cell.get("status") == "unreproduced_snapshot":
        reasons.append("unreproduced_snapshot")
    if cell.get("status") == "modality_inconclusive" or review.get("modality_status") == "inconclusive":
        reasons.append("modality_inconclusive")
    if cell.get("legacy_divergent_sources") and cell.get("legacy_variation_reconciled") is not True:
        reasons.append("unreconciled_legacy_variation")
    if cell.get("conflict_with_legacy"):
        reasons.append("conflict_with_legacy")
    if review.get("selected_summary_reproduced") is False:
        reasons.append("summary_not_reproduced")
    if extra.get("mode") == "noncomparable":
        reasons.append("noncomparable_rec06_attached")
    if source_crosscheck_pending(extra):
        reasons.append("rec06_attached_crosscheck_pending")
    if village.get("segments") and selected_nonrail is None:
        reasons.append("village_segments_without_usable_integral_option")
    if cell.get("category") != "no_time" and extra.get("mode") == "multimodal":
        reasons.append("multimodal_attached_to_timed_or_local_cell")
        if d in q.get("disputed_ids", ()) and _integral_option({**cell,"category":"no_time"}) is not None:
            reasons.append("integral_alternative_masked_by_disputed_rail")
    if d in q.get("nonrail_pending_assessment_ids", ()):
        reasons.append("nonrail_pending_assessment")
    if selected is None and not reasons:
        reasons.append("no_qualified_reference_identified")
    return reasons


def _dimensions(cell, selected):
    if selected is None:
        return {"provenance": "unselected", "integrity": "unestablished",
                "temporality": "unestablished"}
    family, kind = selected["family"], selected.get("kind")
    if family == "local":
        return {"provenance": "local", "integrity": "local_identity",
                "temporality": "not_applicable"}
    if cell.get("display_basis") == "legacy_historical" and family == "other_rail_projection":
        provenance = "historical"
    elif kind in ("official_dated_rail", "official_dated_rail_service",
                  "official_bus_timetable", "official_operator_minimum",
                  "official_operator", "official_route_minimum"):
        provenance = "official"
    elif kind in ("secondary_rail_summary", "secondary_complete_option",
                  "secondary_route_minimum", "secondary_station_top_routes", "secondary_sample"):
        provenance = "secondary"
    else:
        provenance = "unspecified"
    row = (cell.get("rec06_reference") or {}) if family in ("rec06_rail", "rec06_nonrail") else {}
    # A dated minimum is a reference, not a dated service identity.
    temporal = ("dated_reference" if row.get("service_date") else
                "historical" if provenance == "historical" else "undated_reference")
    integrity = ("published_complete_option" if family in ("rec06_nonrail", "village_integral")
                 else "published_or_historical_summary")
    return {"provenance": provenance, "integrity": integrity, "temporality": temporal}


def _official_direct_sample(row, selected):
    """Validate explicit dated direct service metadata, independently of corroboration.

    The REC06 schema remains the source contract. A service ID must be present
    on the official sample or its selected exact observation, never inferred
    from a secondary source, a route minimum, notes or a URL. Multi-leg
    journeys require the REC11D contract, not this direct-service adapter.
    """
    kind = row.get("kind")
    if (kind, row.get("mode")) not in (("official_dated_rail_service", "rail"),
                                       ("official_bus_timetable", "multimodal")):
        return None
    if row.get("duration_kind") != "service_duration" or row.get("capture_origin") == "cache":
        return None
    sample = row.get("service_sample") or {}
    review = row.get("source_crosscheck") or {}
    observations = review.get("observations") or []
    observation = observations[0] if observations else {}
    service_id = sample.get("service_id")
    if (review.get("agreement_kind") == "exact_dated_service"
            and observation.get("duration_kind") == "dated_service"):
        observed_id = observation.get("service_id")
        if service_id is not None and service_id != observed_id:
            return None
        service_id = observed_id
    try:
        service_date = parse_iso_date(row.get("service_date"))
        if parse_iso_date(sample.get("date")) != service_date:
            return None
        start, end = (time.fromisoformat(sample[k]) for k in ("departure_local", "arrival_local"))
        elapsed = (end.hour * 60 + end.minute - start.hour * 60 - start.minute) % 1440
    except (ValueError, TypeError, KeyError):
        return None
    if (not isinstance(service_id, str) or not service_id.strip()
            or type(sample.get("transfers")) is not int or sample["transfers"] != 0
            or type(sample.get("duration_min")) is not int
            or elapsed <= 0 or elapsed != sample["duration_min"]
            or elapsed != row.get("duration_min") or elapsed != selected["minutes"]
            or row.get("source_url") != selected["source_url"]
            or not all(isinstance(row.get(k), str) and row[k].strip()
                       for k in ("origin_station", "destination_station"))
            or row["origin_station"] == row["destination_station"]):
        return None
    return {"date": service_date.isoformat(), "origin_station": row["origin_station"],
            "destination_station": row["destination_station"],
            "departure_local": sample["departure_local"], "arrival_local": sample["arrival_local"],
            "service_id": service_id, "mode": "rail" if row["kind"] == "official_dated_rail_service" else "bus"}


def classify_evidence(cell, qualification, destination_id):
    """Classify the selected reference without changing REC10 eligibility.

    A/B require a demonstrated dated official service; independent corroboration
    is required only for A. Their scope is the declared endpoints, not access to attractions.
    C is a legacy/reference tier: completeness may be only a published summary.
    D is insufficient for this classification, not a new REC10 veto.
    """
    selected = selected_provenance(cell, qualification, destination_id)
    result = {
        "level": "D", "selected": selected, "scope": "unverified",
        "crosscheck_relation": "not_applicable", "agreement_kind": None,
        "dated_service": None,
        "dimensions": _dimensions(cell, selected),
        "legacy_outcome": next((k for k, ids in qualification.get("practical_bands", {}).items()
                                if destination_id in ids), None),
        "diagnostic_flags": diagnostic_flags(cell, qualification, destination_id, selected),
        "projected_status": cell.get("status"),
        "limitations": ["no_selected_reference"],
        "operationally_confirmed": False,
        "return_verified": False, "valid_for_2027": False,
    }
    if selected is None:
        outcome = result["legacy_outcome"]
        result["limitations"] = [outcome] if outcome in ("disputed", "inconclusive", "partial", "unknown") else ["no_selected_reference"]
        result["dimensions"]["integrity"] = "partial" if outcome == "partial" else "unestablished"
        return result
    family = selected["family"]
    if family == "local":
        return {**result, "level": "local", "scope": "same_city",
                "limitations": ["local_access_not_verified"]}
    if (not is_https_url(selected.get("source_url"))
            or type(selected.get("minutes")) is not int or selected["minutes"] <= 0):
        return {**result, "limitations": ["invalid_selected_provenance"]}
    row = (cell.get("rec06_reference") or {}) if family in ("rec06_rail", "rec06_nonrail") else {}
    review = row.get("source_crosscheck") or {}
    status = selected["crosscheck"]
    relation = ("not_recorded" if status == "absent" else
                "outside_rec06_contract" if status == "not_in_rec06_contract" else
                "pending" if status == "pending" else
                "unspecified")
    if status == "corroborated":
        relation = {
            "same_duration_shared_operator_feed": "shared_operator_feed",
            "same_duration_independent_source": "independent",
        }.get(review.get("concordance"), "unspecified")
    agreement = review.get("agreement_kind") if status == "corroborated" else None
    result.update(crosscheck_relation=relation, agreement_kind=agreement)
    if status == "pending":
        return {**result, "limitations": ["selected_crosscheck_pending"]}
    limitations = ["outbound_only", "not_confirmed_for_2027",
                   "frequency_and_fare_not_confirmed", "attraction_access_not_confirmed"]
    if family in ("rec06_rail", "rec06_nonrail"):
        # Validate declared corroboration for all selected REC06 records.
        from rec06_base_research_model import _validate_source_crosscheck, _validate_legacy_reconciliation
        try:
            _validate_source_crosscheck(row)
            if row.get("kind") == "official_dated_rail_service":
                _validate_legacy_reconciliation(row)
        except (ValueError, TypeError, KeyError, IndexError, AttributeError):
            return {**result, "limitations": ["invalid_source_contract"]}
        if selected["minutes"] != row.get("duration_min") or selected["source_url"] != row.get("source_url"):
            return {**result, "limitations": ["selected_reference_mismatch"]}
        sample = _official_direct_sample(row, selected)
        if sample is not None:
            independent_exact = relation == "independent" and agreement == "exact_dated_service"
            return {**result, "level": "A" if independent_exact else "B",
                    "scope": "dated_direct_service_declared_endpoints",
                    "dated_service": sample,
                    "dimensions": {**result["dimensions"], "integrity": "verified_direct_service",
                                   "temporality": "dated_service"},
                    "limitations": limitations + ["sample_not_general_minimum"]}
    # Keep already selected legacy references visible, without claiming a
    # complete dated service or independent confirmation.
    scope = ("published_complete_option" if family in ("rec06_nonrail", "village_integral")
             else "published_or_historical_rail_reference")
    return {**result, "level": "C", "scope": scope,
            "limitations": limitations + ["exact_dated_service_not_established"]}


def evidence_purposes(item):
    """Admission by purpose, not a new score or cross-base comparison.

    Strict rail input is an exact dated rail service sample only. It is not
    a published minimum; a consumer must still establish equivalent dates,
    endpoints and metrics before comparing samples. No current contract
    establishes strict comparable minima or operational confirmation.
    """
    level = item["level"]
    selected = item["selected"] or {}
    family = selected.get("family")
    indicative = level in ("A", "B", "C", "local")
    strict = (level in ("A", "B") and family == "rec06_rail"
              and item["scope"] == "dated_direct_service_declared_endpoints"
              and (item.get("dated_service") or {}).get("mode") == "rail")
    return {
        "indicative_planning": {
            "eligible": indicative,
            "reason": ("local_access_pending" if level == "local" else
                       "selected_reference_with_limitations" if indicative else
                       "insufficient_evidence"),
        },
        "rail_service_sample": {
            "eligible": strict,
            "metric": "dated_service_duration" if strict else None,
            "reason": ("exact_dated_service_input_only" if strict else
                       "not_rail" if family in ("local", "rec06_nonrail", "village_integral") else
                       "equivalent_dated_rail_service_not_established"),
            "cross_base_comparability_confirmed": False,
            "eligible_as_published_minimum": False,
        },
        "strict_rail_comparison": {
            "eligible": False,
            "reason": "pairwise_equivalence_not_established",
            "cross_base_comparability_confirmed": False,
            "eligible_as_published_minimum": False,
        },
        "operational_confirmation": {
            "eligible": False,
            "reason": "travel_date_return_and_operation_not_verified",
        },
    }


def candidate_evidence_quality(candidate):
    """Additive REC11B/C metadata over the canonical REC10 selection.

    No calls to qualify, no alternative selection, no modification of cells.
    Purpose counts use the full confirmed scope, including local and missing.
    """
    q = candidate["qualification"]
    by_destination = {}
    for d, cell in sorted(candidate["evidence"].items()):
        item = classify_evidence(cell, q, d)
        by_destination[d] = {**item, "purposes": evidence_purposes(item)}
    purposes = ("indicative_planning", "rail_service_sample", "strict_rail_comparison",
                "operational_confirmation")
    return {
        "by_destination": by_destination,
        "level_counts": {level: sum(item["level"] == level
                                   for item in by_destination.values()) for level in LEVELS},
        "purpose_coverage": {purpose: {
            "eligible_ids": [d for d, item in by_destination.items()
                             if item["purposes"][purpose]["eligible"]],
            "numerator": sum(item["purposes"][purpose]["eligible"]
                             for item in by_destination.values()),
            "denominator": len(by_destination),
        } for purpose in purposes},
        "legacy_eligibility_changed": False,
        "global_ranking": False,
    }
