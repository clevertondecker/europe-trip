"""REC11B: shadow evidence classification; no eligibility or ranking change.

Consumes already validated projected cells and the canonical REC10 qualification.
Never interprets a URL domain as proof or an attached record as the selected source.
"""
from evidence_validation import is_https_url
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


def classify_evidence(cell, qualification, destination_id):
    """Classify the selected reference without changing REC10 eligibility.

    A/B currently require an exact dated direct service in the validated REC06
    contract. Their scope is the declared endpoints, not access to attractions.
    C is a legacy/reference tier: completeness may be only a published summary.
    D is insufficient for this classification, not a new REC10 veto.
    """
    selected = selected_provenance(cell, qualification, destination_id)
    result = {
        "level": "D", "selected": selected, "scope": "unverified",
        "crosscheck_relation": "not_applicable", "agreement_kind": None,
        "dated_service": None,
        "limitations": ["no_selected_reference"],
        "operationally_confirmed": False,
        "return_verified": False, "valid_for_2027": False,
    }
    if selected is None:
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
    exact = (
        family == "rec06_rail"
        and selected.get("kind") == "official_dated_rail_service"
        and status == "corroborated" and agreement == "exact_dated_service"
        and relation in ("independent", "shared_operator_feed")
    )
    if exact:
        # Reuse the canonical REC06 validation; matching URLs or equal minutes
        # do not establish an exact service or independent source.
        from rec06_base_research_model import (
            _validate_source_crosscheck, _validate_legacy_reconciliation,
        )
        try:
            _validate_source_crosscheck(row)
            _validate_legacy_reconciliation(row)
        except (ValueError, TypeError, KeyError, IndexError, AttributeError):
            return {**result, "limitations": ["invalid_exact_service"]}
        if selected["minutes"] != row["duration_min"] or selected["source_url"] != row["source_url"]:
            return {**result, "limitations": ["selected_service_mismatch"]}
        return {**result, "level": "A" if relation == "independent" else "B",
                "scope": "dated_direct_service_declared_endpoints",
                "dated_service": {
                    "date": row["service_date"],
                    "origin_station": row["origin_station"],
                    "destination_station": row["destination_station"],
                    "departure_local": row["service_sample"]["departure_local"],
                    "arrival_local": row["service_sample"]["arrival_local"],
                    "service_id": review["observations"][0]["service_id"],
                },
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
              and item["agreement_kind"] == "exact_dated_service"
              and bool(item.get("dated_service")))
    return {
        "indicative_planning": {
            "eligible": indicative,
            "reason": ("local_access_pending" if level == "local" else
                       "selected_reference_with_limitations" if indicative else
                       "insufficient_evidence"),
        },
        "strict_rail_comparison": {
            "eligible": strict,
            "metric": "dated_service_duration" if strict else None,
            "reason": ("exact_dated_service_input_only" if strict else
                       "not_rail" if family in ("local", "rec06_nonrail", "village_integral") else
                       "equivalent_dated_rail_service_not_established"),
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
    purposes = ("indicative_planning", "strict_rail_comparison",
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
