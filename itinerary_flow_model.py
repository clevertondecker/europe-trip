"""One planning journey for Italy and France, with flexible periods.

`packages` remains the canonical source for France outings and financial
projections; `assignments` remains the precise-date schedule. Optional
`flexible_visits` stores *metadata* about choice and period and does not
represent a reservation or incur an additional transport fare.
"""
from __future__ import annotations

from copy import deepcopy
from destination_identity import outing_destination_id as canonical_destination_id, unique_outing_keys, stored_outing_id
from datetime import date,timedelta
from planning_store import change_plan
from catalog_plan_validation import allowed_attractions
from italy_honeymoon_model import load_honeymoon, italy_itinerary_places, proposal_snapshot

ITALY_STAGE="Itália"
FRANCE_STAGE="França"  # compatibility ID for preexisting plans
EUROPE_STAGE_LABEL="Temporada europeia"
UNASSIGNED="Ainda não definido"
ITALY_PERIODS=(UNASSIGNED,"Durante Roma","Durante a Costa Amalfitana",
               "Última noite em Nápoles","Férias na Itália")
FRANCE_PERIODS=(UNASSIGNED,"Instalação na França","Férias restantes",
                "Primeiro fim de semana na França",
                "Fim de semana a definir","Durante a estadia na França")

# The only authoritative Italian catalog is embedded with the honeymoon
# proposals in data/italy_honeymoon_research_2027.json. Do not copy it here.
def italian_catalog()->list[dict]:
    return italy_itinerary_places()



def period_options(stage:str)->tuple[str,...]:
    if stage==ITALY_STAGE:return ITALY_PERIODS
    if stage==FRANCE_STAGE:return FRANCE_PERIODS
    raise ValueError("Etapa desconhecida")


def destinations(catalog:dict)->list[dict]:
    italy=[{"id":d["id"],"name":d["name"],"stage":ITALY_STAGE,
            "attractions":deepcopy(d["attractions"]),
            "research":"Pesquisa Itália e propostas de lua de mel"}
           for d in italian_catalog()]
    france=[{"id":d["id"],"name":d["name"],"stage":FRANCE_STAGE,
             "attractions":[{"id":a["id"],"name":a["name"]}
                            for a in catalog["attractions"]
                            if a["destination_id"]==d["id"]],
             "research":"Pesquisa de atrações"}
            for d in catalog["destinations"]]
    from ux62_supplemental_outings import supplemental_choices
    return italy+france+supplemental_choices()


def get_choice(catalog:dict,dest_id:str)->dict:
    item=next((d for d in destinations(catalog) if canonical_destination_id(d["id"])==canonical_destination_id(dest_id)),None)
    if item is None:raise ValueError("Destino desconhecido")
    return item


def selected_rows(plan:dict,catalog:dict)->list[dict]:
    lookup={d["id"]:d for d in destinations(catalog)}
    rows={}
    raw_packages = plan.get("packages", {})
    packages = {key: raw_packages[stored] for key, stored in unique_outing_keys(raw_packages).items()}
    unique_outing_keys(v["destination_id"] for v in plan.get("flexible_visits", []))
    for key,picked in packages.items():
        if key in lookup:
            rows[key]={"id":key,"name":lookup[key]["name"],
                       "stage":FRANCE_STAGE,"attractions":picked,
                       "period":UNASSIGNED,"exact_dates":[
                           day for day,d in plan.get("assignments",{}).items() if canonical_destination_id(d)==key]}
    for item in plan.get("flexible_visits",[]):
        key=canonical_destination_id(item["destination_id"])
        if key not in lookup:continue
        if (item["stage"]==FRANCE_STAGE and key not in packages
                and item["attractions"]):
            continue  # Preserve reading older inconsistent drafts conservatively.
        attractions=(packages.get(key,[]) if item["stage"]==FRANCE_STAGE
                     else item["attractions"])
        rows[key]={"id":key,"name":lookup[key]["name"],"stage":item["stage"],
                   "attractions":attractions,"period":item["period"],
                   # France dates live in assignments even for metadata-only
                   # visits without a package/attractions. Italy owns exact_date.
                   "exact_dates":(sorted(day for day,d in plan.get("assignments",{}).items()
                                         if canonical_destination_id(d)==key) if item["stage"]==FRANCE_STAGE else
                                  [item["exact_date"]] if item.get("exact_date") else [])}
    return sorted(rows.values(),key=lambda x:(x["stage"]!=ITALY_STAGE,x["name"]))


def selected_rows_for_stage(plan:dict,catalog:dict,stage:str)->list[dict]:
    """Canonical selected outings, scoped to one valid trip stage."""
    if stage not in (ITALY_STAGE,FRANCE_STAGE):
        raise ValueError("Etapa inválida")
    return [row for row in selected_rows(plan,catalog) if row["stage"]==stage]


def choice_counts(plan:dict,catalog:dict)->dict:
    rows=selected_rows(plan,catalog)
    return {"destinations":len(rows),
            "organized":sum(bool(x["period"]!=UNASSIGNED or x["exact_dates"]) for x in rows),
            "italy":sum(x["stage"]==ITALY_STAGE for x in rows),
            "france":sum(x["stage"]==FRANCE_STAGE for x in rows)}


def is_selected(plan:dict,dest_id:str)->bool:
    key = canonical_destination_id(dest_id)
    return any(canonical_destination_id(d) == key for d in plan.get("packages", {})) or any(
        canonical_destination_id(v["destination_id"]) == key for v in plan.get("flexible_visits", []))


def _validated_choice(catalog:dict,dest_id:str,attractions:list[str],period:str)->dict:
    item=get_choice(catalog,dest_id)
    allowed={a["id"] for a in item["attractions"]}
    if (not isinstance(attractions,list) or not 0<=len(attractions)<=5
        or len(attractions)!=len(set(attractions)) or not set(attractions)<=allowed):
        raise ValueError("Selecione de uma a cinco atrações válidas e distintas")
    if period not in period_options(item["stage"]):
        raise ValueError("Período inválido para esta etapa")
    return {"destination_id":dest_id,"stage":item["stage"],
            "attractions":list(attractions),"period":period}


def upsert_choice(plan:dict,catalog:dict,dest_id:str,
                  attractions:list[str],period:str=UNASSIGNED)->dict:
    """One atomic canonical revision, including France `packages` when needed."""
    key = canonical_destination_id(dest_id)
    dest_id = stored_outing_id(plan, dest_id)
    item=_validated_choice(catalog,dest_id,attractions,period)
    visits=deepcopy(plan.get("flexible_visits",[]))
    old=next((v for v in visits if canonical_destination_id(v["destination_id"])==key),None)
    if old and old.get("exact_date") and item["stage"]==ITALY_STAGE:
        item["exact_date"]=old["exact_date"]
    visits=[v for v in visits if canonical_destination_id(v["destination_id"])!=key]+[item]
    updates={"flexible_visits":visits}
    if item["stage"]==FRANCE_STAGE:
        allowed=allowed_attractions(catalog,dest_id)
        if not set(attractions)<=allowed:
            raise ValueError("Atrações não pertencem ao destino")
        packages=deepcopy(plan["packages"])
        if attractions:
            packages[dest_id]=list(attractions)
        else:
            packages.pop(dest_id,None)
        updates["packages"]=packages
    return change_plan(plan,updates)



def add_undated_choices(plan:dict,catalog:dict,destination_ids:list[str],
                        stage:str)->dict:
    """Add multiple unplanned cities in one revision; no dates or bookings.

    Build and validate the entire draft before a single canonical change,
    so an invalid ID/stage never causes a partial addition.
    """
    if stage not in (ITALY_STAGE,FRANCE_STAGE):
        raise ValueError("Etapa inválida")
    if (not isinstance(destination_ids,list) or not destination_ids or
            len(destination_ids)>50 or
            len({canonical_destination_id(d) for d in destination_ids})!=len(destination_ids)):
        raise ValueError("Selecione de 1 a 50 destinos distintos")
    if any(is_selected(plan,dest_id) for dest_id in destination_ids):
        raise ValueError("Algum destino já está no roteiro. Atualize sua seleção.")
    choices=[_validated_choice(catalog,canonical_destination_id(dest_id),[],UNASSIGNED)
             for dest_id in destination_ids]
    if any(choice["stage"]!=stage for choice in choices):
        raise ValueError("Os destinos devem pertencer à etapa escolhida")
    visits=deepcopy(plan.get("flexible_visits",[]))+choices
    updates={"flexible_visits":visits}
    if stage==FRANCE_STAGE:
        # Empty attraction lists intentionally remain metadata-only; they can
        # be populated later through the existing single outing editor.
        # Do not create an empty package (which is not a confirmed excursion).
        updates["packages"]=deepcopy(plan["packages"])
    return change_plan(plan,updates)

def remove_choice(plan:dict,catalog:dict,dest_id:str)->dict:
    stage=get_choice(catalog,dest_id)["stage"]
    stored_outing_id(plan, dest_id)  # Fail closed on conflicting aliases.
    key = canonical_destination_id(dest_id)
    visits=[v for v in plan.get("flexible_visits",[]) if canonical_destination_id(v["destination_id"])!=key]
    changes={"flexible_visits":visits}
    if stage==FRANCE_STAGE:
        packages=deepcopy(plan["packages"])
        packages={d: ids for d, ids in packages.items() if canonical_destination_id(d)!=key}
        changes["packages"]=packages
        changes["assignments"]={day:dest for day,dest in plan.get("assignments",{}).items()
                                 if canonical_destination_id(dest)!=key}
    return change_plan(plan,changes)


def schedule_italy_day(plan:dict,catalog:dict,dest_id:str,
                       chosen_day:str|None)->dict:
    """Organize an Italian visit by day without changing French assignments."""
    item=get_choice(catalog,dest_id)
    if item["stage"]!=ITALY_STAGE:
        raise ValueError("Datas francesas pertencem ao calendário do roteiro")
    visits=deepcopy(plan.get("flexible_visits",[]))
    target=next((v for v in visits if v["destination_id"]==dest_id),None)
    if target is None:
        raise ValueError("Inclua o lugar no roteiro antes de organizar o dia")
    if chosen_day is not None:
        try: picked=date.fromisoformat(chosen_day)
        except (TypeError,ValueError) as exc:
            raise ValueError("Dia inválido") from exc
        departure=date.fromisoformat(plan["departure_date"])
        if not departure<=picked<departure+timedelta(days=plan["italy_days"]):
            raise ValueError("Dia fora da etapa italiana")
        target["exact_date"]=chosen_day
    else:
        target.pop("exact_date",None)
    return change_plan(plan,{"flexible_visits":visits})


def italy_starter_preview(plan:dict,catalog:dict,variant:str,*,configuration:dict|None=None,
                          remove_destinations:list[str]|None=None,
                          new_visit_destinations:list[str]|None=None,
                          new_visit_attractions:dict[str,list[str]]|None=None,
                          visit_date_resolutions:dict[str,str|None]|None=None)->dict:
    """Preview the exact candidate and its calendar impacts without mutation."""
    from italy_honeymoon_model import flexible_proposal_snapshot
    data=load_honeymoon()
    if configuration is None:
        snapshot=proposal_snapshot(data,variant)
    else:
        configuration=deepcopy(configuration)
        previous=plan.get("italy_proposal")
        if previous is not None and previous["variant"]==variant:
            if configuration.get("previous_snapshot",previous)!=previous:
                raise ValueError("O programa italiano foi alterado; revise a configuração")
            configuration["previous_snapshot"]=previous
        elif configuration.get("previous_snapshot") is not None:
            raise ValueError("Programa italiano anterior incompatível com o plano")
        snapshot=flexible_proposal_snapshot(data,variant,**configuration)
    lookup={d["id"]:d for d in destinations(catalog)}
    starter=[]
    for dest_id in snapshot["itinerary_place_ids"]:
        available=lookup[dest_id]["attractions"]
        count=3 if dest_id=="italy_rome" else 2 if dest_id=="italy_amalfi" else 1
        chosen=[a["id"] for a in available[:count]]
        period=("Durante Roma" if dest_id=="italy_rome"
                else "Última noite em Nápoles" if dest_id=="italy_naples" and snapshot["naples_nights"]
                else "Durante a Costa Amalfitana")
        starter.append((dest_id,chosen,period))
    if new_visit_destinations is not None:
        if (not isinstance(new_visit_destinations,list) or
                any(not isinstance(x,str) for x in new_visit_destinations) or
                len(set(new_visit_destinations))!=len(new_visit_destinations) or
                not set(new_visit_destinations)<=set(snapshot["itinerary_place_ids"])):
            raise ValueError("Novas visitas devem pertencer à composição italiana")
    allowed=set(snapshot["itinerary_place_ids"] if new_visit_destinations is None else new_visit_destinations)
    added=[x for x in starter if x[0] in allowed and not is_selected(plan,x[0])]
    if new_visit_attractions is not None:
        if not isinstance(new_visit_attractions,dict) or set(new_visit_attractions)!={x[0] for x in added}:
            raise ValueError("Revise as experiências de cada nova visita")
        added=[(dest,_validated_choice(catalog,dest,new_visit_attractions[dest],period)["attractions"],period)
               for dest,_,period in added]
    unchanged=[x[0] for x in starter if is_selected(plan,x[0])]
    selected=set(snapshot["itinerary_place_ids"])
    outside=[deepcopy(v) for v in plan.get("flexible_visits",[])
             if v["stage"]==ITALY_STAGE and v["destination_id"] not in selected]
    removable={v["destination_id"] for v in outside}
    remove=[] if remove_destinations is None else remove_destinations
    if (not isinstance(remove,list) or any(not isinstance(x,str) for x in remove)
            or len(set(remove))!=len(remove) or not set(remove)<=removable):
        raise ValueError("Remova somente visitas italianas existentes fora da nova proposta")
    removed=[v for v in outside if v["destination_id"] in remove]
    retained=[v for v in outside if v["destination_id"] not in remove]
    visits=[deepcopy(v) for v in plan.get("flexible_visits",[])
            if not (v["stage"]==ITALY_STAGE and v["destination_id"] in remove)]
    for dest_id,ids,period in added:
        visits.append(_validated_choice(catalog,dest_id,ids,period))
    # Existing exact dates are user choices, not editorial suggestion dates.
    # Resolve only explicitly identified conflicts, on a copy of the plan.
    from calendar_model import italy_transfer_days
    departure=date.fromisoformat(plan["departure_date"])
    end=departure+timedelta(days=snapshot["days"])
    candidate={**plan,"italy_proposal":snapshot,"italy_days":snapshot["days"]}
    transfers=italy_transfer_days(candidate)
    new_transfers=transfers-italy_transfer_days(plan)
    available_dates=[(departure+timedelta(days=i)).isoformat()
                     for i in range(snapshot["days"])
                     if (departure+timedelta(days=i)).isoformat() not in transfers]
    date_conflicts=[]
    for visit in visits:
        exact=visit.get("exact_date")
        if visit["stage"]!=ITALY_STAGE or not exact:
            continue
        if not departure<=date.fromisoformat(exact)<end:
            reason="Data fora da etapa italiana"
        elif exact in new_transfers:
            reason="Data coincide com novo deslocamento na Itália"
        else:
            continue
        date_conflicts.append({"destination_id":visit["destination_id"],"exact_date":exact,
                               "reason":reason,"available_dates":available_dates})
    # Suggestions are optional calendar slots, not feasibility or reservation claims.
    # Prefer a date in the matching lodging phase and avoid already dated visits.
    occupied={v["exact_date"] for v in visits if v.get("exact_date")
              and v["stage"]==ITALY_STAGE}
    coast_start=departure+timedelta(days=snapshot["rome_nights"])
    naples_start=coast_start+timedelta(days=snapshot["coast_nights"])
    for row in date_conflicts:
        free=[day for day in available_dates if day not in occupied]
        original=date.fromisoformat(row["exact_date"])
        def score(day):
            dt=date.fromisoformat(day)
            dest=row["destination_id"]
            if dest=="italy_rome":
                matching=dt<coast_start
            elif dest=="italy_naples" and snapshot["naples_nights"]:
                matching=dt>=naples_start
            else:
                matching=coast_start<=dt<naples_start
            return (not matching,abs((original-dt).days),day)
        suggested=min(free,key=score) if free else None
        row["suggested_date"]=suggested
        if suggested:
            occupied.add(suggested)
    resolutions={} if visit_date_resolutions is None else visit_date_resolutions
    conflict_ids={row["destination_id"] for row in date_conflicts}
    if not isinstance(resolutions,dict) or not set(resolutions)<=conflict_ids:
        raise ValueError("Resolva somente os conflitos de datas identificados nesta proposta")
    for dest_id,chosen_date in resolutions.items():
        if chosen_date is not None and chosen_date not in available_dates:
            raise ValueError("Escolha uma data disponível na nova etapa italiana ou deixe sem data")
        visit=next(v for v in visits if v["destination_id"]==dest_id)
        if chosen_date is None:
            visit.pop("exact_date",None)
        else:
            visit["exact_date"]=chosen_date
    changes={"flexible_visits":visits,"italy_proposal":snapshot,"italy_days":snapshot["days"]}
    error=None
    try:
        change_plan(plan,changes)
    except ValueError as exc:
        error=str(exc)
    return {"variant":variant,"snapshot":snapshot,"to_add":added,
            "unchanged":unchanged,"retained_outside":retained,"removed":removed,
            "candidate_visits":visits,"date_conflicts":date_conflicts,
            "unresolved_date_conflicts":[row for row in date_conflicts if row["destination_id"] not in resolutions],
            "requires_confirmation":True,
            "does_not_set_dates":not bool(resolutions),"hotel_base_approved":False,
            "reservations":False,"conflict":error,
            "italy_days_delta":snapshot["days"]-plan["italy_days"]}


def adopt_italy_starter(plan:dict,catalog:dict,variant:str,
                        *,confirmed:bool=False,configuration:dict|None=None,
                        remove_destinations:list[str]|None=None,
                        new_visit_destinations:list[str]|None=None,
                        new_visit_attractions:dict[str,list[str]]|None=None,
                          visit_date_resolutions:dict[str,str|None]|None=None)->dict:
    if not confirmed:return deepcopy(plan)
    preview=italy_starter_preview(plan,catalog,variant,configuration=configuration,
                                  remove_destinations=remove_destinations,new_visit_destinations=new_visit_destinations,
                                  new_visit_attractions=new_visit_attractions,visit_date_resolutions=visit_date_resolutions)
    if preview["conflict"]:
        raise ValueError(preview["conflict"])
    return change_plan(plan,{"flexible_visits":preview["candidate_visits"],
                             "italy_proposal":preview["snapshot"],
                             "italy_days":preview["snapshot"]["days"]})


def validate_flow_backup(plan:dict,catalog:dict)->None:
    """Review every imported flexible choice before it can enter this session."""
    from trip_plan_model import validate_plan
    from catalog_plan_validation import validate_catalog_packages
    validate_plan(plan)
    validate_catalog_packages(plan,catalog)
    if plan.get("italy_proposal") is not None:
        stored=plan["italy_proposal"]
        original=proposal_snapshot(load_honeymoon(),stored["variant"])
        if set(stored)-{"day_overrides"}!=set(original):
            raise ValueError("Formato da proposta italiana não reconhecido")
        if stored["status"]!="proposta exploratória" or stored["reserved"] or stored["hotel_confirmed"]:
            raise ValueError("Backup não pode afirmar reserva italiana")
        from italy_honeymoon_model import flexible_proposal_snapshot
        flexible_proposal_snapshot(load_honeymoon(),stored["variant"],
            rome_nights=stored["rome_nights"],coast_nights=stored["coast_nights"],
            naples_nights=stored["naples_nights"],coast_base=stored["coast_base_proposed"],
            itinerary_place_ids=stored["itinerary_place_ids"],days_detail=stored["days_detail"],
            day_overrides=stored.get("day_overrides"))
    for row in plan.get("flexible_visits",[]):
        clean=_validated_choice(catalog,row["destination_id"],
                                row["attractions"],row["period"])
        if {k:row[k] for k in clean}!=clean:
            raise ValueError("Etapa ou atração divergente do catálogo")
        package_key = unique_outing_keys(plan["packages"]).get(canonical_destination_id(row["destination_id"]))
        if row["stage"]==FRANCE_STAGE and (
            (bool(row["attractions"]) and (package_key is None or plan["packages"][package_key]!=row["attractions"]))
            or (not row["attractions"] and package_key is not None)):
            raise ValueError("Passeio francês divergente entre calendário e roteiro")
