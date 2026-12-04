"""Bounded, deterministic draft calendar optimization; never commits a proposal."""
from __future__ import annotations
from datetime import date
from calendar_model import calendar_plan
from attractions_model import route_for,route_consultation,provisional_day_input
from trip_plan_model import validate_plan

def available_days(plan):
    days=calendar_plan(date.fromisoformat(plan["departure_date"]),plan["total_days"],
                       plan["italy_days"],plan["vacation_days"],plan["setup_days"])
    return [d for d in days if d["stage"]=="França" and d["activity"]!="Instalação"
            and "Trabalho remoto" not in d["activity"]]

def propose_schedule(plan,attractions,routes,profile="balanced",max_variants=3,*,
                     use_research_references=False,include_unresolved_only=False,weekend_groups=None):
    """Heuristic: prioritize verified short rail, vacation for long/Alps.

    Unknown connections remain unresolved rather than placed optimistically.
    """
    validate_plan(plan)
    if profile not in {"balanced","economy","experience"}:raise ValueError("profile")
    if not plan["packages"]:
        return []
    by_dest={d["id"]:d for d in attractions["destinations"]}
    from ux48_weekend_groups_model import planning_constraints
    from destination_identity import outing_destination_id
    grouped,blocked_dates=planning_constraints(weekend_groups,plan,attractions)
    days=available_days(plan)
    taken=set(plan.get("assignments",{}))|blocked_dates
    eligible=[x for x in days if x["date"] not in taken]
    jobs=[]
    unresolved=[]
    research_inputs={}
    refs={}
    if use_research_references:
        from base_change_model import planning_route_references
        refs=planning_route_references(plan["base_city"],[d for d in plan["packages"] if d in by_dest])
    for dest, ids in plan["packages"].items():
        if dest in plan["assignments"].values():continue
        if outing_destination_id(dest) in grouped:
            unresolved.append({"destination":dest,"reason":"Organize este destino na viagem agrupada."})
            continue
        if dest not in by_dest:
            unresolved.append({"destination":dest,"reason":"Destino desconhecido"})
            continue
        if by_dest[dest]["kind"]=="overnight":
            unresolved.append({"destination":dest,"reason":"Pernoite e conexões não verificados"})
            continue
        route=(route_for(routes,plan["base_city"],dest,reference_resolver=lambda b,d:refs[d])
               if use_research_references else route_for(routes,plan["base_city"],dest))
        length=sum(a["visit_minutes"] for a in attractions["attractions"] if a["id"] in ids)
        if use_research_references:
            insight=provisional_day_input(route_consultation(route,reference=refs[dest]),length)
            if not insight["eligible"]:
                unresolved.append({"destination":dest,"reason":insight["reason"]})
                continue
            research_inputs[dest]=insight
            oneway,is_local=insight["minutes"],insight["local"]
        else:
            oneway=route["train_minutes_one_way"]
            is_local=route.get("mode") == "local"
            if not is_local and (type(oneway) is not int or oneway<=0):
                unresolved.append({"destination":dest,"reason":"Tempo de deslocamento não verificado"})
                continue
        if length>7*60:
            unresolved.append({"destination":dest,"reason":"Tempo dentro das atrações superior a 7h"})
            continue
        # A zero here is strictly a rail sorting penalty for a local outing,
        # never an estimate of walking / urban travel.
        jobs.append((dest,0 if is_local else oneway))
    # Stable deterministic sort; optional priorities cannot remove mandatory selections.
    if profile=="economy": jobs.sort(key=lambda x:(x[1],x[0]))
    elif profile=="experience":jobs.sort(key=lambda x:(-x[1],x[0]))
    else:jobs.sort(key=lambda x:(x[1]>70,x[1],x[0]))
    proposals=[]
    for variant in range(min(max_variants,3)):
        mapping=dict(plan.get("assignments",{}))
        reserved=set(mapping)
        placed=[]
        variant_unresolved=list(unresolved)
        for dest,minutes in jobs:
            # Early vacation for longer outings, weekend otherwise, never a workday.
            options=sorted([d for d in eligible if d["date"] not in reserved],
                key=lambda d: (0 if (minutes>70 and "Férias" in d["activity"]) or
                         (minutes<=70 and "Fim de semana" in d["activity"]) else 1,
                         d["date"]))
            if variant==1:options=list(reversed(options))
            if variant==2:options=sorted(options,key=lambda d:(abs(d["day"]-30),d["date"]))
            if not options:
                variant_unresolved.append({"destination":dest,"reason":"Sem dia livre suficiente"})
                continue
            selected=options[0]
            mapping[selected["date"]]=dest
            reserved.add(selected["date"])
            placed.append(dest)
        proposals.append({
           "proposal_id":f"{plan['plan_id']}:r{plan['revision']}:{profile}:{variant}"+(":research" if use_research_references else ""),
           "base_revision":plan["revision"],"base_city":plan["base_city"],
           "assignments":mapping,"placed":placed,
           "unresolved":variant_unresolved,"profile":profile,
           "research_mode":use_research_references,
           "provisional_references":{d:research_inputs[d] for d in placed} if use_research_references else {},
           "status":"draft_unapproved",
           "note":"Sugestão heurística, sem horários de abertura/retorno confirmados. Nenhuma reserva."
        })
    for candidate in proposals:
        candidate["score"]=_score_proposal(candidate,plan,routes,profile,
                                           research_inputs if use_research_references else None)
    proposals.sort(key=lambda x:(-x["score"]["relative_score"],x["proposal_id"]))
    distinct=[]
    seen=set()
    for candidate in proposals:
        if candidate["assignments"]==plan["assignments"] and not (
                include_unresolved_only and candidate["unresolved"]):
            continue
        if not candidate["placed"]:
            candidate["status"]="diagnostic_only"
        signature=tuple(sorted(candidate["assignments"].items()))
        if signature in seen:
            continue
        seen.add(signature)
        distinct.append(candidate)
    return distinct

def score_proposal(proposal,plan,routes,profile):
    """Legacy public score contract; research scoring uses resolved inputs internally."""
    if proposal.get("research_mode"):
        # Re-resolve; do not trust editable proposal-supplied durations.
        from base_change_model import planning_route_references
        refs=planning_route_references(plan["base_city"],proposal["placed"])
        inputs={}
        for dest in proposal["placed"]:
            route=route_for(routes,plan["base_city"],dest,reference_resolver=lambda b,d:refs[d])
            view=route_consultation(route,reference=refs[dest])
            insight=provisional_day_input(view,0)
            if not insight["eligible"]:
                raise ValueError("Referência de ida não qualificada para pontuação")
            inputs[dest]=insight
        return _score_proposal(proposal,plan,routes,profile,inputs)
    return _score_proposal(proposal,plan,routes,profile,None)


def _score_proposal(proposal,plan,routes,profile,research_inputs):
    """Relative draft ordering only; not an itinerary feasibility assessment."""
    count=len(proposal["placed"])
    # Historical one-way times are not verified return journeys.
    # Preserve the old relative score by using the symmetric value ONLY as
    # an explicit heuristic penalty, not as a known duration.
    outbound_mins = 0
    for dest in proposal["placed"]:
        if research_inputs is not None:
            insight=research_inputs[dest]
            if insight["local"]:
                continue
            minutes=insight["minutes"]
        else:
            route = route_for(routes, plan["base_city"], dest)
            if route.get("mode") == "local":
                # Local transit remains unknown.
                continue
            minutes = route["train_minutes_one_way"]
        if type(minutes) is not int or minutes <= 0:
            raise ValueError("Cannot score a proposed outing with unknown outbound rail time")
        outbound_mins += minutes
    symmetric_proxy_mins = outbound_mins * 2
    holidays=sum(1 for day,dest in proposal["assignments"].items()
        if day not in plan["assignments"] and date.fromisoformat(day).weekday()<5)
    unfinished=len(proposal["unresolved"])
    if profile=="economy":
        raw= count*70-symmetric_proxy_mins/12-unfinished*30
    elif profile=="experience":
        raw=count*95-symmetric_proxy_mins/35-unfinished*40+holidays*2
    else:
        raw=count*85-symmetric_proxy_mins/20-unfinished*35
    return {"relative_score":round(raw,2),"scheduled":count,
            # Retained legacy field is deliberately null, never an inferred route.
            "known_roundtrip_train_minutes":None,
            "known_outbound_train_minutes":outbound_mins if research_inputs is None else None,
            "research_outbound_train_minutes":outbound_mins if research_inputs is not None else None,
            "symmetric_train_proxy_minutes":symmetric_proxy_mins,
            "return_train_minutes":None,
            "local_access_minutes":None,
            "return_2027_verified":False,
            "score_time_basis":("research_outbound_twice_editorial_proxy_not_verified_return"
                                if research_inputs is not None else
                                "outbound_twice_editorial_proxy_not_verified_return"),
            "logistical_feasibility":None,
            "confirmed_2027":False,
            "unscheduled":unfinished,
            "method":"Relative draft-ordering heuristic; twice the known outbound is only a penalty proxy. Return, access, openings and 2027 availability are NOT verified."}
