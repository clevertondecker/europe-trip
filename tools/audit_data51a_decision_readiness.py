"""DATA51A: read-only public decision audit, not a recommendation policy.

Run from root: python -m tools.audit_data51a_decision_readiness
Use --format markdown for a compact human report; --paris-mandatory is a
separate public sensitivity scenario, never an edit of a saved plan.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from fractions import Fraction
from functools import partial
import json
import subprocess
from pathlib import Path

from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec08_economic_comparison_model import load_economic_sources
from rec12c_grouped_outings_model import recover_directed_references
from recommendation_scope_model import confirm_scope
from tools.audit_rec12_recommendations import MUST, INTERESTED, example_scope, gate_diagnostics
from tools.candidate_coverage_audit import CORE_DESTINATIONS, audit_candidates
from tools.audit_rec12d_evidence import audit as audit_directed
from trip01_supplemental_discovery import build_exploration_discovery
from evidence_validation import is_https_url
from destination_identity import canonical_destination_id


HISTORICAL_BASELINE = {"source": "docs/audits/DATA50A_UNBIASED_BASE_SCREENING.md",
    "run": "47679161356", "job": "146176010438", "base_count": 34, "complete": 6,
    "base_ids": "aachen angers annecy arlon arras baden_baden belfort besancon colmar dijon esch freiburg haguenau karlsruhe kehl le_mans liege lille lorrach luxembourg_city metz mulhouse namur nancy offenburg reims rennes saarbrucken saint_louis saverne selestat strasbourg thionville trier".split(),
    "core_ids": "basel freiburg interlaken obernai paris strasbourg vianden".split(),
    "scope_ids": "amsterdam basel belfort colmar freiburg haut_koenigsbourg interlaken lauterbrunnen obernai paris riquewihr strasbourg vianden".split(),
    "must_ids": ("interlaken", "obernai", "strasbourg"),
    "requirements_total": 340, "core_pairs_total": 238, "scope_occurrences": 442,
    "missing": {"core_route": 36, "housing_price_reference": 16,
                "remote_work_context": 11, "city_specific_daily_cost_reference": 7}}
DIMENSIONS = ("housing_price_reference", "remote_work_context", "city_specific_daily_cost_reference")


def public_scope(discovery, paris_mandatory=False):
    interests, scope = example_scope(discovery)
    if paris_mandatory:
        entries = tuple((key, "must_visit", "must_visit", planned) if key == "paris"
                        else (key, priority, original, planned)
                        for key, priority, original, planned in interests.entries)
        interests = replace(interests, entries=entries)
        scope = confirm_scope(interests, list(scope["destination_ids"]), discovery)
    return interests, scope


def baseline_summary(screening):
    m = screening["minimum_screening"]
    rows = screening["bases"]
    n = len(rows)
    kinds = Counter(t["kind"] for t in m["research_tasks"])
    keys = {(t["base_id"], t["kind"], t.get("destination_id")) for t in m["research_tasks"]}
    if len(keys) != len(m["research_tasks"]) or set(kinds) - {"core_route", *DIMENSIONS}:
        raise ValueError("Inconsistent canonical baseline tasks")
    total = m["core_pairs_total"] + n * len(DIMENSIONS)
    if kinds["core_route"] != m["core_pairs_missing"]:
        raise ValueError("Inconsistent core coverage")
    return {"base_count": n, "base_ids": sorted(r["base_id"] for r in rows),
            "core_destination_ids": m["core_destination_ids"],
            "requirements_total": total, "requirements_met": total - len(keys),
            "requirements_pending": len(keys), "pending_by_kind": {k: kinds[k] for k in ("core_route", *DIMENSIONS)},
            "core_pairs_total": m["core_pairs_total"], "core_pairs_met": m["core_pairs_total"]-m["core_pairs_missing"],
            "reference_cities": {k: n-kinds[k] for k in DIMENSIONS},
            "baseline_complete_ids": m["baseline_complete_ids"], "baseline_pending_ids": m["baseline_pending_ids"],
            "assessed_occurrences": sum(r["assessed"]["numerator"] for r in rows),
            "scope_occurrences": sum(r["assessed"]["denominator"] for r in rows),
            "mandatory_pending_occurrences": sum(len(r["must_pending_ids"]) for r in rows),
            "categories": dict(Counter(r["rec10_category"] for r in rows)),
            "formal_comparison_allowed": screening["selective_deepening_allowed"]}


def historical_comparison(baseline, priorities):
    old = HISTORICAL_BASELINE
    expected = {d: "must_visit" if d in old["must_ids"] else "interested" for d in old["scope_ids"]}
    if (priorities != expected or baseline.get("base_count") != old["base_count"]
            or baseline.get("base_ids") != sorted(old["base_ids"])
            or sorted(baseline.get("core_destination_ids", [])) != sorted(old["core_ids"])
            or any(baseline.get(k) != old[k] for k in ("requirements_total", "core_pairs_total", "scope_occurrences"))
            or set(baseline.get("pending_by_kind", {})) != set(old["missing"])):
        return {"status": "not_equivalent_scope", "historical": deepcopy(old)}
    # Same documented DATA46B baseline definition and exact historical cohort;
    # not a replay of the earlier source snapshot.
    return {"status": "documented_aggregate_same_public_scope", "source": old["source"], "run": old["run"], "job": old["job"],
            "pending_before": sum(old["missing"].values()), "pending_after": baseline["requirements_pending"],
            "pending_delta_by_kind": {k: baseline["pending_by_kind"][k]-v for k,v in old["missing"].items()},
            "complete_before": old["complete"], "complete_after": len(baseline["baseline_complete_ids"]),
            "limitation": "Aggregate comparison only; no exact historical city or pair membership claimed."}


def _pair(origin, destination):
    return canonical_destination_id(origin), canonical_destination_id(destination)


def _canonical_key(batch, item):
    # DATA47D has different kinds for baseline dimensions and deeper costs.
    topic = (canonical_destination_id(item["destination_id"]) if item.get("destination_id") is not None
             else item.get("component"))
    return (canonical_destination_id(item["base_id"]), item.get("kind", batch["kind"]), topic)


def research_queue(screening, directed):
    """Retain DATA47D tasks and attach directed overlap, not a second gap count."""
    batches = deepcopy(screening["decision_sufficiency"]["research_batches"])
    locations = {}
    keys = set()
    for index, batch in enumerate(batches):
        batch["batch_id"] = f"data47d-{index+1:03d}"
        batch["origin"] = "DATA47D"
        batch["directed_context"] = []
        for item in batch["items"]:
            key = _canonical_key(batch, item)
            if key in keys:
                raise ValueError("Duplicate canonical research item")
            keys.add(key)
            if batch["kind"] == "route":
                locations[_pair(item["base_id"], item["destination_id"])] = index
    # References distinguish internal versus non-internal semantics, even if
    # both refer to the same ordered city pair.
    ref_index = defaultdict(list)
    for ref in directed["references"]:
        ref_index[_pair(ref["origin_id"], ref["destination_id"])].append(ref)
    gap_keys = set()
    residual = []
    conditional = []
    deferred = {_pair(r["base_id"], g["destination_id"]) for r in screening["bases"] for g in r["gaps"]} - set(locations)
    for gap in directed["research_gaps"]:
        pair = _pair(gap["origin_id"], gap["destination_id"])
        if pair in gap_keys:
            raise ValueError("Duplicate REC12D1 directed gap")
        gap_keys.add(pair)
        refs = ref_index[pair]
        sources = sorted({url for ref in refs for url in (
            ref.get("source_url"), (ref.get("corridor_context") or {}).get("source_url"),
            *ref.get("documentary_sources", [])) if is_https_url(url)})
        detail = {**deepcopy(gap), "sources": sources,
                  "reference_statuses": [{"internal_context_allowed": r["internal_context_allowed"],
                                          "status": r["status"]} for r in refs],
                  "canonical_route_deferred": pair in deferred,
                  "acceptance": "Qualificar a direção, estações, semântica e fonte; contexto não fecha lacuna."}
        if pair in locations:
            batches[locations[pair]]["directed_context"].append(detail)
            continue
        # Editorial order for newly surfaced directed work only. Never promote
        # a base, infer a marginal gain, or change DATA47D priority.
        critical = bool(gap["competitive_bases"] and (gap["includes_imperdível"] or
                        len(gap["competitive_bases"]) > 1))
        relevant = bool(gap["competitive_bases"] or gap["includes_imperdível"])
        # A deferred canonical task cannot be silently reactivated by the
        # directional audit; keep even shared occurrences visible for review.
        conditioned = pair in deferred or not relevant
        item = {**detail, "origin": "REC12D1",
                "editorial_priority": "P1" if critical else "P2" if relevant else "P3",
                "execution_status": "conditional" if conditioned else "research_now",
                "priority_reason": ("Competitive bases and mandatory/shared connection." if critical
                                    else "Competitive or mandatory scope." if relevant else "Complementary scope."),
                "decision": "Esclarecer retorno/conexão ou cobertura direcional; não confirmar passeio.",
                "dependency": ("DATA47D adiou a rota; requer revisão explícita do escopo." if pair in deferred
                               else "Sem sinal competitivo ou imperdível; reavaliar após pesquisas prioritárias." if conditioned
                               else "Comparabilidade semântica e calendário ainda exigem validação.")}
        (conditional if conditioned else residual).append(item)
    def order(g):
        return (g["editorial_priority"], -len(g["competitive_bases"]),
                -int(g["includes_imperdível"]), -len(g["affected_bases"]),
                g["origin_id"], g["destination_id"])
    residual.sort(key=order)
    conditional.sort(key=order)
    for batch in batches:
        batch["directed_context"].sort(key=lambda g: (g["origin_id"],g["destination_id"]))
        batch["decision"] = {"route":"Esclarecer cobertura/qualificação no escopo.",
            "stay":"Comparar condições de estadia e trabalho remoto.",
            "daily_cost":"Qualificar referência local de alimentação.",
            "cost":"Qualificar rubrica econômica no mesmo cenário."}[batch["kind"]]
        batch["acceptance"] = "Resolver cada item pelo contrato original; registrar fonte, escopo e resultado individual."
    linked = sum(len(b["directed_context"]) for b in batches)
    if linked + len(residual) + len(conditional) != len(gap_keys):
        raise ValueError("Directed gap conservation failure")
    if len(keys) != screening["decision_sufficiency"]["gap_counts"]["research_now"]:
        raise ValueError("DATA47D executable gap conservation failure")
    return {"canonical_batches": batches, "directed_only_batches": residual,
            "conditional_directed_batches": conditional,
            "canonical_items": len(keys), "directed_pairs": len(gap_keys),
            "linked_directed_pairs": linked, "unlinked_directed_pairs": len(residual)+len(conditional),
            "executable_directed_pairs": len(residual), "conditional_directed_pairs": len(conditional),
            "limitation": "Separate counts: a directional investigation can address several canonical gaps or vice versa. Not research effort."}


def rec12d2_gate(directed):
    # The existing audit has not established compatible totals for any strategy.
    # A complete group alone says nothing about the individual counterpart.
    candidates = [{"base_id":g["base_id"], "group":g["group"], "strategy":g["strategy"],
                   "destination_ids":g["destination_ids"], "grouped_gate":g["comparison_gate"],
                   "individual_gate":g["individual_comparison_gate"],
                   "grouped_statuses":g["statuses"], "individual_statuses":g["individual_statuses"]}
                  for g in directed["groups"]]
    possible = [g for g in candidates if g["grouped_gate"] == g["individual_gate"] == "semantic_review_required"]
    blockers = Counter((g["grouped_gate"],g["individual_gate"]) for g in candidates)
    return {"recommendation": "semantic_pilot_only" if possible else "defer_targeted_research",
            "semantic_review_candidates": len(possible), "candidates": possible,
            "hypothesis_diagnostics": candidates,
            "paired_gate_counts": [{"grouped_gate":a,"individual_gate":b,"count":n}
                                   for (a,b),n in sorted(blockers.items())],
            "group_count": len(directed["groups"]),
            "documentary_complete": directed["groups_without_missing_documentation"],
            "all_selected_or_recovered": directed["groups_with_all_selected_or_recovered"],
            "comparison_assessment": directed["comparison_assessment"],
            "implementation_authorized": False,
            "reason": "No demonstrated compatible individual/grouped totals in REC12D1; validate both strategies, direction, stations and duration semantics first."}


def consolidate(result, screening, directed, *, revision, priorities):
    bases = {c["base_id"]: c for c in result["candidates"]}
    rows = screening["bases"]
    if (len(bases) != len(rows) or set(bases) != {r["base_id"] for r in rows}
            or set(screening["scope"]) != set(priorities)
            or directed["base_count"] != len(bases) or directed["destination_count"] != len(priorities)):
        raise ValueError("Audit inputs do not share the same scope")
    canonical_bases = {canonical_destination_id(base):base for base in bases}
    if len(canonical_bases) != len(bases):
        raise ValueError("Ambiguous canonical base identity")
    directional_rows = defaultdict(list)
    strategy_keys = set()
    for row in directed["rows"]:
        key = canonical_destination_id(row["base_id"])
        strategy_key = (key,row["strategy"])
        if key not in canonical_bases or strategy_key in strategy_keys:
            raise ValueError("Unexpected or duplicate directed base strategy")
        strategy_keys.add(strategy_key)
        directional_rows[canonical_bases[key]].append(row)
    if strategy_keys != {(key,s) for key in canonical_bases for s in ("individual","grouped","reverse")}:
        raise ValueError("Missing directed base rows")
    groups = defaultdict(list)
    diagnostics = []
    for row in rows:
        base = row["base_id"]
        q = bases[base]["qualification"]
        if row["rec10_category"] != q["category"]:
            raise ValueError("Recommendation category mismatch")
        signal = row["observed_logistics_signal"]
        groups[signal].append(base)
        if row["sensitivity"]["could_change_recommended_proximity_or_coverage"]:
            groups["collective_route_bound"].append(base)
        if (row["minimum_screening"]["ready_for_deeper_comparison"] or row["previously_preferred"]
                or signal in ("competitive_logistics", "potentially_competitive")):
            groups["economic_exploration_allowed"].append(base)
        diagnostics.append({"base_id":base, "gate_diagnostics":gate_diagnostics(q),
            "directed_base_id":canonical_destination_id(base),
            "directed_strategies":directional_rows[base],
            "qualified_rail_count":len(q["rail_ids"]), "local_count":len(q["local_ids"]),
            "integral_other_count":len(q["integral_other_minutes"])})
    baseline = baseline_summary(screening)
    return {"revision":revision, "scope":{"priorities":priorities, "public_example":True,
                "economic_basket":screening["economic_basket"]},
            "baseline":baseline, "historical_baseline_comparison":historical_comparison(baseline,priorities),
            "screening":screening, "base_diagnostics":diagnostics,
            "investigation_groups":{k:sorted(v) for k,v in sorted(groups.items())},
            "directed":directed, "queue":research_queue(screening,directed),
            "rec12d2_gate":rec12d2_gate(directed),
            "ranking_modified":False,"finalists_selected":False,"official_plan_modified":False,
            "limitations":["Public reproducible scope, not the user's private wishlist.",
                "Collective bounds are not individual route impacts. Reference counts are not independent property counts.",
                "Baseline documentary readiness is not remote-work suitability, a confirmed booking or comparable full cost.",
                "Use DATA47D blockers and scenario dependencies separately from research batches.",
                "No current service, availability or prices for 2027 are confirmed."]}


def run_audit(*, revision, paris_mandatory=False):
    discovery = build_exploration_discovery()
    interests, scope = public_scope(discovery, paris_mandatory)
    priorities = dict(scope["snapshot"]["items"])
    research = load_research(include_candidates=True)
    sources = load_economic_sources(research)
    options = {"rec06_overlay":sources["rec06"]}
    result = recommend_bases(interests,scope,discovery=discovery,research=research,projection_options=options)
    candidates = {c["base_id"]:c for c in result["candidates"]}
    ids = [d["id"] for d in result["destinations"]]
    screening = audit_candidates(candidates,ids,research,
        must_visit_ids=tuple(sorted(d for d,p in priorities.items() if p=="must_visit")),
        sources=sources,include_stay_details=True)
    directed = audit_directed(result, lookup=partial(recover_directed_references,projection_options=options))
    return consolidate(result,screening,directed,revision=revision,priorities=priorities)


def summary(report):
    """Compact CI output; full detail is available from the JSON CLI."""
    baseline=report["baseline"]
    directed=report["directed"]
    return {"revision":report["revision"],"scope":report["scope"],"baseline":baseline,
            "historical_baseline_comparison":report["historical_baseline_comparison"],
            "investigation_groups":report["investigation_groups"],
            "cities":[{"base_id":r["base_id"],"category":r["rec10_category"],
                       "assessed":r["assessed"],"must_pending":r["must_pending_ids"],
                       "missing_dimensions":r["minimum_screening"]["missing_reference_dimensions"],
                       "housing_references":r["economics_and_stay"]["housing_price_reference_count"]}
                      for r in report["screening"]["bases"]],
            "data47d_gap_counts":report["screening"]["decision_sufficiency"]["gap_counts"],
            "shared_blockers":report["screening"]["decision_sufficiency"]["shared_blockers"],
            "directed":{k:directed[k] for k in ("unique_pairs","outside_matrix_queries","outside_matrix_statuses",
                        "contextual_directed_pairs","comparison_gate_counts","groups_without_missing_documentation",
                        "groups_with_all_selected_or_recovered")},
            "queue_counts":{k:v for k,v in report["queue"].items() if isinstance(v,int)},
            "first_canonical_batches":[{k:b[k] for k in ("batch_id","kind","topic_id","priority","action")}
                                       for b in report["queue"]["canonical_batches"][:10]],
            "first_stay_batches":[{"batch_id":b["batch_id"],"priority":b["priority"],"base_ids":sorted({i["base_id"] for i in b["items"]}),
                                   "item_kinds":sorted({i.get("component",i.get("kind","stay")) for i in b["items"]})}
                                  for b in [x for x in report["queue"]["canonical_batches"] if x["kind"]=="stay"][:10]],
            "scenario_dependencies":report["screening"]["decision_sufficiency"]["visit_scenario_affected_components"],
            "first_directed_batches":[{k:b[k] for k in ("origin_id","destination_id","editorial_priority","affected_bases")}
                                      for b in report["queue"]["directed_only_batches"][:10]],
            "rec12d2_gate":{k:v for k,v in report["rec12d2_gate"].items() if k!="hypothesis_diagnostics"}}


def markdown(report):
    b=report["baseline"]
    rows=report["screening"]["bases"]
    names={row["base_id"]:row["name"] for row in rows}
    queue=report["queue"]
    suff=report["screening"]["decision_sufficiency"]
    lines=["# DATA51A — auditoria de suficiência", "", "Revisão: "+report["revision"],
           "", "Cesta pública: "+", ".join(f"{d} ({p})" for d,p in sorted(report["scope"]["priorities"].items())),
           "", f'Requisitos mínimos: {b["requirements_met"]}/{b["requirements_total"]}; cidades completas: {len(b["baseline_complete_ids"])}/{b["base_count"]}.',
           f'Ocorrências REC12B avaliadas: {b["assessed_occurrences"]}/{b["scope_occurrences"]}; imperdíveis pendentes: {b["mandatory_pending_occurrences"]}.',
           "", "| Cidade | REC12B | Avaliados | Imperdíveis pendentes | Dimensões pendentes |",
           "|---|---|---:|---|---|"]
    for row in rows:
        lines.append(f'| {row["name"]} | {row["rec10_category"]} | {row["assessed"]["numerator"]}/{row["assessed"]["denominator"]} | '
                     + (", ".join(row["must_pending_ids"]) or "—") + " | "
                     + (", ".join(row["minimum_screening"]["missing_reference_dimensions"]) or "—") + " |")
    labels={"competitive_logistics":"Logística competitiva",
            "potentially_competitive":"Logística promissora",
            "collective_route_bound":"Qualificação pode mudar com lacunas coletivas",
            "documented_logistics_disadvantage":"Desvantagem logística documentada",
            "indeterminate":"Logística indeterminada",
            "economic_exploration_allowed":"Investigação econômica permitida"}
    lines.extend(["","## Onde aprofundar (não são finalistas)",""])
    for key,label in labels.items():
        ids=report["investigation_groups"].get(key,[])
        lines.append(f'- **{label} ({len(ids)}):** '+(", ".join(names[x] for x in ids) or "Nenhuma"))
    lines.extend(["","Os grupos podem se sobrepor; limites coletivos não demonstram impacto de uma rota isolada.",
                  "", "## Comparabilidade econômica e bloqueios", ""])
    historical=report["historical_baseline_comparison"]
    if historical["status"]=="documented_aggregate_same_public_scope":
        lines.append(f'- Baseline histórica (DATA50A): {historical["pending_before"]} → {historical["pending_after"]} pendências; '
                     f'{historical["complete_before"]} → {historical["complete_after"]} cidades completas. Mesmo conjunto e critérios; não atribui ganho a um PR isolado.')
    else:
        lines.append("- DATA50A histórica não tem escopo equivalente; não calcular delta.")
    for kind,count in b["reference_cities"].items():
        lines.append(f'- {kind}: {count}/{b["base_count"]} cidades com referência mínima.')
    economics=[row["economics_and_stay"] for row in rows]
    for label,field in (("Faixa de custo integral documentada","complete_cost_range_brl"),
                        ("Faixa de moradia com requisitos anunciados","work_ready_expense_range_brl")):
        lines.append(f'- {label}: {sum(e[field] is not None for e in economics)}/{b["base_count"]}.')
    lines.append(f'- Trabalho remoto para duas pessoas verificado: {sum(e["two_person_remote_work_verified"] for e in economics)}/{b["base_count"]}.')
    for blocker in suff["shared_blockers"]:
        affected=blocker["affected_components_by_base"]
        components=sorted({component for values in affected.values() for component in values})
        lines.append(f'- Bloqueio de dados {blocker["reason"]}: {len(affected)} cidades; {", ".join(components)}. Não é fila de coleta.')
    scenario=suff["visit_scenario_affected_components"]
    lines.append(f'- Dependência de cenário de visitas: {len(scenario)} cidades. Confirmar datas/agrupamento antes de cotar componentes dependentes.')
    lines.append("- Disponibilidade, termos de contratação e condições reais de trabalho em 2027 exigem confirmação posterior.")
    lines.extend(["","## Pesquisa DATA47D (ordem canônica)",""])
    for batch in queue["canonical_batches"][:10]:
        lines.append(f'- {batch["batch_id"]} · {batch["priority"]} · {batch["kind"]}/{batch["topic_id"]} · {len(batch["items"])} itens · {batch["action"]}')
    lines.extend(["","## Hospedagem e trabalho remoto — próximos lotes DATA51B",""])
    stay=[batch for batch in queue["canonical_batches"] if batch["kind"]=="stay"]
    for batch in stay[:10]:
        affected=sorted({i["base_id"] for i in batch["items"]})
        kinds=sorted({i.get("component",i.get("kind","stay")) for i in batch["items"]})
        lines.append(f'- {batch["batch_id"]} · {batch["priority"]} · '+", ".join(names[x] for x in affected)+": "+", ".join(kinds))
    lines.append(f"Exibidos até 10 de {len(stay)} lotes de estadia, mantendo a ordem DATA47D.")
    lines.extend(["","## Pesquisa direcional executável — próximos lotes DATA51C",""])
    for gap in queue["directed_only_batches"][:10]:
        lines.append(f'- {gap["editorial_priority"]} · {gap["origin_id"]} → {gap["destination_id"]} · {len(gap["affected_bases"])} bases')
    lines.extend(["",f'{queue["executable_directed_pairs"]} pares residuais executáveis; {queue["linked_directed_pairs"]} já associados a lotes DATA47D.',
                  "", "## Investigações condicionadas ou adiadas", "",
                  f'DATA47D: {suff["gap_counts"]["deferred_research"]} lacunas adiadas. REC12D1: {queue["conditional_directed_pairs"]} pares condicionados (contagens não aditivas).'])
    for gap in queue["conditional_directed_batches"][:5]:
        lines.append(f'- {gap["origin_id"]} → {gap["destination_id"]}: {gap["dependency"]}')
    gate=report["rec12d2_gate"]
    lines.extend(["","## Gate REC12D2","",f'{gate["recommendation"]}: {gate["reason"]}',
                  f'{gate["semantic_review_candidates"]}/{gate["group_count"]} hipóteses sem bloqueio documental em ambas as estratégias.'])
    for counts in gate["paired_gate_counts"]:
        lines.append(f'- Agrupado: {counts["grouped_gate"]}; individual: {counts["individual_gate"]} — {counts["count"]} hipóteses.')
    for candidate in gate["candidates"]:
        lines.append(f'- Piloto: {candidate["base_id"]} · {candidate["group"]} · {candidate["strategy"]} (sem confirmação semântica).')
    lines.extend(["", "## Limitações", "", *("- "+x for x in report["limitations"]),
                  "", "Consultar JSON integral para fontes, condições, bloqueios e todos os lotes."])
    return "\n".join(lines)+"\n"


def _json_default(value):
    if isinstance(value,(Decimal,Fraction)):
        return str(value)
    if isinstance(value,(date,datetime)):
        return value.isoformat()
    if isinstance(value,(set,frozenset)):
        return sorted(value)
    raise TypeError(f"Unsupported audit value: {type(value).__name__}")


def encode(report):
    return json.dumps(report,ensure_ascii=False,sort_keys=True,allow_nan=False,default=_json_default)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format",choices=("json","markdown","summary"),default="json")
    parser.add_argument("--paris-mandatory",action="store_true")
    args=parser.parse_args()
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=Path(__file__).resolve().parents[1],text=True).strip()
    report=run_audit(revision=revision,paris_mandatory=args.paris_mandatory)
    print(markdown(report) if args.format=="markdown" else encode(summary(report) if args.format=="summary" else report))


if __name__ == "__main__":
    main()
