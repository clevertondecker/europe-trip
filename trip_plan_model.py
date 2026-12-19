"""Versioned travel plan domain and explicit proposal application.

No UI state, network or LLM dependencies; all operations are pure.
"""
from __future__ import annotations
from copy import deepcopy
from datetime import date,timedelta
from uuid import uuid4

# Explicit adoption policy: the current researched catalogue, not the attraction matrix.
BASES={"mulhouse","strasbourg","metz","nancy","colmar","selestat","saint_louis",
       "belfort","besancon","thionville","haguenau","saverne","reims","lille",
       "arras","dijon","angers","le_mans","annecy","rennes",
       "freiburg","offenburg","kehl","karlsruhe","baden_baden","saarbrucken",
       "trier","lorrach","aachen","arlon","liege","namur","luxembourg_city","esch"}
PROFILES={"balanced","economy","experience"}
SCHEMA_VERSION=1
MIN_TOTAL_DAYS=45
MAX_TOTAL_DAYS=75

def new_plan(base="mulhouse",departure="2027-09-09",profile="balanced")->dict:
    plan={"schema_version":SCHEMA_VERSION,"plan_id":"trip-"+uuid4().hex[:12],
          "revision":0,"base_city":base,"departure_date":departure,
          "total_days":70,"italy_days":10,"vacation_days":25,"setup_days":4,
          "budget_scenario":"70k","profile":profile,"mandatory_destinations":[],
          "excluded_destinations":[],"packages":{},"assignments":{},
          "preferences":{},"flexible_visits":[],"italy_proposal":None,
          "accepted_recommendations":[],"rejected_recommendations":[],
          "source_versions":{"attractions":"2026-11-14","routes":"2026-11-14"}}
    validate_plan(plan)
    return plan

def validate_plan(plan:dict,known_attractions:set[str]|None=None)->None:
    from destination_identity import unique_outing_keys, outing_destination_id
    if plan.get("schema_version")!=SCHEMA_VERSION:raise ValueError("Versão de plano incompatível")
    if not isinstance(plan.get("plan_id"),str) or not plan["plan_id"].startswith("trip-"):
        raise ValueError("ID inválido")
    if plan.get("base_city") not in BASES or plan.get("profile") not in PROFILES:
        raise ValueError("Base/perfil inválido")
    if plan.get("budget_scenario") not in {"60k","70k"}:raise ValueError("Cenário inválido")
    if type(plan.get("revision")) is not int or plan["revision"]<0:
        raise ValueError("Revisão inválida")
    if date.fromisoformat(plan["departure_date"])<=date(2027,9,4):
        raise ValueError("Viagem anterior ao casamento")
    if (any(type(plan[k]) is not int for k in ("total_days","italy_days","vacation_days","setup_days"))
            or not MIN_TOTAL_DAYS<=plan["total_days"]<=MAX_TOTAL_DAYS
            or not 8<=plan["italy_days"]<=15):
        raise ValueError("Duração inválida")
    if not 20<=plan["vacation_days"]<=30 or not 1<=plan["setup_days"]<=5:
        raise ValueError("Férias/instalação inválidas")
    if plan["vacation_days"]<=plan["italy_days"]+plan["setup_days"]:
        raise ValueError("Férias insuficientes")
    preferences=plan.get("preferences",{})
    if not isinstance(preferences,dict) or any(
        not isinstance(k,str) or v not in {"Quero visitar","Opcional","Descartar"}
        for k,v in preferences.items()):
        raise ValueError("Preferências de atrações inválidas")
    packages=plan.get("packages")
    if not isinstance(packages,dict) or not all(isinstance(v,list) for v in packages.values()):
        raise ValueError("Passeios inválidos")
    unique_outing_keys(packages)
    chosen=[x for group in packages.values() for x in group]
    if len(chosen)!=len(set(chosen)):raise ValueError("Atrações duplicadas")
    if known_attractions is not None and not set(chosen)<=known_attractions:
        raise ValueError("Atração desconhecida")
    for key in ("mandatory_destinations","excluded_destinations"):
        names=plan.get(key,[])
        if (not isinstance(names,list) or len(names)>50 or
            any(not isinstance(d,str) or not d or len(d)>100 for d in names) or
            len({outing_destination_id(d) for d in names})!=len(names)):
            raise ValueError("Preferências de destinos inválidas")
    if {outing_destination_id(d) for d in plan.get("mandatory_destinations",[])} & {outing_destination_id(d) for d in plan.get("excluded_destinations",[])}:
        raise ValueError("Destino obrigatório e excluído")
    if not isinstance(plan.get("assignments"),dict):raise ValueError("Datas inválidas")
    for k,v in plan["assignments"].items():
        date.fromisoformat(k)
        if not isinstance(v,str):raise ValueError("Destino inválido no calendário")
    # Optional v1 extension: older saved plans remain readable unchanged.
    flexible=plan.get("flexible_visits",[])
    if not isinstance(flexible,list) or len(flexible)>80:
        raise ValueError("Visitas flexíveis inválidas")
    seen=set()
    italy_activities=set()
    for visit in flexible:
        if not isinstance(visit,dict) or not (
                set(visit)=={"destination_id","stage","attractions","period"}
                or (visit.get("stage")=="Itália" and
                    set(visit)=={"destination_id","stage","attractions","period","exact_date"})
        ):
            raise ValueError("Formato de visita flexível inválido")
        destination=visit["destination_id"]
        stage=visit["stage"]
        choices=visit["attractions"]
        period=visit["period"]
        if (not isinstance(destination,str) or len(destination)>80 or
            not destination.replace("_","").replace("-","").isalnum() or
            outing_destination_id(destination) in seen or stage not in ("Itália","França") or
            not isinstance(choices,list) or not 0<=len(choices)<=5 or
            not all(isinstance(a,str) and 0<len(a)<=100 for a in choices) or
            len(set(choices))!=len(choices) or
            not isinstance(period,str) or len(period)>80):
            raise ValueError("Visita flexível inválida ou duplicada")
        if stage=="Itália":
            if not destination.startswith("italy_"):
                raise ValueError("Destino não pertence à Itália")
            if italy_activities.intersection(choices):
                raise ValueError("Experiência italiana já selecionada em outro destino. Remova a seleção anterior antes de trocar o embarque.")
            italy_activities.update(choices)
        if stage=="França" and destination.startswith("italy_"):
            raise ValueError("Passeio não pertence à temporada europeia")
        exact=visit.get("exact_date")
        allowed_keys={"destination_id","stage","attractions","period"}
        if exact is not None:
            if stage!="Itália" or set(visit)!=allowed_keys|{"exact_date"}:
                raise ValueError("Data flexível incompatível com a etapa")
            try: chosen_date=date.fromisoformat(exact)
            except (TypeError,ValueError) as exc:
                raise ValueError("Data da visita italiana inválida") from exc
            departure=date.fromisoformat(plan["departure_date"])
            if not departure<=chosen_date<departure+timedelta(days=plan["italy_days"]):
                raise ValueError("Data fora da etapa italiana")
        seen.add(outing_destination_id(destination))
    proposal=plan.get("italy_proposal")
    if proposal is not None:
        keys={"variant","label","status","source_retrieved_at","days","nights",
              "rome_nights","coast_nights","naples_nights",
              "coast_base_proposed","itinerary_place_ids","days_detail",
              "reserved","hotel_confirmed"}
        if not isinstance(proposal,dict) or set(proposal)-{"day_overrides"}!=keys:
            raise ValueError("Formato da proposta italiana inválido")
        if (proposal["variant"] not in PROFILES or
            proposal["status"]!="proposta exploratória" or
            proposal["reserved"] is not False or
            proposal["hotel_confirmed"] is not False or
            type(proposal["days"]) is not int or not 10<=proposal["days"]<=15 or
            type(proposal["nights"]) is not int or proposal["nights"]!=proposal["days"]-1 or
            any(type(proposal[key]) is not int or proposal[key]<0 or proposal[key]>14
                for key in ("rome_nights","coast_nights","naples_nights")) or
            sum(proposal[key] for key in
                ("rome_nights","coast_nights","naples_nights"))!=proposal["nights"] or
            proposal["rome_nights"]<1 or proposal["coast_nights"]<1 or
            not isinstance(proposal["label"],str) or
            len(proposal["label"])>100 or
            not isinstance(proposal["source_retrieved_at"],str) or
            len(proposal["source_retrieved_at"])>40 or
            not isinstance(proposal["coast_base_proposed"],str) or
            len(proposal["coast_base_proposed"])>45):
            raise ValueError("Noites/status da proposta italiana inválidos")
        # Old v1 snapshots were always 10 days, even for a different plan window.
        # Keep those readable; all new adoption paths enforce exact agreement.
        if proposal["days"]!=10 and proposal["days"]!=plan["italy_days"]:
            raise ValueError("Proposta italiana diverge da duração do plano")
        ids=proposal["itinerary_place_ids"]
        if (not isinstance(ids,list) or not 2<=len(ids)<=15 or
            any(not isinstance(x,str) or not x.startswith("italy_") or
                len(x)>80 for x in ids) or len(set(ids))!=len(ids)):
            raise ValueError("Destinos da proposta inválidos")
        days=proposal["days_detail"]
        if (not isinstance(days,list) or len(days)!=proposal["days"] or
            any(not isinstance(day,list) or len(day)!=6 or
                any(not isinstance(v,str) or len(v)>550 for v in day)
                for day in days)):
            raise ValueError("Dias da proposta italiana inválidos")
        from italy_personalization_model import validate_day_overrides
        validate_day_overrides(proposal)

def with_revision(plan:dict,updates:dict)->dict:
    result=deepcopy(plan)
    result.update(deepcopy(updates))
    result["revision"]=plan["revision"]+1
    validate_plan(result)
    return result

def apply_proposal(plan:dict,proposal:dict,approved:bool=False)->dict:
    """Preview is immutable. Approval is the sole way to modify assignments."""
    if not approved: return deepcopy(plan)
    if proposal.get("status")=="diagnostic_only":
        raise ValueError("Diagnóstico sem novas datas não pode ser aprovado")
    if proposal.get("base_revision")!=plan["revision"]:
        raise ValueError("Proposta obsoleta; recalcular")
    if proposal.get("base_city")!=plan["base_city"]:
        raise ValueError("Cidade-base foi alterada")
    if proposal.get("plan_id") not in (None,plan["plan_id"]):
        raise ValueError("A proposta pertence a outro plano")
    if any(proposal.get("assignments",{}).get(day)!=dest
           for day,dest in plan["assignments"].items()):
        raise ValueError("A proposta altera visitas anteriormente confirmadas")
    from calendar_assignment_validation import validate_new_assignments
    validate_new_assignments(plan,proposal["assignments"],
                             previously_approved=plan["assignments"])
    result=with_revision(plan,{"assignments":proposal["assignments"],
                                "accepted_recommendations":plan["accepted_recommendations"]+
                                    [proposal["proposal_id"]]})
    return result
