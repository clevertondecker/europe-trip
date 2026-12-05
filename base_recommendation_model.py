"""REC02: contextual investigation, not global ranking or travel feasibility."""
from __future__ import annotations
from collections import defaultdict
from copy import deepcopy
from itertools import combinations
from fractions import Fraction

from base_recommendation_evidence_model import build_recommendation_matrix
from recommendation_scope_model import reconcile_scope
from recommendation_metrics import (DEFAULT_WEIGHTS, TIMED, CATEGORIES, weighted_coverage,
                                    ratio, comparison_time_eligible, planning_time_present)
from trip01_supplemental_discovery import build_exploration_discovery

POLICY_VERSION = "rec02-logistics-v1"
LIMITATION = ("Mínimos publicados de ida, evidências históricas/indicativas; "
              "retorno, frequência, última milha e horários de 2027 não confirmados.")
COVERAGE_LIMITATION = ("Cobertura mede presença de referências, não robustez documental, "
                       "confiabilidade logística, custo ou viabilidade. Histórico e "
                       "indicativo são categorias distintas; não recebem nota de confiança.")
CRITERIA = {
    "complete": "Mesmo conjunto completo de trajetos e destinos locais; menor média ponderada de mínimos, empates incluídos.",
    "conditional": "Interseção explícita de trajetos conhecidos, excluindo confirmação cruzada pendente; sem extrapolar para toda a lista.",
    "investigation": "Fronteira de presença documental: outra base acrescenta IDs com tempo ou local sem perder os mesmos IDs; não avalia a qualidade das fontes. Em conjuntos idênticos, destacar menor mínimo ponderado no próprio subconjunto.",
}
def _weights(weights, *, planned=False):
    from comparison_destinations_model import PLANNED, PLANNED_WEIGHT
    result = dict(DEFAULT_WEIGHTS if weights is None else weights)
    required=set(DEFAULT_WEIGHTS)
    if not required <= set(result) or set(result)-required-{PLANNED}:
        raise ValueError("Pesos de prioridade inválidos")
    if any(type(v) is not int or v <= 0 for v in result.values()):
        raise ValueError("Pesos de prioridade inválidos")
    if planned:
        result.setdefault(PLANNED,PLANNED_WEIGHT)
    return result


def _fraction_view(n, d):
    return {"numerator": n, "denominator": d,
            "value": float(ratio(n, d)) if d else None}


def _mean(ids, cells, base, by_id, weights):
    n = sum(cells[(base, d)]["display_min"] * weights[by_id[d]["priority"]] for d in ids)
    d = sum(weights[by_id[x]["priority"]] for x in ids)
    return _fraction_view(n, d)


def _comparison(ids, bases, cells, by_id, weights, local_sets, full):
    ids = sorted(ids)
    measures = {b: _mean(ids, cells, b, by_id, weights) for b in bases}
    # Arithmetic exactness for ties, independently from displayed rounding.
    best = min(Fraction(x["numerator"], x["denominator"]) for x in measures.values())
    excluded = sorted(set(by_id) - set(ids))
    # Partition the omitted scope by each base's own REC01 category. A known
    # route can be omitted because the other base lacks a comparable time.
    known_not_compared = {b: [d for d in excluded if cells[(b,d)]["category"] in TIMED]
                          for b in bases}
    missing_time = {b: [d for d in excluded if cells[(b,d)]["category"] == "no_time"]
                    for b in bases}
    return {"kind": "complete" if full else "conditional",
            "base_ids": list(bases), "destination_ids": ids,
            "omitted_destination_ids": excluded,
            # Compatibility: omitted NONLOCAL IDs, not missing evidence. Prefer the explicit partitions.
            "omitted_by_base": {b: sorted(known_not_compared[b] + missing_time[b]) for b in bases},
            "known_not_compared_by_base": known_not_compared,
            "missing_time_by_base": missing_time,
            "local_destination_ids_by_base": {b: sorted(local_sets[b]) for b in bases},
            "must_visit_omitted": [d for d in excluded if by_id[d]["priority"] == "must_visit"],
            "weighted_minimum_oneway": measures,
            "lowest_on_this_set": [b for b in bases if Fraction(measures[b]["numerator"], measures[b]["denominator"]) == best],
            "evidence_categories_by_base": {b: {d: cells[(b,d)]["category"] for d in ids} for b in bases},
            "compared_category_counts_by_base": {b: {k: sum(cells[(b,d)]["category"] == k for d in ids)
                                                       for k in sorted(TIMED)} for b in bases},
            "mixed_evidence": len({cells[(b,d)]["category"] for b in bases for d in ids}) > 1,
            "coverage_limitation": COVERAGE_LIMITATION,
            "logistics_reliability_decidable": False,
            "total_logistics_decidable": False,
            "limitation": LIMITATION}


def evaluate_matrix(matrix, *, weights=None):
    """Pure REC01 consumer, also usable with the exact UX503 subset matrix.

    O(B*D + B²*D): one comparison per pair outside equal full-scope groups,
    not an exponential enumeration; IDs and denominators always explicit.
    """
    raw, evidence = matrix["comparison"], matrix["evidence"]
    bases = sorted(raw["base_ids"])
    destinations = sorted(raw["destinations"], key=lambda x: x["id"])
    from comparison_destinations_model import PLANNED
    weights = _weights(weights,planned=any(d["priority"]==PLANNED for d in destinations))
    by_id = {d["id"]: d for d in destinations}
    scope_ids = set(by_id)
    cells = evidence["cells"]
    if (not bases or len(set(bases)) != len(bases) or not destinations
            or len(by_id) != len(destinations)
            or any(d["priority"] not in weights for d in destinations)
            or set(cells) != {(b,d) for b in bases for d in by_id}):
        raise ValueError("Matriz de evidências incompleta ou inválida")
    names = {s["base_id"]: s["base_name"] for s in raw.get("summaries", [])}
    # Raw REC01 observations remain separate from chosen display evidence;
    # historical provenance (date, source, variation) must not be overwritten by overlays.
    raw_rows = {(row["base_id"], row["destination_id"]): row for row in raw.get("rows", [])}
    must = {d for d in by_id if by_id[d]["priority"] == "must_visit"}
    known, comparable, local, missing, candidates = {}, {}, {}, {}, {}
    for b in bases:
        for d in by_id:
            c = cells[(b,d)]
            category, minutes = c["category"], c.get("display_min")
            if (category not in CATEGORIES or c.get("base_id") != b or c.get("destination_id") != d
                    or (category in TIMED and (type(minutes) is not int or minutes <= 0))
                    or (category not in TIMED and minutes is not None)):
                raise ValueError("Célula ferroviária inconsistente")
        known[b] = {d for d in by_id if planning_time_present(cells[(b,d)])}
        comparable[b] = {d for d in known[b] if comparison_time_eligible(cells[(b,d)])}
        local[b] = {d for d in by_id if cells[(b,d)]["category"] == "local"}
        missing[b] = scope_ids - known[b] - local[b]
        n, denom = weighted_coverage(((by_id[d],cells[(b,d)]) for d in by_id), weights)
        min_counts = {str(t): sum(cells[(b,d)]["display_min"] <= t for d in comparable[b])
                      for t in (60,120,180)}
        candidates[b] = {"base_id": b, "base_name": names.get(b,b), "eligible": True,
                         "known_destination_ids": sorted(known[b]), "local_destination_ids": sorted(local[b]),
                         "missing_destination_ids": sorted(missing[b]),
                         "minimum_comparable_destination_ids": sorted(comparable[b]),
                         "planning_only_destination_ids": sorted(known[b] - comparable[b]),
                         "crosscheck_pending_ids": sorted(d for d in by_id
                             if cells[(b,d)].get("status") == "crosscheck_pending"),
                         "historical_count": sum(cells[(b,d)]["category"] == "historical" for d in by_id),
                         "indicative_count": sum(cells[(b,d)]["category"] == "reference_only" for d in by_id),
                         "weighted_coverage": _fraction_view(n,denom),
                         "coverage_limitation": COVERAGE_LIMITATION,
                         "logistics_reliability_decidable": False,
                         "limitation": LIMITATION,
                         "must_visit": {"known": sorted(must & known[b]), "local": sorted(must & local[b]),
                                        "missing": sorted(must & missing[b])},
                         "minimum_oneway_within_minutes": min_counts,
                         "weighted_minimum_oneway": {**_mean(sorted(comparable[b]),cells,b,by_id,weights),
                                                     "destination_ids": sorted(comparable[b])},
                         "evidence": {d: deepcopy(cells[(b,d)]) for d in sorted(by_id)},
                         "raw_rail_evidence": {d: deepcopy(raw_rows[(b,d)]) for d in sorted(by_id)
                                               if (b,d) in raw_rows},
                         "local_only": bool(local[b]) and not known[b],
                         "all_destinations_local": local[b] == scope_ids,
                         "reasons": [], "highlight": False, "highlight_kind": None}
    full_groups = defaultdict(list)
    minimum_common = 1 if len(by_id) == 1 else 2
    for b in bases:
        if comparable[b] | local[b] == scope_ids and len(comparable[b]) >= minimum_common:
            full_groups[(tuple(sorted(comparable[b])), tuple(sorted(local[b])))].append(b)
    groups = []
    complete_members = set()
    full_pairs = set()
    for (ids,_), members in sorted(full_groups.items()):
        if len(members) < 2:
            continue
        g = _comparison(ids,members,cells,by_id,weights,local,True)
        groups.append(g)
        complete_members.update(members)
        full_pairs.update(combinations(members,2))
        for b in g["lowest_on_this_set"]:
            candidates[b]["highlight"] = True
            candidates[b]["highlight_kind"] = "complete_reference_group"
            candidates[b]["reasons"].append("menor_minimo_ponderado_no_mesmo_escopo_completo")
    conditional = []
    conditional_members = set()
    for a,b in combinations(bases,2):
        if (a,b) in full_pairs:
            continue
        ids = comparable[a] & comparable[b]
        if len(ids) >= minimum_common:
            g = _comparison(ids,[a,b],cells,by_id,weights,local,False)
            conditional.append(g)
            conditional_members.update((a,b))
    # Coverage set inclusion ONLY: historical and indicative both mean a time
    # is recorded, not that their source quality is equal. No quality dominance.
    # No cross-denominator comparison or composite score.
    # Separate known and local to avoid treating access pending as a train duration.
    frontier = {b for b in bases if (known[b] or local[b]) and not any(
        known[b] <= known[a] and local[b] <= local[a]
        and (known[b] != known[a] or local[b] != local[a]) for a in bases if a != b)}
    # When frontier candidates have the same documented set AND same local
    # set, give a useful conditional reference highlight instead of alphabetic
    # selection. Omitted mandatory destinations remain explicit; no global win.
    equivalent_frontier = defaultdict(list)
    for b in sorted(frontier - complete_members):
        equivalent_frontier[(tuple(sorted(known[b])),tuple(sorted(local[b])),
                             tuple(sorted(comparable[b])))].append(b)
    conditional_highlights = set()
    for (_,_,ids), members in equivalent_frontier.items():
        if len(members) >= 2 and len(ids) >= minimum_common:
            comparison = _comparison(ids,members,cells,by_id,weights,local,False)
            conditional_highlights.update(comparison["lowest_on_this_set"])
        else:
            conditional_highlights.update(members)
    for b,c in candidates.items():
        if b in complete_members:
            c["group"] = "comparable"
        elif known[b] or local[b]:
            c["group"] = "conditional" if (b in conditional_members or not missing[b]) else "investigate"
        else:
            c["group"] = "investigate"
        c["comparable"] = b in complete_members or b in conditional_members
        if known[b] or local[b]:
            # No conditional time victory is promoted to an overall highlight.
            if b in conditional_highlights:
                c["highlight"] = True
                c["highlight_kind"] = ("individual_complete" if comparable[b] | local[b] == scope_ids and comparable[b]
                                       else "local_investigation" if c["local_only"]
                                       else "conditional_investigation")
                c["reasons"].append("fronteira_documental_do_escopo")
                if len(comparable[b]) >= minimum_common and any(
                        a != b and known[a] == known[b] and local[a] == local[b]
                        and comparable[a] == comparable[b]
                        for a in frontier):
                    c["reasons"].append("menor_minimo_ponderado_no_mesmo_subconjunto")
            if not (must & missing[b]):
                c["reasons"].append("imperdiveis_identificados")
            else:
                c["reasons"].append("imperdiveis_com_evidencia_pendente")
            if c["local_only"]:
                c["reasons"].append("acesso_local_a_verificar")
            if comparable[b] | local[b] == scope_ids and b not in complete_members:
                c["reasons"].append("alternativa_individual_sem_grupo_completo")
            if b in conditional_members:
                c["reasons"].append("comparacao_condicional_disponivel")
        else:
            c["reasons"].append("sem_tempo_ou_identificacao_local")
        if missing[b]:
            c["reasons"].append("destinos_com_tempo_pendente")
    # Separate global full-comparison status from useful conditional pair evidence.
    state = "comparable" if groups else ("partial_evidence" if any(known[b] or local[b] for b in bases)
                                          else "insufficient_evidence")
    # Presentation order is by documentary question, not a city quality ranking.
    sections = {"complete_reference_groups": [], "conditional_all_must_identified": [],
                "conditional_must_pending": []}
    for b,c in candidates.items():
        if not c["highlight"]:
            continue
        section = ("complete_reference_groups" if c["highlight_kind"] == "complete_reference_group"
                   else "conditional_must_pending" if c["must_visit"]["missing"]
                   else "conditional_all_must_identified")
        sections[section].append(b)
    logistics_sections = _explain_logistics(candidates, by_id, groups, conditional)
    from rec10_recommendation_policy import qualify_candidates
    qualification_sections = qualify_candidates(candidates, by_id, weights)
    return {"policy_version": POLICY_VERSION, "state": state,
            "logistics_sections": logistics_sections,
            "qualification_sections": qualification_sections,
            "criteria": deepcopy(CRITERIA), "weights": weights, "destinations": deepcopy(destinations),
            "candidates": list(candidates.values()), "complete_groups": groups,
            "conditional_comparisons": conditional,
            "highlight_ids": [b for b in bases if candidates[b]["highlight"]],
            "highlight_sections": sections,
            "has_conditional_comparison": bool(conditional),
            "has_local_only": any(c["local_only"] for c in candidates.values()), "global_ranking": False,
            "official_plan_modified": False, "limitation": LIMITATION,
            "coverage_limitation": COVERAGE_LIMITATION,
            "logistics_reliability_decidable": False}


def _explain_logistics(candidates, destinations, complete, conditional):
    """Explain the existing REC02 comparisons, without a new ranking.

    Complete advantages retain REC02's strict equivalent groups.
    Conditional wins and ties may be shown as such, even with different
    local sets or coverage. They never establish an overall winner.
    """
    from rec06_base_research_model import complete_nonrail_reference

    priorities = sorted({x["priority"] for x in destinations.values()})
    for base, c in candidates.items():
        bands = {key: [] for key in ("up_to_60", "61_to_120", "121_to_180", "over_180",
                                    "local", "nonrail", "inconclusive", "unknown")}
        for d, cell in c["evidence"].items():
            if cell.get("status") == "crosscheck_pending":
                key = "inconclusive"
            elif cell["category"] in TIMED:
                m = cell["display_min"]
                key = ("up_to_60" if m <= 60 else "61_to_120" if m <= 120
                       else "121_to_180" if m <= 180 else "over_180")
            elif cell["category"] == "local":
                key = "local"
            elif complete_nonrail_reference(cell):
                key = "nonrail"
            elif (cell.get("status") == "modality_inconclusive"
                  or (cell.get("rec06_reference") or {}).get("mode") == "noncomparable"):
                key = "inconclusive"
            else:
                key = "unknown"
            bands[key].append(d)
        c["logistics"] = {
            "category": "other", "scope_count": len(destinations),
            "bands": bands,
            "priority_counts": {k: {p: sum(destinations[d]["priority"] == p for d in ids)
                                    for p in priorities}
                                for k, ids in bands.items()},
            "pairs": [], "equivalent_peers": [], "comparison_examples": [],
            "complete_tied_peer_ids": [],
            "must_visit_local": list(c["must_visit"]["local"]),
            "must_visit_timed": list(c["must_visit"]["known"]),
            "must_visit_nonrail": sorted(set(c["must_visit"]["missing"]) & set(bands["nonrail"])),
            "must_visit_pending": sorted(set(c["must_visit"]["missing"]) - set(bands["nonrail"])),
        }

    for group in [*complete, *conditional]:
        for a,b in combinations(group["base_ids"],2):
            ids = group["destination_ids"]
            a_wins = sum(candidates[a]["evidence"][d]["display_min"] < candidates[b]["evidence"][d]["display_min"] for d in ids)
            a_losses = sum(candidates[a]["evidence"][d]["display_min"] > candidates[b]["evidence"][d]["display_min"] for d in ids)
            must_count = sum(destinations[d]["priority"] == "must_visit" for d in ids)
            for base,peer,wins,losses in ((a,b,a_wins,a_losses),(b,a,a_losses,a_wins)):
                c, other = candidates[base], candidates[peer]
                mean, peer_mean = (group["weighted_minimum_oneway"][x] for x in (base,peer))
                diff = Fraction(peer_mean["numerator"],peer_mean["denominator"]) - Fraction(mean["numerator"],mean["denominator"])
                # Store only route IDs in the directed summary. The original
                # candidate cells and REC02 groups are already authoritative.
                same = (c["minimum_comparable_destination_ids"] == other["minimum_comparable_destination_ids"]
                        and c["known_destination_ids"] == other["known_destination_ids"]
                        and c["local_destination_ids"] == other["local_destination_ids"])
                pair = {"peer_id":peer, "kind":group["kind"], "equivalent":same,
                        "destination_ids":list(ids),
                        "omitted_destination_ids":list(group["omitted_destination_ids"]),
                        "must_visit_omitted":list(group["must_visit_omitted"]),
                        "local_ids":list(c["local_destination_ids"]),
                        "peer_local_ids":list(other["local_destination_ids"]),
                        "weighted_minimum":mean["value"], "peer_weighted_minimum":peer_mean["value"],
                        "difference_min":float(diff),
                        "outcome":"win" if diff > 0 else "loss" if diff < 0 else "tie",
                        "wins":wins, "losses":losses, "ties":len(ids)-wins-losses,
                        "must_compared_count":must_count}
                c["logistics"]["pairs"].append(pair)

    sections = {"demonstrated":[], "partial":[], "investigate":[], "other":[]}
    full_winners = {b for g in complete for b in g["lowest_on_this_set"]}
    for base,c in candidates.items():
        v = c["logistics"]
        v["pairs"].sort(key=lambda p: p["peer_id"])
        peers = [p for p in v["pairs"] if p["equivalent"]]
        v["equivalent_peers"] = [p["peer_id"] for p in peers]
        v["uncomparable_peer_ids"] = sorted(set(candidates)-{base}-{p["peer_id"] for p in v["pairs"]})
        if base in full_winners:
            category = "demonstrated"
            v["complete_tied_peer_ids"] = [p["peer_id"] for p in peers
                                          if p["kind"] == "complete" and p["outcome"] == "tie"]
        elif any(p["kind"] == "conditional" and p["outcome"] in ("win","tie")
                 for p in v["pairs"]):
            category = "partial"
        elif c["highlight"] or c["local_destination_ids"] or v["bands"]["nonrail"]:
            category = "investigate"
        else:
            category = "other"
        v["category"] = category
        # Keep one representative of each outcome. The UI can prefer manually
        # selected peers without changing any arithmetic or category.
        v["comparison_examples"] = comparison_examples(v["pairs"])
        sections[category].append(base)
    return sections


def comparison_examples(pairs, selected=()):
    """Presentation only: preserve win/tie/loss; prefer selected peers, musts,
    then the common scope and actual difference, with a deterministic tie-break.
    """
    preferred = set(selected)
    result = []
    for outcome in ("win", "tie", "loss"):
        matching = [p for p in pairs if p["outcome"] == outcome]
        if matching:
            p = min(matching, key=lambda p:(p["peer_id"] not in preferred,
                    -p["must_compared_count"], len(p["must_visit_omitted"]),
                    -len(p["destination_ids"]), -abs(p["difference_min"]), p["peer_id"]))
            result.append(p["peer_id"])
    return result


def comparison_routes(candidate, peer, pair, priorities):
    """Resolve per-route values on demand; no second O(B²*D) cell store."""
    return [{"destination_id":d, "priority":priorities[d],
             "minutes":candidate["evidence"][d]["display_min"],
             "peer_minutes":peer["evidence"][d]["display_min"],
             "category":candidate["evidence"][d]["category"],
             "peer_category":peer["evidence"][d]["category"]}
            for d in pair["destination_ids"]]


def recommend_bases(interests, scope=None, *, discovery=None, research=None, rail=None,
                    exploration=None, projection_options=None, weights=None, reset=False):
    """Entrypoint for REC03; failure is distinguishable from absent rail records.

    Invalid datasets/wishlist propagate exceptions; UI must present error. No
    result from previous scope can be silently substituted on failure.
    """
    discovery = discovery if discovery is not None else build_exploration_discovery()
    checked = reconcile_scope(interests, scope, discovery, reset=reset)
    if checked["state"] != "ready":
        return {"policy_version": POLICY_VERSION, "state": checked["state"],
                "scope": checked["scope"], "pending_ids": checked["pending_ids"],
                "candidates": [], "complete_groups": [], "conditional_comparisons": [],
                "highlight_ids": [], "global_ranking": False, "official_plan_modified": False}
    matrix = build_recommendation_matrix(interests, checked["scope"]["destination_ids"],
                                         discovery=discovery, research=research, rail=rail,
                                         exploration=exploration, projection_options=projection_options)
    return {**evaluate_matrix(matrix, weights=weights), "scope": checked["scope"], "pending_ids": []}
