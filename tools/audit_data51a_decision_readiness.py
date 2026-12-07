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


HISTORICAL_BASELINE = {"source": "docs/audits/DATA50A_UNBIASED_BASE_SCREENING.md",
    "run": "47679161356", "base_count": 34, "complete": 6,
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
    return {"base_count": n, "core_destination_ids": m["core_destination_ids"],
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
    expected = {**dict.fromkeys(MUST, "must_visit"), **dict.fromkeys(INTERESTED, "interested")}
    if (priorities != expected or baseline["base_count"] != HISTORICAL_BASELINE["base_count"]
            or set(baseline["core_destination_ids"]) != set(CORE_DESTINATIONS) | set(MUST)):
        return {"status": "not_equivalent_scope"}
    # Documented aggregate, not an exact historical source replay.
    old = HISTORICAL_BASELINE
    return {"status": "documented_aggregate_same_public_scope", "source": old["source"], "run": old["run"],
            "pending_before": sum(old["missing"].values()), "pending_after": baseline["requirements_pending"],
            "pending_delta_by_kind": {k: baseline["pending_by_kind"][k]-v for k,v in old["missing"].items()},
            "complete_before": old["complete"], "complete_after": len(baseline["baseline_complete_ids"]),
            "limitation": "Aggregate comparison only; no exact historical city or pair membership claimed."}


def _canonical_key(batch, item):
    # DATA47D has different kinds for baseline dimensions and deeper costs.
    return (item["base_id"], item.get("kind", batch["kind"]),
            item.get("destination_id", item.get("component")))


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
                locations[(item["base_id"], item["destination_id"])] = index
    # References distinguish internal versus non-internal semantics, even if
    # both refer to the same ordered city pair.
    ref_index = defaultdict(list)
    for ref in directed["references"]:
        ref_index[(ref["origin_id"], ref["destination_id"])].append(ref)
    gap_keys = set()
    residual = []
    deferred = {(r["base_id"], g["destination_id"]) for r in screening["bases"] for g in r["gaps"]} - set(locations)
    for gap in directed["research_gaps"]:
        pair = gap["origin_id"], gap["destination_id"]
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
        residual.append({**detail, "origin": "REC12D1", "editorial_priority":
                         "P1" if critical else "P2" if relevant else "P3",
                         "decision": "Esclarecer retorno/conexão ou cobertura direcional; não confirmar passeio.",
                         "dependency": "Comparabilidade semântica e calendário ainda exigem validação."})
    residual.sort(key=lambda g: (g["editorial_priority"], -len(g["competitive_bases"]),
                  -int(g["includes_imperdível"]), -len(g["affected_bases"]),
                  g["origin_id"], g["destination_id"]))
    for batch in batches:
        batch["directed_context"].sort(key=lambda g: (g["origin_id"],g["destination_id"]))
        batch["decision"] = {"route":"Esclarecer cobertura/qualificação no escopo.",
            "stay":"Comparar condições de estadia e trabalho remoto.",
            "daily_cost":"Qualificar referência local de alimentação.",
            "cost":"Qualificar rubrica econômica no mesmo cenário."}[batch["kind"]]
        batch["acceptance"] = "Resolver cada item pelo contrato original; registrar fonte, escopo e resultado individual."
    linked = sum(len(b["directed_context"]) for b in batches)
    if linked + len(residual) != len(gap_keys):
        raise ValueError("Directed gap conservation failure")
    if len(keys) != screening["decision_sufficiency"]["gap_counts"]["research_now"]:
        raise ValueError("DATA47D executable gap conservation failure")
    return {"canonical_batches": batches, "directed_only_batches": residual,
            "canonical_items": len(keys), "directed_pairs": len(gap_keys),
            "linked_directed_pairs": linked, "unlinked_directed_pairs": len(residual),
            "limitation": "Separate counts: a directional investigation can address several canonical gaps or vice versa. Not research effort."}


def rec12d2_gate(directed):
    # The existing audit has not established compatible totals for any strategy.
    # A complete group alone says nothing about the individual counterpart.
    possible = [g for g in directed["groups"] if g["comparison_gate"] == "semantic_review_required"]
    return {"recommendation": "semantic_pilot_only" if possible else "defer_targeted_research",
            "semantic_review_candidates": len(possible), "group_count": len(directed["groups"]),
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
    directional_rows = defaultdict(list)
    for row in directed["rows"]:
        directional_rows[row["base_id"]].append(row)
    if set(directional_rows) != set(bases):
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
            "first_directed_batches":[{k:b[k] for k in ("origin_id","destination_id","editorial_priority","affected_bases")}
                                      for b in report["queue"]["directed_only_batches"][:10]],
            "rec12d2_gate":report["rec12d2_gate"]}


def markdown(report):
    b=report["baseline"]
    lines=["# DATA51A — auditoria de suficiência", "", f'Revisão: `{report["revision"]}`.',
           "", "Cesta pública: "+", ".join(f"{d} ({p})" for d,p in sorted(report["scope"]["priorities"].items())),
           "", f'Requisitos mínimos: {b["requirements_met"]}/{b["requirements_total"]}; cidades completas: {len(b["baseline_complete_ids"])}/{b["base_count"]}.',
           f'Ocorrências REC12B avaliadas: {b["assessed_occurrences"]}/{b["scope_occurrences"]}; imperdíveis pendentes: {b["mandatory_pending_occurrences"]}.',
           "", "| Cidade | REC12B | Avaliados | Imperdíveis pendentes | Dimensões pendentes |",
           "|---|---|---:|---|---|"]
    for r in report["screening"]["bases"]:
        lines.append(f'| {r["name"]} | {r["rec10_category"]} | {r["assessed"]["numerator"]}/{r["assessed"]["denominator"]} | '
                     + (", ".join(r["must_pending_ids"]) or "—") + " | "
                     + (", ".join(r["minimum_screening"]["missing_reference_dimensions"]) or "—") + " |")
    lines.extend(["","## Pesquisa DATA47D (ordem canônica)",""])
    for batch in report["queue"]["canonical_batches"][:10]:
        lines.append(f'- {batch["batch_id"]} · {batch["priority"]} · {batch["kind"]}/{batch["topic_id"]} · {len(batch["items"])} itens · {batch["action"]}')
    lines.extend(["","## Pesquisa direcional residual (ordem editorial)",""])
    for gap in report["queue"]["directed_only_batches"][:10]:
        lines.append(f'- {gap["editorial_priority"]} · {gap["origin_id"]} → {gap["destination_id"]} · {len(gap["affected_bases"])} bases')
    gate=report["rec12d2_gate"]
    lines.extend(["","## Gate REC12D2","",f'{gate["recommendation"]}: {gate["reason"]}',
                  "", "## Limitações", "", *("- "+x for x in report["limitations"]),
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
