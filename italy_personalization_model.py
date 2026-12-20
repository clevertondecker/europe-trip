"""Small, deterministic editorial suggestions; no dates, bookings or plan writes.

The current one-coast-stay contract is deliberately retained. Associations are
returned with this hypothetical suggestion only; text in an existing snapshot
never proves that a destination or an activity is scheduled.
"""
from copy import deepcopy
from datetime import date

RANK={"must_visit":0,"interested":1,"maybe":2,"discarded":4}
ITALY="Itália"



# Editorial identities follow the existing stay layout, not calendar dates.
def editorial_day_keys(snapshot):
    """Return stable keys in timeline order, including structural transitions."""
    stays = [("rome", snapshot["rome_nights"]),
             (snapshot["coast_base_proposed"], snapshot["coast_nights"])]
    if snapshot["naples_nights"]:
        stays.append(("naples", snapshot["naples_nights"]))
    keys = []
    previous = None
    for base, nights in stays:
        for offset in range(nights):
            if offset == 0:
                keys.append("arrival:" + base if previous is None else
                            "transfer:" + previous + ":" + base)
            else:
                keys.append("stay:" + base + ":" + str(offset))
        previous = base
    keys.append("departure:" + previous)
    return keys


def carry_day_overrides(previous, snapshot):
    """Preserve compatible edits; reject ambiguous or removed identities."""
    overrides = previous.get("day_overrides", {})
    old_keys = set(editorial_day_keys(previous))
    new_keys = set(editorial_day_keys(snapshot))
    if not set(overrides) <= old_keys & new_keys:
        raise ValueError("Revise as personalizações dos dias antes de alterar a distribuição")
    return deepcopy(overrides)



def validate_day_overrides(snapshot):
    """Validate optional editorial metadata without interpreting it as visits."""
    overrides = snapshot.get("day_overrides", {})
    if not isinstance(overrides, dict) or not set(overrides) <= set(editorial_day_keys(snapshot)):
        raise ValueError("Identidade de personalização italiana inválida")
    kinds = {"arrival", "transfer", "visit", "free", "rest", "departure"}
    modes = {"air", "rail", "bus", "car", "ferry", "multimodal", "other", "a definir"}
    for fields in overrides.values():
        if not isinstance(fields, dict) or not fields or not set(fields) <= {
            "kind", "origin", "destination", "mode", "title"
        }:
            raise ValueError("Campos de personalização italiana inválidos")
        if any(not isinstance(value, str) or not value.strip() or len(value) > 550
               for value in fields.values()):
            raise ValueError("Valor de personalização italiana inválido")
        if ("kind" in fields and fields["kind"] not in kinds or
                "mode" in fields and fields["mode"] not in modes):
            raise ValueError("Tipo ou transporte editorial inválido")


def resolve_day_overrides(previous, snapshot, requested=None):
    """Inherit compatible edits or validate an explicit replacement.

    None means inherit; an empty map means an intentional reset.
    Consent for destructive changes belongs to the caller.
    """
    validate_day_overrides(previous)
    overrides = (carry_day_overrides(previous, snapshot) if requested is None
                 else deepcopy(requested))
    validate_day_overrides({**snapshot, "day_overrides": overrides})
    return overrides


def suggestion_layout(snapshot):
    """Identity of the layout and composition, independent of editorial edits."""
    return [snapshot[k] for k in ("variant","rome_nights","coast_nights",
                                  "naples_nights","coast_base_proposed",
                                  "itinerary_place_ids")]


def _assignment_activities(item):
    """Explicit membership, including catalog cross-references."""
    if "activities_by_destination" in item:
        return item["activities_by_destination"]
    return {key:[a for a in item.get("activity_ids",[]) if a.split("__",1)[0]==key]
            for key in item["destination_ids"]}


def matching_assignments(snapshot, suggestion, visits=(), departure_date=None, *, discarded_ids=(),
                         ignore_day_overrides=False):
    """Only an explicitly applied structured suggestion can establish a link."""
    if not suggestion or suggestion.get("layout")!=suggestion_layout(snapshot):
        return []
    dated={v["destination_id"]:v for v in visits if v["stage"]==ITALY and v.get("exact_date")}
    occupied={}
    if departure_date:
        start=date.fromisoformat(departure_date)
        for key,v in dated.items():
            day=(date.fromisoformat(v["exact_date"])-start).days+1
            occupied.setdefault(day,set()).add(key)
    selected=set(snapshot["itinerary_place_ids"])-set(discarded_ids)
    result=[]
    day_keys=editorial_day_keys(snapshot)
    overrides={} if ignore_day_overrides else snapshot.get("day_overrides", {})
    for item in suggestion["assignments"]:
        index=item["day"]-1
        if not 0<=index<len(snapshot["days_detail"]):
            continue
        manual=overrides.get(day_keys[index], {})
        # A manually reclassified day or free-text route is not evidence of
        # an allocated outing. Keep the underlying suggestion for reset.
        if (manual.get("kind") not in (None, "visit") or
                "origin" in manual or "destination" in manual):
            continue
        # Only a confirmed in-session suggestion can survive text edits.
        if not suggestion.get("applied") and snapshot["days_detail"][index]!=suggestion["days_detail"][index]:
            continue
        if snapshot["days_detail"][index][1]!=suggestion["days_detail"][index][1]:
            continue
        if not suggestion.get("applied") and snapshot["days_detail"][index][0]=="Dia livre" and suggestion["days_detail"][index][0]!="Dia livre":
            continue
        if item["day"] in occupied:
            continue
        activity_map=_assignment_activities(item)
        ids=[k for k in item["destination_ids"] if k in selected and (k not in dated or
             (k=="italy_rome" and activity_map.get(k) and
              not set(activity_map[k]) & set(dated[k]["attractions"])))]
        if ids:
            mapped={k:list(activity_map.get(k,[])) for k in ids}
            projected={**item,"destination_ids":ids,"activities_by_destination":mapped,
                       "activity_ids":list(dict.fromkeys(a for values in mapped.values() for a in values))}
            if ids!=item["destination_ids"]:
                projected.update(title="",description="",legs=[],group_note=None,
                                 visit_minutes_range=None,mode="a definir",attention="logistics")
            if "mode" in manual:
                projected.update(legs=[], group_note=None, visit_minutes_range=None,
                                 mode=manual["mode"], attention="logistics")
            result.append(projected)
    return result


def wishlist_coverage(wishes, snapshot, visits, suggestion=None, departure_date=None):
    """Independent composition, official-visit and explicitly applied day states."""
    selected=set(snapshot["itinerary_place_ids"])
    official={v["destination_id"]:v for v in visits if v["stage"]==ITALY}
    days={}
    discarded={w["destination_id"] for w in wishes if w["priority"]=="discarded"}
    for item in matching_assignments(snapshot,suggestion,visits,departure_date,discarded_ids=discarded):
        for key in item["destination_ids"]:
            days.setdefault(key,[]).append(item["day"])
    return [{"destination_id":w["destination_id"],"priority":w["priority"],
             "selected":w["destination_id"] in selected,
             "official":w["destination_id"] in official,
             "exact_date":official.get(w["destination_id"],{}).get("exact_date"),
             "suggested_days":days.get(w["destination_id"],[])}
            for w in wishes]


def adoption_choices(snapshot, visits, wishes, suggestion=None, departure_date=None, adopted=None):
    """Partition new additions; existing official visits are never removed here.

    Legacy templates retain their original behavior. For a personalized
    program (or a previously adopted composition), a new unallocated visit
    must be explicitly selected as an undated pending visit.
    """
    selected=snapshot["itinerary_place_ids"]
    existing={v["destination_id"] for v in visits if v["stage"]==ITALY}
    discarded={w["destination_id"] for w in wishes if w["priority"]=="discarded"}
    assigned={key for item in matching_assignments(snapshot,suggestion,visits,departure_date,discarded_ids=discarded)
              for key in item["destination_ids"]}
    personalized=bool(suggestion)
    prior=set(adopted["itinerary_place_ids"]) if adopted else set()
    result={"allocated":[],"pending":[],"discarded":[],"existing":[]}
    for key in selected:
        if key in existing:
            result["existing"].append(key)
        elif key in discarded:
            result["discarded"].append(key)
        elif key not in prior and (key in assigned or not personalized):
            result["allocated"].append(key)
        else:
            result["pending"].append(key)
    return result


def suggest_program(data, transfers, snapshot, wishes, plan):
    """Build one conservative alternative in the already chosen night layout.

    Priority orders distinct coastal outings; a full day is a qualitative
    allocation, not a measured duration or a guarantee of return. Arrival,
    transfers, departure, reserved official dates and a coastal rest day are
    protected. Group durations come from ITA02 and exclude external travel.
    """
    selected=set(snapshot["itinerary_place_ids"])
    places={p["id"]:p["name"] for p in data["itinerary_places"]}
    priority={w["destination_id"]:w["priority"] for w in wishes if w["destination_id"] in places}
    available={key for key in selected if priority.get(key)!="discarded"}
    groups={g["id"]:g for g in data["optional_groups"]}
    legs={l["id"]:l for l in transfers["legs"]}
    base=snapshot["coast_base_proposed"]
    base_id="italy_"+base
    rome,coast,naples=(snapshot[k] for k in ("rome_nights","coast_nights","naples_nights"))
    coast_name=places[base_id]
    start=date.fromisoformat(plan["departure_date"])
    occupied={}
    for v in plan.get("flexible_visits",[]):
        if v["stage"]!=ITALY or not v.get("exact_date"):
            continue
        day=(date.fromisoformat(v["exact_date"])-start).days+1
        if 1<=day<=snapshot["days"]:
            occupied.setdefault(day,[]).append(v["destination_id"])
    dated={v["destination_id"] for v in plan.get("flexible_visits",[])
           if v["stage"]==ITALY and v.get("exact_date")}
    available-=dated-{"italy_rome"}
    dated_rome=next((v for v in plan.get("flexible_visits",[]) if v["stage"]==ITALY and
                     v["destination_id"]=="italy_rome" and v.get("exact_date")),None)
    rows=[]
    assignments=[]
    reasons={key:"Visita oficial com data preservada; consulte o organizador."
             for key in dated}
    def append(row):
        rows.append(row)
    def free(place):
        return ["Dia livre",place,"Descanso, praia ou experiências à escolha.","low","a definir","flex"]
    def protected(place):
        return ["Dia flexível",place,"Tempo disponível para compromissos, descanso ou experiências à escolha.",
                "low","a definir","flex"]
    def item(ids,title,description,effort,mode,attention,*,group=None,leg_ids=(),activity_ids=()):
        reference=groups.get(group)
        refs=[legs[key] for key in leg_ids if key in legs and base in legs[key].get("base_ids",[])]
        return {"destination_ids":ids,"activity_ids":list(activity_ids),
                "activities_by_destination":{key:[a for a in activity_ids if a.split("__",1)[0]==key] for key in ids},
                "title":title,"description":description,"effort":effort,
                "mode":mode,"attention":attention,"visit_minutes_range":reference["visit_minutes_range"] if reference else None,
                "group_note":reference["note"] if reference else None,
                "legs":[{"label":l["label"],"mode":l["mode"],"operator_minutes":l["operator_minutes"],
                         "risks":l["risks"],"source_url":l["source_url"],"checked_at":l["checked_at"]} for l in refs]}
    def assign(candidate,place):
        append([candidate["title"],place,candidate["description"],candidate["effort"],
                candidate["mode"],candidate["attention"]])
        assignments.append({**candidate,"day":len(rows)})
    append(["Chegada","Roma","Instalação, caminhada leve e jantar; horário depende do voo.","low","leonardo","flex"])
    roman=[
        item(["italy_rome"],"Roma antiga","Coliseu e Fórum Romano, com pausas.","high","walk","reservation",group="rome_ancient",activity_ids=("italy_rome__1",)),
        item(["italy_rome"],"Vaticano","Museus e São Pedro conforme ingressos e disposição.","high","metro_walk","reservation",activity_ids=("italy_rome__2",)),
        item(["italy_rome"],"Centro histórico","Panteão, Trevi e tempo livre para gastronomia.","medium","walk","flex",group="rome_centre",activity_ids=("italy_rome__3",)),
    ] if "italy_rome" in available else []
    if dated_rome:
        chosen=set(dated_rome["attractions"])
        roman=[c for c in roman if not chosen.intersection(c["activity_ids"])]
        if "italy_rome__5" not in chosen:
            roman.append(item(["italy_rome"],"Villa Borghese e Pincio","Parque, mirantes e uma pausa tranquila.",
                              "low","walk","flex",group="rome_relax",activity_ids=("italy_rome__5",)))
        for candidate in roman:
            candidate["description"]="Alternativa editorial não agendada: "+candidate["description"]
    for day in range(2,rome+1):
        if day in occupied:
            append(protected("Roma"))
        elif roman and not (rome>=5 and day==rome):
            assign(roman.pop(0),"Roma")
        else:
            append(free("Roma"))
    if roman:
        reasons["italy_rome"]="Nem todas as experiências clássicas cabem nas noites de Roma."
    append(["Troca de hospedagem",coast_name,
            "Trem Roma–Salerno"+("; conexão terrestre ou ferry para "+coast_name if base!="salerno" else "")+
            ". Reserve tempo para malas, espera e check-in; não é dia inteiro de turismo.",
            "medium","rail" if base=="salerno" else "rail_bus_or_ferry","logistics"])
    candidates=[]
    def add(keys,title,desc,effort,mode,attention,*,activity_ids=(),**kwargs):
        ids=["italy_"+k for k in keys if "italy_"+k in available]
        if ids:
            candidates.append(item(ids,title,desc,effort,mode,attention,
                                   activity_ids=[a for a in activity_ids if a.split("__",1)[0] in ids],**kwargs))
    if {"italy_maiori","italy_minori"}<=available:
        add(["maiori","minori"],"Maiori e Minori","Orla, gastronomia e caminho dos limões se adequado; planeje a volta.",
            "medium","walk_or_optional_ferry","weather",group="maiori_minori",leg_ids=("maiori_minori",),
            activity_ids=("italy_maiori__3","italy_minori__4"))
    else:
        for name in ("maiori","minori"):
            add([name],places["italy_"+name],"Praia, orla e gastronomia; acesso e retorno a confirmar.",
                "low","ferry_or_bus","weather",leg_ids=("maiori_minori",) if base in ("maiori","minori") and base!=name else (),
                activity_ids=("italy_"+name+"__2",))
    if {"italy_amalfi","italy_ravello"}<=available:
        add(["amalfi","ravello"],"Amalfi e Ravello","Centro de Amalfi e jardins de Ravello; separar se a subida ou o retorno apertarem.",
            "high","ferry_bus","weather",group="amalfi_ravello",leg_ids=("base_amalfi","base_ravello"),
            activity_ids=("italy_amalfi__1","italy_ravello__1"))
    else:
        add(["amalfi"],"Amalfi","Centro histórico e litoral, com pausa para almoço.","medium","ferry_or_bus","weather",leg_ids=("base_amalfi",),activity_ids=("italy_amalfi__1","italy_amalfi__2"))
        add(["ravello"],"Ravello","Jardins e mirantes; transporte terrestre via Amalfi e última volta a confirmar.",
            "medium","ferry_bus","weather",leg_ids=("base_ravello",),activity_ids=("italy_ravello__1",))
    add(["positano"],"Positano","Centro, praia e tempo livre; confirme a volta antes de sair.",
        "medium","ferry_or_bus","weather",group="positano_relax",leg_ids=("base_positano",),activity_ids=("italy_positano__1","italy_positano__2"))
    add(["capri"],"Capri (condicionado)","Dia dedicado à ilha somente com mar, tarifas e retorno adequados. Plano B: descanso na costa.",
        "medium","optional_ferry","weather",leg_ids=("base_capri",),activity_ids=("italy_capri__1",))
    add(["pompeii"],"Pompeia (condicionado)","Dia dedicado ao sítio arqueológico; acesso via Salerno/Nápoles e retorno a verificar.",
        "high","train_or_ferry","logistics",leg_ids=("base_pompeii",),activity_ids=("italy_pompeii__1",))
    if base=="salerno":
        add(["salerno"],"Salerno","Centro histórico e orla, sem transfer adicional.","low","walk","flex",activity_ids=("italy_salerno__1","italy_salerno__2"))
    elif "italy_salerno" in available:
        reasons["italy_salerno"]="Passar por Salerno na transferência não equivale a visitar; ida e volta dedicada não qualificada."
    def rank(c):
        levels=[RANK.get(priority.get(k),3) for k in c["destination_ids"]]
        return (min(levels),-levels.count(0),-levels.count(1))
    candidates.sort(key=rank)
    coast_days=list(range(rome+2,rome+coast+1))
    open_days=[day for day in coast_days if day not in occupied]
    # Keep one full flexible day whenever the layout has room.
    rest_day=open_days[-1] if len(open_days)>=3 else None
    previous_high=False
    for day in coast_days:
        if day in occupied:
            append(protected(coast_name))
            previous_high=False
        elif day==rest_day or not candidates:
            append(free(coast_name))
            previous_high=False
        else:
            index=next((i for i,c in enumerate(candidates) if not previous_high or c["effort"]!="high"),None)
            if index is None:
                append(free(coast_name))
                previous_high=False
            else:
                candidate=candidates.pop(index)
                assign(candidate,coast_name)
                previous_high=candidate["effort"]=="high"
    for candidate in candidates:
        for key in candidate["destination_ids"]:
            reasons[key]="Sem dia alocado: capacidade, descanso protegido e alternância de esforço limitam esta distribuição; revise prioridades ou noites."
    if naples:
        append(["Troca de hospedagem","Nápoles","Transfer terrestre, malas, check-in e jantar; horário a confirmar.","low","road_or_bus","logistics"])
        for day in range(rome+coast+2,rome+coast+naples+1):
            if day in occupied:
                append(protected("Nápoles"))
            elif "italy_naples" in available and not any("italy_naples" in a["destination_ids"] for a in assignments):
                assign(item(["italy_naples"],"Nápoles","Centro histórico e gastronomia, em ritmo leve.","low","walk","flex",activity_ids=("italy_naples__1","italy_naples__3")),"Nápoles")
            else:
                append(free("Nápoles"))
    append(["Saída da Itália","A definir","Transfer terrestre e margem para o voo; não depender exclusivamente de ferry.","medium","road_or_bus","flight"])
    if "italy_naples" in available and naples<2:
        reasons["italy_naples"]="Pernoite ou passagem não garante um dia de visita; faltam noites ou logística dedicada."
    assigned={k for a in assignments for k in a["destination_ids"]}
    unallocated=[]
    for key in snapshot["itinerary_place_ids"]:
        if key not in assigned:
            reason=("Marcado como descartado; não sugerido." if priority.get(key)=="discarded"
                    else reasons.get(key,"Hospedagem ou passagem não equivale a passeio; sem dia dedicado nesta proposta."))
            unallocated.append({"destination_id":key,"reason":reason})
    return {"layout":suggestion_layout(snapshot),"days_detail":deepcopy(rows),"assignments":assignments,"unallocated":unallocated,
            "partial_notes":[{"destination_id":k,"reason":v} for k,v in reasons.items() if k in assigned],
            "protected_days":sorted(occupied),"rest_days":[i for i,row in enumerate(rows,1) if row[0]=="Dia livre"]}


def new_visit_activity_choices(snapshot, suggestion, visits, departure_date, new_visits, *, discarded_ids=()):
    """Exact selected IDs, including empty pending visits; no legacy defaults."""
    choices={key:[] for key in new_visits}
    for item in matching_assignments(snapshot,suggestion,visits,departure_date,discarded_ids=discarded_ids):
        for key,activities in _assignment_activities(item).items():
            if key in choices:
                for activity in activities:
                    if activity not in choices[key]:
                        choices[key].append(activity)
    return choices


def edit_suggested_day(suggestion, number, row, destination_ids, activities_by_destination):
    """Update session-only choice; never write official visits."""
    result=deepcopy(suggestion)
    result["applied"]=True
    result["assignments"]=[a for a in result["assignments"] if a["day"]!=number]
    result["days_detail"][number-1]=deepcopy(row)
    if destination_ids:
        mapped={key:list(activities_by_destination.get(key,[])) for key in destination_ids}
        result["assignments"].append({"day":number,"destination_ids":list(destination_ids),
            "activities_by_destination":mapped,
            "activity_ids":list(dict.fromkeys(a for values in mapped.values() for a in values)),
            "title":row[0],"description":row[2],
            "effort":row[3],"mode":row[4],"attention":row[5],
            "visit_minutes_range":None,"group_note":None,"legs":[]})
    result["assignments"].sort(key=lambda a:a["day"])
    return result


def carry_suggestion(suggestion, previous, snapshot):
    """Carry only explicitly preserved days across compatible layout edits.

    The existing snapshot builder owns editorial movement. Match its copied
    rows at the same offset within a stay, never search text to identify a
    destination or guess a new date.
    """
    if not suggestion or not previous or suggestion.get("layout")!=suggestion_layout(previous):
        return suggestion
    if suggestion_layout(previous)==suggestion_layout(snapshot):
        return suggestion
    old=[previous[k] for k in ("rome_nights","coast_nights","naples_nights")]
    new=[snapshot[k] for k in ("rome_nights","coast_nights","naples_nights")]
    selected=set(snapshot["itinerary_place_ids"])
    result=deepcopy(suggestion)
    result["layout"]=suggestion_layout(snapshot)
    result["days_detail"]=deepcopy(snapshot["days_detail"])
    result["assignments"]=[]
    result["unallocated"]=[]
    result["partial_notes"]=[]
    result["protected_days"]=[]
    result["rest_days"]=[i for i,row in enumerate(snapshot["days_detail"],1) if row[0]=="Dia livre"]
    for item in suggestion["assignments"]:
        if not set(item["destination_ids"])<=selected:
            continue
        old_start=new_start=0
        for region,(old_count,new_count) in enumerate(zip(old,new)):
            offset=item["day"]-1-old_start
            if 0<=offset<old_count:
                same_base=region!=1 or previous["coast_base_proposed"]==snapshot["coast_base_proposed"]
                number=new_start+offset+1
                if same_base and offset<new_count and (
                    previous["days_detail"][item["day"]-1]==snapshot["days_detail"][number-1]
                ):
                    result["assignments"].append({**deepcopy(item),"day":number})
                break
            old_start+=old_count
            new_start+=new_count
    return result


# Human-readable editorial snapshot; never parse this text to recover IDs.
NOTE_LABEL="\nObservações pessoais: "


def personal_note(row, baseline):
    text=row[2]
    if NOTE_LABEL in text:
        return text.split(NOTE_LABEL,1)[1]
    if text.startswith(("Experiências: ","Programa: ")):
        return ""
    return text if text!=baseline[2] else ""


def with_personal_note(program, note):
    if not note:
        return program[:550]
    note=note[:550-len(NOTE_LABEL)]
    limit=550-len(NOTE_LABEL)-len(note)
    if len(program)>limit:
        program=program[:max(0,limit-1)]+("…" if limit else "")
    return program+NOTE_LABEL+note


def carry_personal_notes(previous, snapshot):
    """Keep explicit notes on compatible identities, never reinterpret text as IDs."""
    rows=deepcopy(snapshot["days_detail"])
    if not previous:
        return rows
    old=dict(zip(editorial_day_keys(previous),previous["days_detail"]))
    for index,key in enumerate(editorial_day_keys(snapshot)):
        if key in old and NOTE_LABEL in old[key][2]:
            note=old[key][2].split(NOTE_LABEL,1)[1]
            rows[index][2]=with_personal_note(rows[index][2].split(NOTE_LABEL,1)[0],note)
    return rows


def project_structured_program(snapshot, suggestion, catalog, visits=(), departure_date=None, *, discarded_ids=()):
    """Derived rows and eligible IDs, without writing to the plan or adding a schema."""
    from itinerary_flow_model import get_choice
    rows=deepcopy(snapshot["days_detail"])
    if not suggestion:
        return rows,[]
    compatible=suggestion.get("layout")==suggestion_layout(snapshot)
    valid=matching_assignments(snapshot,suggestion,visits,departure_date,discarded_ids=discarded_ids,
                               ignore_day_overrides=True)
    by_day={a["day"]:a for a in valid}
    transfers={1,snapshot["rome_nights"]+1,snapshot["days"]}
    if snapshot["naples_nights"]:
        transfers.add(snapshot["rome_nights"]+snapshot["coast_nights"]+1)
    for day,row in enumerate(rows,1):
        baseline=suggestion["days_detail"][day-1] if compatible else row
        note=personal_note(row,baseline)
        item=by_day.get(day)
        if item:
            mapping=_assignment_activities(item)
            places=[get_choice(catalog,key) for key in item["destination_ids"]]
            title=" e ".join(p["name"] for p in places)
            names=[a["name"] for p in places for a in p["attractions"]
                   if a["id"] in mapping.get(p["id"],[])]
            row[:]=[title,row[1],with_personal_note("Experiências: "+(" · ".join(names) or "A escolher"),note),
                    item["effort"],item["mode"],item["attention"]]
        elif day in transfers:
            row[:]=[baseline[0],row[1],with_personal_note("Programa: "+baseline[2].split(NOTE_LABEL,1)[0].removeprefix("Programa: "),note),
                    baseline[3],baseline[4],baseline[5]]
        else:
            # Invalidated assignments must not retain their old trip title,
            # attractions or evidence as if still eligible.
            title="Dia livre" if baseline[0]=="Dia livre" else "Dia flexível"
            row[:]=[title,row[1],with_personal_note("Programa: Descanso ou experiências a definir.",note),
                    "low","a definir","flex"]
    effective=matching_assignments(snapshot,suggestion,visits,departure_date,discarded_ids=discarded_ids)
    return rows,effective
