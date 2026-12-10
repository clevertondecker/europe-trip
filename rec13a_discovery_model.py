"""REC13A discovery only. REC10 stays authoritative for strict qualification."""
from fractions import Fraction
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
        row = {"base_id": base, "group": group, "label": GROUPS[group], "reason": REASONS[group],
               "strict_category": q["category"], "strict_label": q["label"], "strict_reason": q["reason"],
               "assessed_count": len(assessed), "scope_count": n,
               "coverage": float(coverage), "weighted_coverage": float(weighted),
               "observed_proximity": float(observed) if assessed else None,
               "scope_proximity": float(scope), "upper_proximity_bound": float(upper),
               "research_gaps": gaps, "mandatory_gap_count": len(must),
               "research_may_change_strict_qualification": bool(pending and can_reach and q["category"] != "recommended"),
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
