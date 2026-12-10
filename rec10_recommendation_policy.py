"""REC10: qualification of existing REC02/REC07 evidence, not a ranking.

Presence, usable evidence, convenience and relative comparison stay separate.
All thresholds are product hypotheses; no operational or economic guarantee.
"""
from fractions import Fraction

RECOMMENDED_COVERAGE = Fraction(4, 5)
PROMISING_COVERAGE = Fraction(1, 2)
SHORT_MAX_MIN = 120
LONG_MIN_EXCLUSIVE = 180
VERY_LONG_MIN_EXCLUSIVE = 240
FAVORABLE_SHARE = Fraction(1, 2)
LONG_SHARE = Fraction(1, 2)
PROXIMITY_FULL_UNITS = LONG_MIN_EXCLUSIVE - SHORT_MAX_MIN
LABELS = {
    "recommended": "Recomendada para investigação logística",
    "promising": "Cidade promissora",
    "insufficient": "Pesquisa insuficiente",
    "mixed": "Compatibilidade ainda não demonstrada",
    "low": "Baixa compatibilidade logística",
}
SECTION_ORDER = tuple(("recommended", "promising", "insufficient", "mixed", "low"))


def _share(n, d):
    return Fraction(n, d) if d else Fraction(0)


def _view(n, d):
    return {"numerator": n, "denominator": d, "value": float(_share(n, d)) if d else None}


def time_evidence_disputed(cell):
    """The existing REC10 exclusion reasons, independent of coverage category."""
    review = cell.get("data26c_quality_review") or {}
    return bool(
        cell.get("status") in ("modality_inconclusive", "unreproduced_snapshot", "crosscheck_pending")
        or (cell.get("legacy_divergent_sources") and cell.get("legacy_variation_reconciled") is not True)
        or cell.get("conflict_with_legacy")
        or review.get("modality_status") == "inconclusive"
        or review.get("selected_summary_reproduced") is False
    )


def usable_time(cell):
    """Historical/indicative minima are not equal to confirmed operation."""
    return cell.get("category") in ("historical", "reference_only") and not time_evidence_disputed(cell)


# Retain the historical helper name for existing audit callers.
_usable_time = usable_time


def _positive_minutes(value):
    return type(value) is int and value > 0


def select_integral_option(cell):
    """Use only canonical REC06 / village contracts, never segment sums."""
    from rec06_base_research_model import complete_nonrail_reference
    if not complete_nonrail_reference(cell):
        return None
    extra = cell.get("rec06_reference") or {}
    from rec06_base_research_model import source_crosscheck_pending
    from rec06_data52_multimodal import KIND, DURATION, validate_multimodal_composition
    # A reviewed composition is an indicative integral option, never a rail
    # minimum or a guaranteed operation. Keep the legacy gate unchanged.
    if extra.get("kind") == KIND:
        if (extra.get("duration_kind") != DURATION or source_crosscheck_pending(extra)
                or time_evidence_disputed(cell)):
            return None
        try:
            validate_multimodal_composition(extra)
        except ValueError:
            return None
        return "rec06_nonrail", extra
    if (extra.get("mode") == "multimodal"
            and not source_crosscheck_pending(extra)
            and extra.get("kind") in ("official_bus_timetable", "secondary_complete_option", "official_dated_multimodal")
            and extra.get("duration_kind") in ("service_duration", "published_option_duration")
            and _positive_minutes(extra.get("duration_min"))
            and all(extra.get(k) for k in ("source_url", "origin_station", "destination_station", "notes"))):
        return "rec06_nonrail", extra
    village = cell.get("village_connection") or {}
    review = village.get("full_journey_review") or {}
    if (review.get("accepted_for_display") is True
            and review.get("endpoint_status") == "destination_explicit_in_option"
            and review.get("duration_kind") in ("option_duration", "minimum")
            and _positive_minutes(review.get("duration_min"))
            and review.get("source_url") and review.get("notes")):
        return "village_integral", review
    return None


def _integral_option(cell):
    """Compatibility duration accessor used by REC10 and the historical audit."""
    option = select_integral_option(cell)
    return option[1]["duration_min"] if option is not None else None


def proximity_units(minutes):
    """Qualified integral duration only; locals contribute separately."""
    if not _positive_minutes(minutes):
        raise ValueError("Proximity requires a positive qualified duration")
    return max(0, min(PROXIMITY_FULL_UNITS, LONG_MIN_EXCLUSIVE - minutes))


def classify_signals(coverage, must_pending, favorable, scope_share, unfavorable):
    """Shared category rules, including for the read-only binary counterfactual."""
    if coverage >= RECOMMENDED_COVERAGE and not must_pending and unfavorable:
        return "low", "Deslocamentos superiores a 3h predominam nas referências utilizáveis."
    if coverage < PROMISING_COVERAGE or must_pending:
        return "insufficient", "Faltam referências utilizáveis para avaliar o escopo ou seus imperdíveis."
    if (coverage >= RECOMMENDED_COVERAGE and favorable
            and scope_share >= FAVORABLE_SHARE and not unfavorable):
        return "recommended", "Proximidade favorável e cobertura suficiente dos destinos, inclusive imperdíveis."
    if favorable and not unfavorable:
        return "promising", "Proximidade favorável nos trajetos avaliados; ainda não há base para uma recomendação forte."
    if coverage < RECOMMENDED_COVERAGE:
        return "insufficient", "A cobertura ainda não sustenta conclusão sobre a compatibilidade logística."
    return "mixed", "As referências disponíveis não demonstram proximidade suficientemente favorável."


def qualify(candidate, destinations, weights):
    v = candidate["logistics"]
    bands = v["bands"]
    ids = set(destinations)
    must = {d for d in ids if destinations[d]["priority"] == "must_visit"}

    def weight(items):
        return sum(weights[destinations[d]["priority"]] for d in items)

    local = set(bands["local"])
    timed = set().union(*(bands[k] for k in ("up_to_60", "61_to_120", "121_to_180", "over_180")))
    # REC07 excludes new crosscheck gaps from practical bands and comparisons;
    # they still constitute documentary timed references for REC10 coverage.
    timed.update(d for d in ids if candidate["evidence"][d].get("status") == "crosscheck_pending"
                 and candidate["evidence"][d].get("category") in ("historical", "reference_only"))
    rail = {d for d in timed if usable_time(candidate["evidence"][d])}
    disputed = timed - rail
    other = {}
    partial, inconclusive = set(), set()
    for d in ids - timed - local:
        cell = candidate["evidence"][d]
        minutes = _integral_option(cell)
        if minutes is not None:
            other[d] = minutes
        elif (cell.get("status") in ("modality_inconclusive", "unreproduced_snapshot")
              or (cell.get("rec06_reference") or {}).get("mode") == "noncomparable"):
            inconclusive.add(d)
        elif (cell.get("village_connection") or {}).get("segments"):
            partial.add(d)
    nonrail_pending = set(bands["nonrail"]) - set(other)
    inconclusive.update(nonrail_pending - partial)
    documented = timed | local | set(bands["nonrail"]) | set(other)
    # Complete documentary presence excludes partial/inconclusive connections.
    assessed = rail | local | set(other)
    durations = {d: candidate["evidence"][d]["display_min"] for d in rail}
    durations.update(other)
    short = {d for d, m in durations.items() if m <= SHORT_MAX_MIN}
    long = {d for d, m in durations.items() if m > LONG_MIN_EXCLUSIVE}
    very_long = {d for d, m in durations.items() if m > VERY_LONG_MIN_EXCLUSIVE}
    near = short | local
    gaps = ids - documented
    must_pending = must - assessed
    must_long = must & long
    total = weight(ids)
    assessed_weight = weight(assessed)
    coverage = min(_share(len(assessed), len(ids)), _share(assessed_weight, total))
    # Priorities govern coverage, not proximity. Keep the factual <=120
    # count distinct from the continuous convenience contribution.
    units = sum(proximity_units(m) for m in durations.values()) + PROXIMITY_FULL_UNITS * len(local)
    proximity_assessed = _view(units, PROXIMITY_FULL_UNITS * len(assessed))
    proximity_scope = _view(units, PROXIMITY_FULL_UNITS * len(ids))
    favorable = bool(assessed) and _share(units, PROXIMITY_FULL_UNITS * len(assessed)) >= FAVORABLE_SHARE
    unfavorable = bool(assessed) and _share(len(long), len(assessed)) > LONG_SHARE
    category, reason = classify_signals(coverage, must_pending, favorable,
        _share(units, PROXIMITY_FULL_UNITS * len(ids)), unfavorable)

    # Exclusive presentation partition; the original REC07 bands remain intact.
    practical_bands = {k: [] for k in ("up_to_60", "61_to_120", "121_to_180", "over_180",
                                      "local", "nonrail", "disputed", "partial", "inconclusive", "unknown")}
    for d in sorted(rail):
        m = durations[d]
        key = ("up_to_60" if m <= 60 else "61_to_120" if m <= SHORT_MAX_MIN
               else "121_to_180" if m <= LONG_MIN_EXCLUSIVE else "over_180")
        practical_bands[key].append(d)
    for key, items in (("local", local), ("nonrail", set(other)), ("disputed", disputed),
                       ("partial", partial), ("inconclusive", inconclusive)):
        practical_bands[key] = sorted(items)
    assigned = set().union(*practical_bands.values())
    practical_bands["unknown"] = sorted(ids - assigned)
    return {
        "category": category, "label": LABELS[category], "reason": reason,
        "documented": _view(len(documented), len(ids)),
        "documented_weighted": _view(weight(documented), total),
        "assessed": _view(len(assessed), len(ids)),
        "assessed_weighted": _view(assessed_weight, total),
        "must_documented": _view(len(must & documented), len(must)),
        "must_assessed": _view(len(must & assessed), len(must)),
        "must_pending_ids": sorted(must_pending),
        "must_long_ids": sorted(must_long),
        "gap_ids": sorted(gaps), "disputed_ids": sorted(disputed),
        "nonrail_pending_assessment_ids": sorted(nonrail_pending),
        "partial_ids": sorted(partial), "inconclusive_ids": sorted(inconclusive),
        "rail_ids": sorted(rail), "integral_other_minutes": dict(sorted(other.items())),
        "practical_bands": practical_bands,
        "short_ids": sorted(short), "local_ids": sorted(local),
        "long_ids": sorted(long), "very_long_ids": sorted(very_long),
        "near_scope": _view(len(near), len(ids)),
        "proximity_assessed": proximity_assessed, "proximity_scope": proximity_scope,
        "weighted_near_assessed": _view(weight(near), assessed_weight),
        "weighted_near_scope": _view(weight(near), total),
        "weighted_long_assessed": _view(weight(long), assessed_weight),
        "unfavorable_signal": unfavorable, "favorable_signal": favorable,
        "operationally_confirmed": False,
        "economics_included_in_qualification": False,
    }


def qualify_candidates(candidates, destinations, weights):
    """Extend candidates in place as REC07 already does; never mutate evidence."""
    sections = {key: [] for key in SECTION_ORDER}
    for base, candidate in candidates.items():
        q = qualify(candidate, destinations, weights)
        candidate["qualification"] = q
        sections[q["category"]].append(base)

    def order(base):
        q = candidates[base]["qualification"]
        must = q["must_assessed"]
        # No cross-subset average or combined score. Absolute shares use
        # the same confirmed scope; unknowns never become travel times.
        return (
            -(_share(must["numerator"], must["denominator"]) if must["denominator"] else 1),
            -_share(q["proximity_scope"]["numerator"], q["proximity_scope"]["denominator"]),
            -_share(q["assessed_weighted"]["numerator"], q["assessed_weighted"]["denominator"]),
            candidates[base]["base_name"].casefold(), base,
        )

    for members in sections.values():
        members.sort(key=order)
    return sections
