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
                "limitations": limitations + ["sample_not_general_minimum"]}
    # Keep already selected legacy references visible, without claiming a
    # complete dated service or independent confirmation.
    scope = ("published_complete_option" if family in ("rec06_nonrail", "village_integral")
             else "published_or_historical_rail_reference")
    return {**result, "level": "C", "scope": scope,
            "limitations": limitations + ["exact_dated_service_not_established"]}
