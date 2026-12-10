"""REC13A discovery only. REC10 stays authoritative for strict qualification."""
from fractions import Fraction
from collections import Counter, defaultdict
from rec10_recommendation_policy import (
    RECOMMENDED_COVERAGE, PROMISING_COVERAGE, FAVORABLE_SHARE, LONG_SHARE,
    PROXIMITY_FULL_UNITS,
)

GROUPS = {
    "recommended": "Recomendadas para investigação logística",
    "strong": "Fortes candidatas · pesquisa complementar",
    "promising": "Cidades promissoras",
    "alternative": "Alternativas para investigar",
    "insufficient": "Pesquisa insuficiente ou potencial indeterminado",
    "low": "Baixa compatibilidade observada",
}
VISIBLE_GROUPS = ("recommended", "strong", "promising", "alternative")
GAP_LABELS = {"unknown": "Sem referência", "disputed": "Referência disputada",
              "partial": "Conexão parcial", "inconclusive": "Referência inconclusiva"}
REASONS = {
    "recommended": "Proximidade favorável e cobertura utilizável completa neste escopo.",
    "strong": "Boa proximidade nos trajetos avaliados; complementar as lacunas antes de decidir.",
    "promising": "Sinal favorável nos trajetos avaliados, ainda com cobertura parcial.",
    "alternative": "Compatibilidade ainda não demonstrada; vale avaliar os trajetos e lacunas.",
    "insufficient": "Dados ou sinais ainda insuficientes para demonstrar potencial; não é exclusão.",
    "low": "Mais da metade do escopo tem deslocamentos conhecidos acima de 3h.",
}

def _share(view):
    return Fraction(view["numerator"], view["denominator"]) if view["denominator"] else Fraction(0)

def _minimum_ideal_additions(q, pending, must, priorities, weights, n):
    """Optimistic lower bound, never a duration or probability."""
    if q["category"] == "recommended":
        return 0
    remaining = sorted((weights[priorities[d]] for d in pending - must), reverse=True)
    mandatory_weight = sum(weights[priorities[d]] for d in must)
    full = PROXIMITY_FULL_UNITS
    known = q["assessed"]["numerator"]
    weight = q["assessed_weighted"]["numerator"]
    total_weight = q["assessed_weighted"]["denominator"]
    units = q["proximity_scope"]["numerator"]
    long = len(q["long_ids"])
    for k in range(len(must), len(pending) + 1):
        count = known + k
        if (count and Fraction(count, n) >= RECOMMENDED_COVERAGE
                and Fraction(weight + mandatory_weight + sum(remaining[:k-len(must)]),
                             total_weight) >= RECOMMENDED_COVERAGE
                and Fraction(units + full*k, full*n) >= FAVORABLE_SHARE
                and Fraction(units + full*k, full*count) >= FAVORABLE_SHARE
                and Fraction(long, count) <= LONG_SHARE):
            return k
    return None


def research_summary(projection, groups=VISIBLE_GROUPS):
    """One directed BASE → DESTINATION occurrence per unresolved pair."""
    groups = tuple(groups)
    if len(set(groups)) != len(groups) or not set(groups) <= set(GROUPS):
        raise ValueError("Invalid discovery groups")
    by_destination = defaultdict(list)
    for group in groups:
        for base in projection["groups"][group]:
            row = projection["by_base"][base]
            for gap in row["research_gaps"]:
                by_destination[gap["destination_id"]].append({
                    "base_id": base, "group": group, "reason": gap["reason"],
                    "mandatory": gap["mandatory"], "research_focus": row["research_focus"]})
    rows = []
    for destination, pairs in by_destination.items():
        counts = Counter(p["reason"] for p in pairs)
        priority = sum(p["research_focus"] in ("complete_strong", "reach_recommended")
                       for p in pairs)
        rows.append({"destination_id": destination, "pair_count": len(pairs),
                     "priority_pair_count": priority,
                     "strong_pair_count": sum(p["group"] == "strong" for p in pairs),
                     "mandatory_pair_count": sum(p["mandatory"] for p in pairs),
                     "reason_counts": dict(sorted(counts.items())), "pairs": pairs})
    rows.sort(key=lambda r: (-r["mandatory_pair_count"], -r["strong_pair_count"],
                             -r["priority_pair_count"], -r["pair_count"], r["destination_id"]))
    return {"rows": rows, "pair_count": sum(r["pair_count"] for r in rows),
            "direction": "outbound", "automatic_research_authorized": False}


def project_discovery(result):
    """Read-only projection of the exact confirmed recommendation scope."""
    priorities = {d["id"]: d["priority"] for d in result["destinations"]}
    ids = set(priorities)
    if not ids or len(ids) != len(result["destinations"]):
        raise ValueError("Invalid REC13A scope")
    weights = result["weights"]
    groups = {k: [] for k in GROUPS}
    rows = {}
    for candidate in result["candidates"]:
        base = candidate["base_id"]
        q = candidate["qualification"]
        if base in rows or set(candidate["evidence"]) != ids:
            raise ValueError("Invalid REC13A candidate")
        assessed = set(q["rail_ids"]) | set(q["local_ids"]) | set(q["integral_other_minutes"])
        pending = ids - assessed
        must = set(q["must_pending_ids"])
        n = len(ids)
        coverage = _share(q["assessed"])
        weighted = _share(q["assessed_weighted"])
        observed = _share(q["proximity_assessed"])
        scope = _share(q["proximity_scope"])
        units = q["proximity_scope"]["numerator"]
        full = PROXIMITY_FULL_UNITS
        if (not assessed <= ids or not must <= pending
                or q["assessed"]["denominator"] != n
                or q["assessed"]["numerator"] != len(assessed)
                or q["proximity_scope"]["denominator"] != full * n
                or not 0 <= units <= full * len(assessed)):
            raise ValueError("Invalid REC13A evidence partition")
        favorable = q["favorable_signal"] and not q["unfavorable_signal"]
        robust_long = Fraction(len(q["long_ids"]), n) > LONG_SHARE
        # DATA46B upper bound: no duration assigned to any gap.
        upper = Fraction(units + full * len(pending), full * n)
        can_reach = upper >= FAVORABLE_SHARE and not robust_long
        if robust_long:
            group = "low"
        elif q["category"] == "recommended" and not pending:
            group = "recommended"
        elif favorable and coverage >= RECOMMENDED_COVERAGE and pending:
            group = "strong"
        elif favorable and coverage >= PROMISING_COVERAGE:
            group = "promising"
        elif coverage >= RECOMMENDED_COVERAGE or (coverage >= PROMISING_COVERAGE and can_reach):
            group = "alternative"
        else:
            group = "insufficient"
        gaps = []
        for d in sorted(pending, key=lambda d: (d not in must, -weights[priorities[d]], d)):
            outcomes = [k for k in GAP_LABELS if d in q["practical_bands"][k]]
            if len(outcomes) != 1:
                raise ValueError("Invalid REC13A gap partition")
            gaps.append({"destination_id": d, "priority": priorities[d], "reason": outcomes[0],
                         "mandatory": d in must})
        minimum = _minimum_ideal_additions(q, pending, must, priorities, weights, n)
        focus = ("complete_strong" if group == "strong" and pending
                 else "reach_recommended" if pending and minimum is not None and minimum > 0
                 else "explore" if pending and group in VISIBLE_GROUPS
                 else "other" if pending else "complete")
        row = {"base_id": base, "group": group, "label": GROUPS[group], "reason": REASONS[group],
               "strict_category": q["category"], "strict_label": q["label"], "strict_reason": q["reason"],
               "assessed_count": len(assessed), "scope_count": n,
               "coverage": float(coverage), "weighted_coverage": float(weighted),
               "observed_proximity": float(observed) if assessed else None,
               "scope_proximity": float(scope), "upper_proximity_bound": float(upper),
               "research_gaps": gaps, "mandatory_gap_count": len(must),
               "research_may_change_strict_qualification": bool(pending and minimum is not None and minimum > 0),
               "research_focus": focus, "minimum_ideal_additions_to_recommended": minimum,
               "proximity_scope_shortfall": float(max(Fraction(0), FAVORABLE_SHARE - scope)),
               "missing_count": len(pending),
               "operationally_confirmed": False}
        rows[base] = row
        groups[group].append(base)
    by_id = {c["base_id"]: c for c in result["candidates"]}
    for group in groups:
        groups[group].sort(key=lambda b: (
            -_share(by_id[b]["qualification"]["proximity_scope"]),
            -_share(by_id[b]["qualification"]["assessed"]),
            -_share(by_id[b]["qualification"]["assessed_weighted"]),
            by_id[b]["base_name"].casefold(), b,
        ))
    old = set(result["qualification_sections"]["recommended"]) | set(result["qualification_sections"]["promising"])
    visible = {b for g in VISIBLE_GROUPS for b in groups[g]}
    return {"groups": groups, "by_base": rows, "old_visible_count": len(old),
            "new_visible_count": len(visible), "recovered_ids": sorted(visible - old),
            "no_longer_featured_ids": sorted(old - visible),
            "global_ranking": False, "official_plan_modified": False}
