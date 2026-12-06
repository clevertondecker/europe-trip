"""Small, deterministic editorial suggestions; no dates, bookings or plan writes.

The current one-coast-stay contract is deliberately retained. Associations are
returned with this hypothetical suggestion only; text in an existing snapshot
never proves that a destination or an activity is scheduled.
"""
from copy import deepcopy
from datetime import date

RANK={"must_visit":0,"interested":1,"maybe":2,"discarded":4}
ITALY="Itália"


def wishlist_coverage(wishes, snapshot, visits, suggestion=None):
    """Independent composition, official-visit and proposed-day states."""
    selected=set(snapshot["itinerary_place_ids"])
    official={v["destination_id"]:v for v in visits if v["stage"]==ITALY}
    days={}
    if suggestion and snapshot["days_detail"]==suggestion["days_detail"]:
        for item in suggestion["assignments"]:
            for key in item["destination_ids"]:
                days.setdefault(key,[]).append(item["day"])
    return [{"destination_id":w["destination_id"],"priority":w["priority"],
             "selected":w["destination_id"] in selected,
             "official":w["destination_id"] in official,
             "exact_date":official.get(w["destination_id"],{}).get("exact_date"),
             "suggested_days":days.get(w["destination_id"],[])}
            for w in wishes]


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
    available-=dated
    rows=[]
    assignments=[]
    reasons={key:"Visita oficial com data preservada; consulte o organizador."
             for key in dated}
    def append(row):
        rows.append(row)
    def free(place):
        return ["Dia livre",place,"Descanso, praia ou experiências à escolha.","low","a definir","flex"]
    def protected(place):
        return ["Visita oficial existente",place,"Consulte o organizador para a data e as atrações escolhidas.",
                "low","a definir","flex"]
    def item(ids,title,description,effort,mode,attention,*,group=None,leg_ids=()):
        reference=groups.get(group)
        refs=[legs[key] for key in leg_ids if key in legs and base in legs[key].get("base_ids",[])]
        return {"destination_ids":ids,"title":title,"description":description,"effort":effort,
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
        item(["italy_rome"],"Roma antiga","Coliseu e Fórum Romano, com pausas.","high","walk","reservation",group="rome_ancient"),
        item(["italy_rome"],"Vaticano","Museus e São Pedro conforme ingressos e disposição.","high","metro_walk","reservation"),
        item(["italy_rome"],"Centro histórico","Panteão, Trevi e tempo livre para gastronomia.","medium","walk","flex",group="rome_centre"),
    ] if "italy_rome" in available else []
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
    def add(keys,title,desc,effort,mode,attention,**kwargs):
        ids=["italy_"+k for k in keys if "italy_"+k in available]
        if ids:
            candidates.append(item(ids,title,desc,effort,mode,attention,**kwargs))
    if {"italy_maiori","italy_minori"}<=available:
        add(["maiori","minori"],"Maiori e Minori","Orla, gastronomia e caminho dos limões se adequado; planeje a volta.",
            "medium","walk_or_optional_ferry","weather",group="maiori_minori",leg_ids=("maiori_minori","salerno_maiori","salerno_minori"))
    else:
        for name in ("maiori","minori"):
            add([name],places["italy_"+name],"Praia, orla e gastronomia; acesso e retorno a confirmar.",
                "low","ferry_or_bus","weather",leg_ids=("maiori_minori","salerno_"+name))
    if {"italy_amalfi","italy_ravello"}<=available:
        add(["amalfi","ravello"],"Amalfi e Ravello","Centro de Amalfi e jardins de Ravello; separar se a subida ou o retorno apertarem.",
            "high","ferry_bus","weather",group="amalfi_ravello",leg_ids=("base_amalfi","base_ravello"))
    else:
        add(["amalfi"],"Amalfi","Centro histórico e litoral, com pausa para almoço.","medium","ferry_or_bus","weather",leg_ids=("base_amalfi",))
        add(["ravello"],"Ravello","Jardins e mirantes; transporte terrestre via Amalfi e última volta a confirmar.",
            "medium","ferry_bus","weather",leg_ids=("base_ravello",))
    add(["positano"],"Positano","Centro, praia e tempo livre; confirme a volta antes de sair.",
        "medium","ferry_or_bus","weather",group="positano_relax",leg_ids=("base_positano",))
    add(["capri"],"Capri (condicionado)","Dia dedicado à ilha somente com mar, tarifas e retorno adequados. Plano B: descanso na costa.",
        "medium","optional_ferry","weather",leg_ids=("base_capri",))
    add(["pompeii"],"Pompeia (condicionado)","Dia dedicado ao sítio arqueológico; acesso via Salerno/Nápoles e retorno a verificar.",
        "high","train_or_ferry","logistics",leg_ids=("base_pompeii",))
    if base=="salerno":
        add(["salerno"],"Salerno","Centro histórico e orla, sem transfer adicional.","low","walk","flex")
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
            reasons[key]="Sem dia livre suficiente nesta distribuição; priorize, amplie a estadia ou substitua um passeio."
    if naples:
        append(["Troca de hospedagem","Nápoles","Transfer terrestre, malas, check-in e jantar; horário a confirmar.","low","road_or_bus","logistics"])
        for day in range(rome+coast+2,rome+coast+naples+1):
            if day in occupied:
                append(protected("Nápoles"))
            elif "italy_naples" in available and not any("italy_naples" in a["destination_ids"] for a in assignments):
                assign(item(["italy_naples"],"Nápoles","Centro histórico e gastronomia, em ritmo leve.","low","walk","flex"),"Nápoles")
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
    return {"days_detail":deepcopy(rows),"assignments":assignments,"unallocated":unallocated,
            "partial_notes":[{"destination_id":k,"reason":v} for k,v in reasons.items() if k in assigned],
            "protected_days":sorted(occupied),"rest_days":[i for i,row in enumerate(rows,1) if row[0]=="Dia livre"]}
