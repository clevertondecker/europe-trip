"""Deterministic destination discovery from the verified editorial catalog.

Unknown fares are never interpreted as free. Scores are relative editorial
ranking aids, NOT reliability, trip availability or financial quotations.
"""
from __future__ import annotations
from collections import defaultdict
from attractions_model import route_for,package_cost,route_consultation
from travel_advisor import objective_weights
from money_units import known_eur_equivalent

CATEGORY_INTEREST={"natureza","foto/paisagem","história","arquitetura","museu","gastronomia"}
def recommend_destinations(plan:dict,catalog:dict,routes:dict,profile:str|None=None,
                           max_travel_minutes:int|None=180,allow_overnight:bool=False,
                           limit:int=11,
                           include_unverified_routes:bool=True,
                           eur_fx:float=6.3,chf_fx:float=7.1,*,
                           use_research_references:bool=False)->list[dict]:
    profile=profile or plan["profile"]
    weights=objective_weights(profile)
    base=plan["base_city"]
    # Always validate FX, including when a destination has no known fare.
    known_eur_equivalent({"EUR":0,"CHF":0},eur_fx,chf_fx)
    selected=set(plan["packages"])
    excluded=set(plan.get("excluded_destinations",[]))
    prefs=plan.get("preferences",{})
    by_destination=defaultdict(list)
    for a in catalog["attractions"]:
        if prefs.get(a["id"])!="Descartar":
            by_destination[a["destination_id"]].append(a)
    results=[]
    refs={}
    if use_research_references:
        from base_change_model import planning_route_references
        refs=planning_route_references(base,[d["id"] for d in catalog["destinations"]])
    for d in catalog["destinations"]:
        dest=d["id"]
        if dest in selected or dest in excluded or not by_destination[dest]:
            continue
        route=(route_for(routes,base,dest,reference_resolver=lambda b,d:refs[d])
               if use_research_references else route_for(routes,base,dest))
        mins=route["train_minutes_one_way"]
        view=route_consultation(route,reference=refs[dest]) if use_research_references else None
        local=view["category"]=="local" if view is not None else route["mode"]=="local"
        rail_reference=(view["qualified_duration"] if view and view["category"]=="rail_time" else None)
        filter_minutes=(rail_reference["minutes"] if rail_reference else None) if view is not None else mins
        overnight=d["kind"]=="overnight"
        if overnight and not allow_overnight:
            continue
        if max_travel_minutes is not None and filter_minutes is not None and filter_minutes>max_travel_minutes:
            continue
        # An unknown duration cannot pass a numeric maximum by assumption.
        # Retain historical behavior for other callers unless explicitly filtered.
        if filter_minutes is None and not local and not include_unverified_routes:
            continue
        ordered=sorted(by_destination[dest],
            key=lambda a:(0 if prefs.get(a["id"])=="Quero visitar" else 1,
                          0 if a["category"] in CATEGORY_INTEREST else 1,
                          a["visit_minutes"],a["id"]))
        picks=ordered[:min(2,len(ordered))]
        cost=package_cost(catalog,routes,base,[a["id"] for a in picks],
                          reference_resolver=(lambda b,d:refs[d]) if use_research_references else None)
        preferred=sum(prefs.get(a["id"])=="Quero visitar" for a in ordered)
        interest=min(100,45+preferred*22+len(ordered)*3)
        # Integral/unknown/disputed durations do not enter a railway score.
        comfort=(100 if local else max(10,100-(filter_minutes or 125)*.42)) if filter_minutes is not None or local else 20
        schedule=95 if local else (max(10,95-(filter_minutes or 140)*.3) if not overnight else 15)
        known=known_eur_equivalent(cost["known_by_currency"],eur_fx,chf_fx)
        # The absence of a fare cannot improve cost benefit.
        cost_score=max(10,100-known*.25) if cost["complete"] else 35
        score=round((interest*weights["interest"]+cost_score*weights["cost"]+
                     comfort*weights["comfort"]+schedule*weights["schedule"])/100,2)
        evidence_missing=list(cost["missing"])
        if filter_minutes is None and not local:
            evidence_missing.append("Duração ferroviária qualificada indisponível" if view is not None
                                    else "Tempo ferroviário sem verificação")
        elif view is not None and not local:
            evidence_missing.append("Operação da referência de ida na data específica de 2027")
        if not route["weekend_return_verified"] and not local:
            evidence_missing.append("Último retorno e operação de fim de semana")
        if overnight:evidence_missing.append("Custo e logística de hospedagem")
        trip_type=("Pernoite a investigar" if overnight else
                   "Passeio local" if local else
                   "Opção integral a revisar" if view and view["category"]=="integral" else
                   "Bate-volta a verificar" if filter_minutes is not None and filter_minutes<=70 else
                   "Dia inteiro a verificar")
        results.append({
          "destination_id":dest,"name":d["name"],"country":d["country"],
          "photo":d.get("photo"),"source_url":d["source_url"],
          "kind":d["kind"],"score":score,"train_minutes_one_way":mins,
          "minutes_scope":"estação a estação" if mins is not None else None,
          "trip_type":trip_type,"selected_attractions":[a["id"] for a in picks],
          "attraction_names":[a["name"] for a in picks],"attractions_available":len(ordered),
          "known_costs":cost["known_by_currency"],
          "cost_score_eur_equivalent":round(known,2),
          "score_exchange_rates":{"EUR_BRL":eur_fx,"CHF_BRL":chf_fx},
          "missing":sorted(set(evidence_missing)),
          "conditional":cost["conditional"],"complete":not evidence_missing,
          "route_source":route["source_url"],
          "base_city":base,
          "fare_type":route["fare_type"],
          "fare_eur_person_oneway":route["fare_eur_person_oneway"],
          "route_verified_minutes":mins is not None or local,
          "research_mode":use_research_references,
          "qualified_rail_filter_minutes":filter_minutes if use_research_references else None,
          "consultation":view,
          "reasons":[
              f"{len(ordered)} atrações cadastradas para conhecer",
              "Algumas atrações combinam com seus interesses" if preferred else
              "Opção baseada no catálogo de atrações pesquisado",
              (f"Referência ferroviária de ida: {filter_minutes} min; operação a confirmar"
                if use_research_references and filter_minutes is not None else
                "Opção integral separada; não satisfaz filtro ferroviário"
                if view and view["category"]=="integral" else
                "Referência qualificada ferroviária indisponível" if view and not local else
                f"Trem histórico: {mins} min por trecho (estação a estação)" if mins is not None
                else "Passeio local; acesso urbano a verificar" if local
                else "Tempo ferroviário ainda não verificado")],
          "confidence":"parcial" if evidence_missing else "histórico",
          "priority":"Quero visitar" if preferred else "Sugestão",
        })
    return sorted(results,key=lambda x:(-x["score"],x["name"]))[:limit]
