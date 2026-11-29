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
MIN_RELEVANT_ADVANTAGE_MIN = 15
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


def _usable_time(cell):
    """Historical/indicative minima are not equal to confirmed operation.
    Explicitly disputed or inconclusive observations cannot qualify a city.
    """
    review = cell.get("data26c_quality_review") or {}
    return (
        cell.get("category") in ("historical", "reference_only")
        and cell.get("status") not in ("modality_inconclusive", "unreproduced_snapshot")
        and not cell.get("legacy_divergent_sources")
        and not cell.get("conflict_with_legacy")
        and review.get("modality_status") != "inconclusive"
        and review.get("selected_summary_reproduced") is not False
    )


def qualify(candidate, destinations, weights):
    v = candidate["logistics"]
    bands = v["bands"]
    ids = set(destinations)
    must = {d for d in ids if destinations[d]["priority"] == "must_visit"}

    def weight(items):
        return sum(weights[destinations[d]["priority"]] for d in items)

    local = set(bands["local"])
    nonrail = set(bands["nonrail"])
    timed = set().union(*(bands[k] for k in ("up_to_60", "61_to_120", "121_to_180", "over_180")))
    usable = {d for d in timed if _usable_time(candidate["evidence"][d])}
    disputed = timed - usable
    documented = timed | local | nonrail
    # Other modes are documented but not evaluated against rail thresholds.
    # A local ID is a geographic convenience, not a zero-minute trip.
    assessed = usable | local
    short = {d for d in usable if candidate["evidence"][d]["display_min"] <= SHORT_MAX_MIN}
    long = {d for d in usable if candidate["evidence"][d]["display_min"] > LONG_MIN_EXCLUSIVE}
    very_long = {d for d in usable if candidate["evidence"][d]["display_min"] > VERY_LONG_MIN_EXCLUSIVE}
    near = short | local
    gaps = ids - documented
    must_pending = must - assessed
    must_long = must & long
    total = weight(ids)
    assessed_weight = weight(assessed)
    coverage = min(_share(len(assessed), len(ids)), _share(assessed_weight, total))
    favorable = bool(assessed) and _share(weight(near), assessed_weight) >= FAVORABLE_SHARE
    unfavorable = bool(assessed) and _share(weight(long), assessed_weight) > LONG_SHARE
    # A strong negative requires the same substantial coverage as a strong positive.
    # With incomplete evidence, expose an observed signal, not a verdict.
    if coverage >= RECOMMENDED_COVERAGE and not must_pending and unfavorable:
        category, reason = "low", "Deslocamentos superiores a 3h predominam nas referências utilizáveis."
    elif coverage < PROMISING_COVERAGE or must_pending:
        category, reason = "insufficient", "Faltam referências utilizáveis para avaliar o escopo ou seus imperdíveis."
    elif (coverage >= RECOMMENDED_COVERAGE and favorable and not must_long
          and _share(weight(near), total) >= FAVORABLE_SHARE and not unfavorable):
        category, reason = "recommended", "Boa proximidade absoluta e cobertura suficiente dos destinos, inclusive imperdíveis."
    elif favorable and not must_long and not unfavorable:
        category, reason = "promising", "Boa proximidade nos trajetos avaliados; ainda não há base para uma recomendação forte."
    elif coverage < RECOMMENDED_COVERAGE:
        category, reason = "insufficient", "A cobertura ainda não sustenta conclusão sobre a compatibilidade logística."
    else:
        category, reason = "mixed", "As referências disponíveis não demonstram proximidade suficientemente favorável."

    relevant_pairs = [p["peer_id"] for p in v["pairs"]
                      if p["outcome"] == "win" and p["difference_min"] >= MIN_RELEVANT_ADVANTAGE_MIN
                      and not (must - set(p["destination_ids"]) - local)
                      and _share(weight(p["destination_ids"]), total) >= RECOMMENDED_COVERAGE
                      and set(p["destination_ids"]) <= usable]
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
        "nonrail_pending_assessment_ids": sorted(nonrail),
        "short_ids": sorted(short), "local_ids": sorted(local),
        "long_ids": sorted(long), "very_long_ids": sorted(very_long),
        "weighted_near_assessed": _view(weight(near), assessed_weight),
        "weighted_near_scope": _view(weight(near), total),
        "weighted_long_assessed": _view(weight(long), assessed_weight),
        "unfavorable_signal": unfavorable, "favorable_signal": favorable,
        "relevant_relative_peer_ids": sorted(relevant_pairs),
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
            -_share(q["weighted_near_scope"]["numerator"], q["weighted_near_scope"]["denominator"]),
            -_share(q["assessed_weighted"]["numerator"], q["assessed_weighted"]["denominator"]),
            candidates[base]["base_name"].casefold(), base,
        )

    for members in sections.values():
        members.sort(key=order)
    return sections
