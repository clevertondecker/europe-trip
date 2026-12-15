"""REC11B: shadow evidence classification; no eligibility or ranking change.

Consumes already validated projected cells and the canonical REC10 qualification.
Never interprets a URL domain as proof or an attached record as the selected source.
"""
from datetime import time
from evidence_validation import is_https_url, parse_iso_date
from rec06_base_research_model import source_crosscheck_pending
from rec10_recommendation_policy import select_integral_option

LEVELS = ("A", "B", "C", "D", "local")

def selected_provenance(cell, q, d):
    """Source actually used by REC10; an attachment is not a selection."""
    if d in q["local_ids"]:
        return {"family":"local","source_url":None,"minutes":None,"crosscheck":"not_applicable"}
    if d in q["rail_ids"]:
        row = cell.get("rec06_reference") or {}
        rec06 = cell.get("display_basis") == "rec06_rail_reference"
        # Live cells explicitly separate the selected duration from
        # supplementary/rechecked source metadata. Historical projections
        # retain their frozen diagnostic contract.
        selected = cell.get("selected_duration")
        if selected is not None and (selected["reference_type"] != "rail_time"
                                     or selected["minutes"] != cell["display_min"]
                                     or not selected["qualified"]):
            raise ValueError("rail selection mismatch")
        return {"family":"rec06_rail" if rec06 else "other_rail_projection",
                "source_url":selected["source_url"] if selected is not None else cell.get("source_url"),
                "minutes":cell["display_min"],
                "crosscheck":(row.get("source_crosscheck") or {}).get("status","absent") if rec06 else "not_in_rec06_contract",
                "kind":(selected["source_kind"] if selected is not None
                        else row.get("kind") if rec06 else cell.get("source_kind")),
                "duration_kind":(selected["duration_kind"] if selected is not None
                                 else row.get("duration_kind") if rec06 else cell.get("fastest_provenance"))}
    if d not in q["integral_other_minutes"]:
        return None
    minutes = q["integral_other_minutes"][d]
    option = select_integral_option(cell)
    if option is None:
        raise ValueError("nonrail selection mismatch")
    family, row = option
    crosscheck = ((row.get("source_crosscheck") or {}).get("status", "absent")
                  if family == "rec06_nonrail" else "not_in_rec06_contract")
    if row["duration_min"] != minutes or not row["source_url"]:
        raise ValueError("selected integral source mismatch")
    selected = cell.get("selected_duration")
    if selected is not None and (selected["reference_type"] != "integral"
                                 or selected["minutes"] != minutes
                                 or selected["source_url"] != row["source_url"]
                                 or not selected["qualified"]):
        raise ValueError("integral selection mismatch")
    return {"family":family,"source_url":row["source_url"],"minutes":minutes,
            "crosscheck":crosscheck,
            "kind":selected["source_kind"] if selected is not None else row.get("kind"),
            "duration_kind":selected["duration_kind"] if selected is not None else row.get("duration_kind")}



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
        if d in q.get("disputed_ids", ()) and select_integral_option({**cell,"category":"no_time"}) is not None:
            reasons.append("integral_alternative_masked_by_disputed_rail")
    if d in q.get("nonrail_pending_assessment_ids", ()):
        reasons.append("nonrail_pending_assessment")
    if selected is None and not reasons:
        reasons.append("no_qualified_reference_identified")
    return reasons


def _same_station(left, right):
    """Only spelling/case/whitespace equivalence, never a city-to-station match."""
    return (isinstance(left, str) and isinstance(right, str)
            and " ".join(left.casefold().split()) == " ".join(right.casefold().split()))


def _matches_service(observation, sample, row, service_id, *, base04b_candidate_scope=False):
    capture = observation.get("capture_origin")
    if capture == "current_gtfs":
        # Reuse the same strict retained-feed contract as REC06, not a
        # new interpretation of a GTFS URL as proof of a dated service.
        from rec06_base_research_model import _validate_direct_gtfs_capture
        try:
            _validate_direct_gtfs_capture(observation, base04b_candidate_scope=base04b_candidate_scope)
        except (ValueError, TypeError, KeyError):
            return False
    elif capture != "current_page" or "gtfs_capture" in observation:
        return False
    return (
        observation.get("endpoint_status") == "named_endpoints"
        and observation.get("duration_kind") == "dated_service"
        and observation.get("mode") == row["mode"]
        and observation.get("service_id") == service_id
        and observation.get("service_date") == sample.get("date")
        and _same_station(observation.get("origin_station"), row["origin_station"])
        and _same_station(observation.get("destination_station"), row["destination_station"])
        and all(observation.get(k) == sample.get(k) for k in
                ("departure_local", "arrival_local", "duration_min", "transfers"))
    )


def _official_direct_sample(row, *, base04b_candidate_scope=False):
    """Check the additional REC11 requirement: the actual selected service.

    REC06 validates its own research contract on load. Do not reinterpret
    published minima, undated timetables or city-level concordance as a dated
    service. A missing sample is C; a claimed exact sample that contradicts
    its corroboration is a contract error (D).
    """
    kind = row.get("kind")
    if (kind, row.get("mode")) not in (("official_dated_rail_service", "rail"),
                                       ("official_bus_timetable", "multimodal")):
        return None, None
    sample = row.get("service_sample") or {}
    review = row.get("source_crosscheck") or {}
    exact = review.get("status") == "corroborated" and review.get("agreement_kind") == "exact_dated_service"
    observations = review.get("observations") or []
    first = observations[0] if observations else {}
    service_id = sample.get("service_id")
    # Existing exact rail records store their ID on the selected official
    # observation. Borrow it only when the whole observation matches the sample.
    if service_id is None and exact:
        service_id = first.get("service_id")
    try:
        date = parse_iso_date(row.get("service_date"))
        sample_date = parse_iso_date(sample.get("date"))
        start, end = (time.fromisoformat(sample[k]) for k in ("departure_local", "arrival_local"))
        elapsed = (end.hour * 60 + end.minute - start.hour * 60 - start.minute) % 1440
    except (ValueError, TypeError, KeyError):
        return None, "invalid_exact_service" if exact else None
    valid = (
        row.get("duration_kind") == "service_duration" and row.get("capture_origin") != "cache"
        and date == sample_date
        and isinstance(service_id, str) and bool(service_id.strip())
        and type(sample.get("transfers")) is int and sample["transfers"] == 0
        and type(sample.get("duration_min")) is int
        and elapsed > 0 and elapsed == sample["duration_min"] == row.get("duration_min")
        and all(isinstance(row.get(k), str) and row[k].strip()
                for k in ("origin_station", "destination_station"))
        and not _same_station(row["origin_station"], row["destination_station"])
    )
    if not valid:
        return None, "invalid_exact_service" if exact else None
    if exact:
        if (first.get("source_url") != row["source_url"] or first.get("feed_relation") != "operator"
                or not isinstance(first.get("provider"), str) or not first["provider"].strip()
                or not _matches_service(first, sample, row, service_id, base04b_candidate_scope=base04b_candidate_scope)):
            return None, "exact_observation_mismatch"
        relation = {"same_duration_independent_source": "independent",
                    "same_duration_shared_operator_feed": "same_operator_feed"}.get(review.get("concordance"))
        if relation is None or not any(
            _matches_service(other, sample, row, service_id, base04b_candidate_scope=base04b_candidate_scope)
            and other.get("feed_relation") == relation
            and is_https_url(other.get("source_url"))
            and other["source_url"] != first["source_url"]
            and isinstance(other.get("provider"), str) and other["provider"].strip()
            and other["provider"].strip().casefold() != first["provider"].strip().casefold()
            for other in observations[1:]
        ):
            return None, "exact_corroboration_mismatch"
    return {"date": date.isoformat(), "origin_station": row["origin_station"],
            "destination_station": row["destination_station"],
            "departure_local": sample["departure_local"], "arrival_local": sample["arrival_local"],
            "service_id": service_id, "duration_min": elapsed,
            "mode": "rail" if kind == "official_dated_rail_service" else "bus"}, None


def classify_evidence(cell, qualification, destination_id, *, base04b_candidate_scope=False):
    """Independent audit of the actual REC10 selection, never a new REC10 veto."""
    selected = selected_provenance(cell, qualification, destination_id)
    outcome = next((k for k, ids in qualification.get("practical_bands", {}).items()
                    if destination_id in ids), None)
    result = {
        "level": "D", "selected": selected, "legacy_outcome": outcome,
        "diagnostic_flags": diagnostic_flags(cell, qualification, destination_id, selected),
        "crosscheck_relation": None, "agreement_kind": None, "dated_service": None,
    }
    if selected is None:
        return result
    family = selected["family"]
    if family == "local":
        return {**result, "level": "local"}
    if (not is_https_url(selected.get("source_url"))
            or type(selected.get("minutes")) is not int or selected["minutes"] <= 0):
        result["diagnostic_flags"].append("invalid_selected_provenance")
        return result
    status = selected["crosscheck"]
    row = (cell.get("rec06_reference") or {}) if family in ("rec06_rail", "rec06_nonrail") else {}
    review = row.get("source_crosscheck") or {}
    relation = {"absent": "not_recorded", "not_in_rec06_contract": "outside_rec06_contract",
                "pending": "pending"}.get(status)
    if status == "corroborated":
        relation = {"same_duration_shared_operator_feed": "shared_operator_feed",
                    "same_duration_independent_source": "independent"}.get(review.get("concordance"))
    agreement = review.get("agreement_kind") if status == "corroborated" else None
    result.update(crosscheck_relation=relation, agreement_kind=agreement)
    if status == "pending":
        return result
    if row:
        from rec06_composed_rail import COMPOSED_KIND
        from rec06_data52_multimodal import KIND as COMPOSED_MULTIMODAL_KIND
        if row.get("kind") in (COMPOSED_KIND, COMPOSED_MULTIMODAL_KIND):
            if selected["minutes"] != row.get("duration_min") or selected["source_url"] != row.get("source_url"):
                result["diagnostic_flags"].append("selected_reference_mismatch")
                return result
            result["diagnostic_flags"].append("composed_schedule_not_published_minimum")
            return {**result, "level": "C"}
        if selected["minutes"] != row.get("duration_min") or selected["source_url"] != row.get("source_url"):
            result["diagnostic_flags"].append("selected_reference_mismatch")
            return result
        if row.get("kind") == "official_dated_multimodal":
            # REC06 validated the retained journey on load; do not re-run the contract.
            return {**result, "level": "B", "dated_service": {**row["service_sample"],
                    "mode": "multimodal", "origin_station": row["origin_station"],
                    "destination_station": row["destination_station"]}}
        sample, error = _official_direct_sample(row, base04b_candidate_scope=base04b_candidate_scope)
        if error:
            result["diagnostic_flags"].append(error)
            return result
        if sample is not None:
            independent = relation == "independent" and agreement == "exact_dated_service"
            return {**result, "level": "A" if independent else "B", "dated_service": sample}
    return {**result, "level": "C"}


def evidence_purposes(item):
    """Only concrete admission questions; no comparison or operation is confirmed."""
    return {
        "indicative_planning": item["level"] in ("A", "B", "C", "local"),
        "rail_service_sample": (item["level"] in ("A", "B")
                                and (item["dated_service"] or {}).get("mode") == "rail"),
    }
