"""Evidence-aware base-change impact, never a TripPlan modification.

Only compare like-for-like fastest station-to-station time observations.
Missing destinations are NOT lost destinations; missing fares are NOT free.
The housing what-if uses two explicit manual assumptions, same duration,
budget and exchange rate on each side. Local outings and transport remain
unchanged and therefore a complete saving is never claimed.
"""
from __future__ import annotations

from math import isfinite

from functools import lru_cache
from evidence_query_model import get_rail_evidence
from rail_evidence_unified_model import load_rail_evidence, canonical_place
from rail_reference_projection_model import decorate_comparison
from base_explorer_model import load_exploration
from attractions_model import load_base_routes
from five_base_comparison_model import load_five_base_evidence
from trip01_supplemental_discovery import build_exploration_discovery
from base_scenario_model import base_options
from data_model import get_scenario
from unified_budget import resolve_french_budget, scenario_total


from destination_identity import canonical_destination_id as _canonical_destination


def destination_catalog() -> dict[str, str]:
    return {_canonical_destination(row["id"]):row["name"]
            for row in build_exploration_discovery()["destinations"]}


def planned_destinations(plan:dict)->list[str]:
    """Show selected destinations first, then clearly-marked research examples."""
    names=destination_catalog()
    selected=[_canonical_destination(city) for city in plan.get("packages",{})
              if _canonical_destination(city) in names]
    selected=list(dict.fromkeys(selected))
    if selected:
        return selected[:8]
    return [city for city in ("strasbourg","colmar","basel","freiburg","luxembourg")
            if city in names]


@lru_cache(maxsize=1)
def _rail_inputs():
    return load_rail_evidence(),load_exploration(),load_base_routes(),load_five_base_evidence()


def planning_route_references(base_id: str, destination_ids) -> dict:
    """Resolve a directed set of public destination keys once per operation.

    No cache or new policy: the individual API delegates to the same live
    projection. Original requested keys (including aliases) are retained.
    """
    from rail_pair_projection_model import pair_projection_row
    from rec06_base_research_model import current_projection_options
    requested = list(dict.fromkeys(destination_ids))
    if not requested:
        return {}
    origin = canonical_place(base_id)
    rail, exploration, _, _ = _rail_inputs()
    ids = list(dict.fromkeys(_canonical_destination(d) for d in requested))
    raw = {d: get_rail_evidence(origin, d, rail=rail, exploration=exploration) for d in ids}
    rows = [pair_projection_row(origin, d, raw[d]) for d in ids]
    cells = decorate_comparison({"rows": rows}, **current_projection_options())["cells"]
    from copy import deepcopy
    references = {d: _planning_reference(cells[origin, d], raw[d]) for d in ids}
    return {d: deepcopy(references[_canonical_destination(d)]) for d in requested}


def planning_route_reference(base_id: str, dest_id: str) -> dict:
    """Single-pair compatibility API; shared batch projection."""
    return planning_route_references(base_id, [dest_id])[dest_id]


def _planning_reference(cell, raw):
    from rec10_recommendation_policy import select_integral_option
    selected = cell["selected_duration"]
    integral = select_integral_option(cell)
    option = integral[1] if integral else None
    rail_selected = selected is not None and selected["reference_type"] == "rail_time"
    return {
        "category": cell["category"],
        # Keep the existing railway-only field; the integral option has its
        # own duration, and never contributes a train time.
        "minutes": selected["minutes"] if rail_selected else None,
        "source": selected["source_url"] if selected else cell.get("source_url"),
        "basis": selected["checked_at"] if selected else
                 (cell.get("gap_checked_at") or cell.get("checked_at") or raw.get("source_date")),
        "label": cell["label"], "status": cell["status"],
        "comparability": cell.get("comparability", "unknown"),
        "planning_usable": bool(rail_selected and selected["qualified"]),
        "integral_option": option,
        "selected_duration": selected,
        "valid_for_2027": False,
    }


def planning_reference_label(reference: dict) -> str:
    """The REC10 decision controls the label; no new quality score."""
    if reference.get("planning_usable"):
        return "Referência de pesquisa (ida): " + reference["label"] + "; não habilita agendamento automático."
    integral = reference.get("integral_option")
    if integral:
        selected = reference.get("selected_duration")
        if selected is not None:
            return (f"Opção integral: {integral['duration_min']} min; não comparável como mínimo "
                    "ferroviário; retorno e operação a verificar.")
        return f"Opção integral não ferroviária: {integral['duration_min']} min; retorno e operação a verificar."
    return "Pesquisa logística pendente: " + reference["label"] + "; não usar como duração de calendário."


def known_route(base_id:str,dest_id:str)->dict:
    """Historical base-change comparison; do not substitute live service durations.

    LOG01B shares live selection with UX503, not this older minimum/metadata
    comparison. Preserve the latter until a like-for-like migration is justified.
    """
    rail,exploration,legacy,study=_rail_inputs()
    origin,destination=canonical_place(base_id),canonical_place(dest_id)
    raw=get_rail_evidence(origin,destination,rail=rail,exploration=exploration)
    row={"base_id":origin,"destination_id":destination,
         "evidence_status":raw["status"],
         "minimum_oneway_min":raw["minimum_oneway_min"],
         "source_url":raw["source_url"]}
    cell=decorate_comparison({"rows":[row]})["cells"][(origin,destination)]
    historical=cell["category"]=="historical"
    obs=next((x for x in raw["observations"]
              if x.get("source_url")==raw["source_url"] and
              x.get("minimum_oneway_min")==raw["minimum_oneway_min"]),{}) if historical else {}
    source=raw["source_url"] if historical else cell.get("source_url")
    # Preserve metadata only from the exact selected observation, never mix sources.
    matching=[]
    for dataset,rows,origin_key,dest_key,time_key in (
        ("four_base_routes_2026",legacy["routes"],"base_id","destination_id","train_minutes_one_way"),
        ("five_base_operator_2026",study["verified_time_routes"],"base_id","destination_id","fastest_train_oneway_min"),
        ("exploration_bases_2027",exploration["routes"],"base_id","destination_id","train_minutes_oneway_min")):
        for item in rows:
            if (canonical_place(item[origin_key])==origin and canonical_place(item[dest_key])==destination
                and item.get(time_key)==cell["display_min"] and item.get("source_url")==source):
                matching.append((dataset,item))
    metadata=next((item for dataset,item in matching if dataset==raw["source_dataset"]),{})
    if not metadata and matching:
        metadata=matching[0][1]
    typical=raw["typical_oneway_min"] if historical else None
    if typical is None:
        typical=metadata.get("representative_minutes")
    return {"minutes":cell["display_min"],"fare":obs.get("fare_from_eur_person_oneway"),
            "source":raw["source_url"] if historical else cell.get("source_url"),
            "fare_condition":obs.get("fare_conditions"),
            "basis":raw["source_date"] if historical else
                (cell.get("gap_checked_at") or cell.get("checked_at")),
            "note":obs.get("notes") or cell.get("evidence_notes") or cell["label"],
            "return_verified":False,"representative_minutes":
                typical,
            "transfers":obs.get("transfers") if obs.get("transfers") is not None else metadata.get("transfers"),"operator":metadata.get("operator"),
            "origin_station":obs.get("origin_station") or metadata.get("origin_station") or metadata.get("departure_point"),
            "destination_station":obs.get("destination_station") or cell.get("arrival_station") or metadata.get("destination_station") or metadata.get("arrival_point"),
            "frequency_reference":metadata.get("frequency_reference"),
            "provenance":raw["source_dataset"] if historical else cell["display_basis"],
            "missing":obs.get("missing",[]),"category":cell["category"],
            "confidence":cell.get("confidence","unknown"),
            "comparability":cell.get("comparability","unknown"),
            "valid_for_2027":False}


SIMILARITY_THRESHOLD_MINUTES=15


def destination_impact(plan:dict,candidate:str,dest_ids:list[str])->list[dict]:
    all_bases={row["id"] for row in base_options(include_candidates=True)}
    official=plan["base_city"]
    if official not in all_bases or candidate not in all_bases:
        raise ValueError("Cidade-base desconhecida")
    names=destination_catalog()
    if (len(dest_ids)>25 or len({_canonical_destination(d) for d in dest_ids})!=len(dest_ids)
            or any(_canonical_destination(d) not in names for d in dest_ids)):
        raise ValueError("Destinos inválidos ou duplicados")
    rows=[]
    for supplied in dest_ids:
        dest=_canonical_destination(supplied)
        before,after=known_route(official,dest),known_route(candidate,dest)
        typical=(before.get("representative_minutes") is not None
                 and after.get("representative_minutes") is not None
                 and before["provenance"]==after["provenance"])
        a,b=(before["representative_minutes"],after["representative_minutes"]) if typical else (before["minutes"],after["minutes"])
        basis="representative" if typical else "fastest_reference"
        if "local" in (before["category"],after["category"]):
            status,delta,basis="Local",None,"local"
        elif a is None or b is None:
            status,delta,basis="Não pesquisado",None,"unavailable"
        elif "low" in (before["confidence"],after["confidence"]):
            status,delta,basis="Referência insuficiente",None,"indicative_only"
        else:
            delta=b-a
            status=("Melhorou" if delta<=-SIMILARITY_THRESHOLD_MINUTES else
                    "Piorou" if delta>=SIMILARITY_THRESHOLD_MINUTES else "Semelhante")
        rows.append({"destination_id":dest,"destination":names[dest],
                     "official_minutes":a,"candidate_minutes":b,
                     "official_fastest_minutes":before["minutes"],
                     "candidate_fastest_minutes":after["minutes"],
                     "comparison_basis":basis,
                     "official_category":before["category"],
                     "candidate_category":after["category"],
                     "official_confidence":before["confidence"],
                     "candidate_confidence":after["confidence"],
                     "delta_minutes":delta,"status":status,
                     "official_fare":before["fare"],
                     "candidate_fare":after["fare"],
                     "official_source":before["source"],
                     "candidate_source":after["source"],
                     "official_fare_condition":before["fare_condition"],
                     "candidate_fare_condition":after["fare_condition"],
                     "official_note":before["note"],
                     "candidate_note":after["note"],
                     "official_basis":before["basis"],
                     "candidate_basis":after["basis"],
                     "official_representative_minutes":before.get("representative_minutes"),
                     "candidate_representative_minutes":after.get("representative_minutes"),
                     "official_transfers":before.get("transfers"),
                     "candidate_transfers":after.get("transfers")})
    return rows


def impact_summary(rows:list[dict])->dict:
    keys={"Melhorou","Piorou","Semelhante","Não pesquisado","Local","Referência insuficiente"}
    return {key:sum(r["status"]==key for r in rows) for key in keys}


def comparable_rent_whatif(plan:dict,trip_data:dict,finance_live:bool,
                           official_eur_month:float|None,
                           candidate_eur_month:float|None,
                           french_days:int,fx:float)->dict:
    """Same assumptions, only two manual housing provisions vary.

    Return no delta when either rent quote is missing. Even with both, travel
    times, tickets, deposits and relocation remain unquoted. The result is
    NOT a defensible complete-trip cost comparison.
    """
    if (type(french_days) is not int or not 40<=french_days<=80 or
        not isinstance(fx,(int,float)) or not isfinite(fx) or fx<=0):
        raise ValueError("Premissas financeiras inválidas")
    if official_eur_month is None or candidate_eur_month is None:
        return {"known":False,"delta_brl":None,"official_total_brl":None,
                "candidate_total_brl":None,"provisional":True}
    if any(not isinstance(v,(int,float)) or not isfinite(v) or v<=0
           for v in (official_eur_month,candidate_eur_month)):
        raise ValueError("Os dois aluguéis devem ser positivos")
    scenario=get_scenario(trip_data,plan["budget_scenario"])
    french=resolve_french_budget(scenario,finance_live)
    params={"french_days":french_days,"outings_weekly":2,
            "outing_couple_eur":60,"fx_brl_per_eur":fx}
    original=scenario_total(scenario,french,**params,
                            rent_override_eur_month=official_eur_month)
    test=scenario_total(scenario,french,**params,
                        rent_override_eur_month=candidate_eur_month)
    return {"known":True,"delta_brl":round(test["total"]-original["total"],2),
            "official_total_brl":original["total"],
            "candidate_total_brl":test["total"],
            "provisional":True,
            "missing":["Bilhetes completos de ida/volta para 2027",
                       "Transporte inicial da Itália e retorno ao Brasil",
                       "Caução, taxas, limpeza e contrato",
                       "Diferenças reais na alimentação e passeios"]}
