"""Italy honeymoon candidates: pure, audited and read-only relative to TripPlan.

No booking, no official itinerary modification and no 2027 availability claims.
"""
from __future__ import annotations

from decimal import Decimal,InvalidOperation
from pathlib import Path
import json

FILE=Path(__file__).resolve().parent/"data"/"italy_honeymoon_research_2027.json"
UNITS={"person_oneway":1,"person_each_way":2,"person_roundtrip":1,
       "person_ticket":1}

# These are the existing airport-ground-transfer samples, not flights.
AIRPORT_TICKET_IDS=frozenset(("fco_termini","naples_alibus"))
AIRPORT_ALLOCATIONS=("italy","airfare")
ITALY_COST_INPUTS={
    "rome_hotel_night":"Hotel Roma (€ por noite do casal)",
    "coast_hotel_night":"Hotel Costa Amalfitana (€ por noite do casal)",
    "naples_hotel_night":"Hotel Nápoles (€ por noite do casal)",
    "food_couple_per_day":"Comida e cafés (€ por dia do casal)",
    "extra_local_transport":"Transporte adicional/transfer (€ total casal)",
    "additional_admissions":"Outros passeios e ingressos (€ total casal)",
}



def load_honeymoon(path:Path=FILE)->dict:
    payload=json.loads(path.read_text(encoding="utf-8"))
    validate_honeymoon(payload)
    return payload


def validate_honeymoon(payload):
    """Shared validation for file-backed and supplied public evidence."""
    if payload["schema_version"]!=1 or payload["wedding_date"]!="2027-09-04":
        raise ValueError("Roteiro italiano incompatível")
    ids=[x["id"] for x in payload["prices"]]
    if len(ids)!=len(set(ids)):raise ValueError("Referência duplicada")
    for price in payload["prices"]:
        if (price["unit"] not in UNITS or price["eur_per_person"]<=0 or
                price["valid_for_2027"] is not False or
                not price["source_url"].startswith("https://")):
            raise ValueError("Tarifa histórica inválida ou sem fonte")
    from datetime import date
    for price in payload["prices"]:
        if price["status"]=="operator_published_2027_schedule":
            period=price["published_period"]
            start,end=date.fromisoformat(period["start"]),date.fromisoformat(period["end"])
            if start.year!=2027 or end.year!=2027 or start>end:
                raise ValueError("Temporada publicada inválida")
        if price["status"]=="operator_published_2027_tariff":
            start=date.fromisoformat(price["effective_from"])
            if start.year!=2027 or price["category"]!="admission":
                raise ValueError("Vigência de tarifa italiana inválida")
    scenarios=payload["scenarios"]
    if {x["id"] for x in scenarios}!={"balanced","economy","experience"}:
        raise ValueError("Três propostas obrigatórias")
    for s in scenarios:
        if (s["days"]!=10 or s["nights"]!=9 or
                s["rome_nights"]+s["coast_nights"]+s["naples_nights"]!=9 or
                len(s["days_detail"])!=10 or not 1<=s["coast_nights"]<=6):
            raise ValueError("Dias e noites não conciliados")
        if len(s["key_paid_refs"])!=len(set(s["key_paid_refs"])) or not set(s["key_paid_refs"])<=set(ids):
            raise ValueError("Referências de custos inválidas")
    if len({b["id"] for b in payload["coast_bases"]})!=len(payload["coast_bases"]):
        raise ValueError("Bases duplicadas")
    if any(b["hotel_five_nights_eur"] is not None for b in payload["coast_bases"]):
        raise ValueError("Não cotar hotel sem preço válido para a data")
    places=payload.get("itinerary_places",[])
    ids={p["id"] for p in places}
    if len(places)!=10 or len(ids)!=len(places):
        raise ValueError("Catálogo italiano incompleto ou duplicado")
    activity_ids=set()
    for place in places:
        if not isinstance(place["name"],str) or not place["id"].startswith("italy_"):
            raise ValueError("Destino italiano inválido")
        if not place.get("attractions"):
            raise ValueError("Destino sem atrações")
        for a in place["attractions"]:
            if not a["id"].startswith(place["id"]+"__") or a["id"] in activity_ids:
                raise ValueError("Atração italiana duplicada ou incompatível")
            activity_ids.add(a["id"])
    validate_italy_details(payload)
    for scenario in scenarios:
        chosen=scenario.get("itinerary_place_ids",[])
        if not chosen or len(set(chosen))!=len(chosen) or not set(chosen)<=ids:
            raise ValueError("Proposta italiana com destinos não catalogados")
        if "italy_rome" not in chosen or "italy_amalfi" not in chosen:
            raise ValueError("Proposta sem Roma ou Amalfi")


def preview_nights(scenario:dict,extra_night:bool=False)->dict:
    """Nine nights means 10 calendar days, ten nights means 11 in this proposal."""
    return {"rome":scenario["rome_nights"],
            "coast":scenario["coast_nights"]+int(extra_night),
            "naples":scenario["naples_nights"],
            "nights":scenario["nights"]+int(extra_night),
            "calendar_days":scenario["days"]+int(extra_night),
            "requires_official_italy_days_change":bool(extra_night)}


def visit_transport_reference_ids(payload,base,destination_id):
    """Existing FIN03B references for a selected visit, not a chosen mode.

    Do not reuse a transfer to the overnight base as a day-trip reference.
    Unknown pairs have no automatic price.
    """
    if destination_id=="italy_"+base:
        return ()
    if destination_id=="italy_capri" and base in {"maiori","minori","amalfi","salerno"}:
        keys=(base+"_capri_rt","capri_landing")
    elif destination_id in ("italy_amalfi","italy_positano"):
        keys=(base+"_"+destination_id.removeprefix("italy_")+"_rt",)
    else:
        return ()
    available={p["id"] for p in payload["prices"]}
    return tuple(k for k in keys if k in available)


def ticket_sample(payload:dict,scenario_id:str,travelers:int=2,*,snapshot=None,visits=None)->dict:
    """Distinct published references, not quotes for a specific travel date."""
    if type(travelers) is not int or travelers<1:raise ValueError("Invalid party size")
    s=next((x for x in payload["scenarios"] if x["id"]==scenario_id),None)
    if s is None:raise ValueError("Cenário desconhecido")
    prices={x["id"]:x for x in payload["prices"]}
    items=[]
    keys=s["key_paid_refs"]
    if snapshot is not None:
        if snapshot["variant"]!=scenario_id:
            raise ValueError("Proposta e variante incompatíveis")
        # Only historical references matching the actual base and selected
        # experiences; unresearched legs remain in the manual/remaining costs.
        base=snapshot["coast_base_proposed"]
        selected={v["destination_id"] for v in (visits or [])}
        activities={a for v in (visits or []) for a in v["attractions"]}
        keys=["fco_termini","rome_salerno"]
        transfers={"maiori":"salerno_maiori","minori":"salerno_minori","amalfi":"salerno_amalfi"}
        if base in transfers:
            keys.append(transfers[base])
        if snapshot["naples_nights"]:
            keys.append("naples_alibus")
        for activity,ref in (("italy_rome__1","colosseum_forum"),
                             ("italy_rome__2","vatican_online"),
                             ("italy_rome__3","pantheon"),
                             ("italy_pompeii__1","pompeii_express")):
            if activity in activities:
                keys.append(ref)
        for destination in ("italy_amalfi","italy_positano","italy_capri"):
            if destination in selected:
                keys.extend(visit_transport_reference_ids(payload,base,destination))
    for key in keys:
        p=prices[key]
        subtotal=Decimal(str(p["eur_per_person"]))*UNITS[p["unit"]]*travelers
        items.append({"id":p["id"],"name":p["name"],
                      "couple_sample_eur":float(subtotal),
                      "status":p["status"],"url":p["source_url"],
                      "notes":p["notes"],"unit":p["unit"],
                      **({"published_period":p["published_period"]} if "published_period" in p else {}),
                      **({"effective_from":p["effective_from"]} if "effective_from" in p else {})})
    total=sum(Decimal(str(x["couple_sample_eur"])) for x in items)
    return {"scenario_id":scenario_id,"known_sample_subtotal_eur":float(total),
            "items":items,"is_complete_cost":False,
            "ticket_prices_valid_for_2027":False,
            "missing":[
                "Hospedagem Roma e costa", "Todas as refeições e cafés",
                "Transporte urbano, bagagens e acesso ao hotel",
                "Transporte terrestre alternativo a ferries",
                "Transfer até aeroporto de Nápoles",
                "Voos Itália–França e internacional já em verba aérea",
                "Ferry e ingressos opcionais, previsões e taxas não cotadas"
            ]}


def capri_base_reference(payload:dict,base:str)->dict:
    """One monetary source for comparison and optional itinerary samples."""
    refs={r["id"]:r for r in payload["prices"]}
    fare=refs[base+"_capri_rt"]
    tax=refs["capri_landing"]
    amount=sum(Decimal(str(row["eur_per_person"]))*2*UNITS[row["unit"]]
               for row in (fare,tax))
    period=fare.get("published_period")
    return {"couple_eur":float(amount),
            "season_label":("grade publicada "+period["start"]+" a "+period["end"]
                            if period else "grade 2026"),
            "connection":"troca em Amalfi" if base in {"maiori","minori"} else "direto",
            "tax_note":"Taxa sazonal de desembarque incluída; confirmar condições da data."}


def optional_comparison(payload:dict)->list[dict]:
    p={r["id"]:r for r in payload["prices"]}
    def total(x:str,legs:int=1)->float:
        row=p[x]
        return float(Decimal(str(row["eur_per_person"]))*2*UNITS[row["unit"]]*legs)
    return [
        {"id":"capri_from_amalfi","title":"Capri via Amalfi, NLG, ida+volta",
         "known_ticket_reference_eur":capri_base_reference(payload,"amalfi")["couple_eur"],
         "extra_needed":"Grade publicada 01/04–03/11/2027; acesso a Amalfi, passeio terrestre, alimentação, clima e confirmação da data"},
        {"id":"capri_from_maiori","title":"Capri via Maiori, NLG, ida+volta",
         "known_ticket_reference_eur":capri_base_reference(payload,"maiori")["couple_eur"],
         "extra_needed":"Viagem de 2026 até 30/09; troca em Amalfi, passeio terrestre, 2027 e clima"},
        {"id":"capri_from_minori","title":"Capri via Minori, NLG, ida+volta",
         "known_ticket_reference_eur":capri_base_reference(payload,"minori")["couple_eur"],
         "extra_needed":"Grade 2026; troca em Amalfi, transporte na ilha, clima e confirmação 2027"},
        {"id":"capri_from_salerno","title":"Capri via Salerno Molo Manfredi, NLG, ida+volta",
         "known_ticket_reference_eur":capri_base_reference(payload,"salerno")["couple_eur"],
         "extra_needed":"Grade publicada 01/04–03/11/2027; confirmar data, bagagem, acesso ao porto, clima e transporte na ilha"},
        {"id":"pompeii","title":"Pompeia Express para dois",
         "known_ticket_reference_eur":total("pompeii_express"),
         "extra_needed":"Trem/ônibus, último horário, guia, bagagens e tempo do passeio"},
    ]


def priced_visit_scope(visits)->list:
    """Canonical selection only: dates/editorial text do not determine ticket prices."""
    return sorted((v["destination_id"],sorted(v["attractions"])) for v in (visits or []))


def manual_italy_cost(payload:dict,scenario_id:str,values:dict,
                      eurfx:float,extra_night:bool=False,*,remaining_allowance_eur=None,
                      airfare_covered_ticket_ids=(),snapshot=None,visits=None)->dict:
    """Only for a user-supplied Italian-period sensitivity; not global total."""
    try:
        rate=Decimal(str(eurfx))
        if not rate.is_finite() or rate<=0:raise ValueError()
    except (InvalidOperation,TypeError,ValueError):
        raise ValueError("Câmbio inválido")
    scenario=next((x for x in payload["scenarios"] if x["id"]==scenario_id),None)
    if not scenario:raise ValueError("Cenário inválido")
    if snapshot is not None:
        if extra_night or snapshot["variant"]!=scenario_id:
            raise ValueError("Use a distribuição da proposta sem noite adicional duplicada")
        scenario=snapshot
    sample=ticket_sample(payload,scenario_id,snapshot=snapshot,visits=visits)
    excluded=set(airfare_covered_ticket_ids)
    available={r["id"] for r in sample["items"]}&AIRPORT_TICKET_IDS
    if not excluded<=available:
        raise ValueError("Somente traslados de aeroporto presentes na amostra podem ser cobertos pela verba aérea.")
    included=sum((Decimal(str(r["couple_sample_eur"])) for r in sample["items"]
                  if r["id"] not in excluded),Decimal(0))
    categories=("rome_hotel_night","coast_hotel_night",
                "naples_hotel_night","food_couple_per_day",
                "extra_local_transport","additional_admissions")
    user={}
    missing=[]
    for key in categories:
        if key=="naples_hotel_night" and scenario["naples_nights"]==0:
            continue
        v=values.get(key)
        if v is None:
            missing.append(key)
            user[key]=None
            continue
        try:amt=Decimal(str(v))
        except (InvalidOperation,TypeError,ValueError) as exc:
            raise ValueError("Despesa manual inválida") from exc
        if not amt.is_finite() or amt<0:raise ValueError("Despesa manual inválida")
        user[key]=amt
    # Explicitly entered zero is a real value; None means unknown.
    weights={"rome_hotel_night":scenario["rome_nights"],
             "coast_hotel_night":scenario["coast_nights"]+int(extra_night),
             "naples_hotel_night":scenario["naples_nights"],
             "food_couple_per_day":scenario["days"]+int(extra_night),
             "extra_local_transport":1,"additional_admissions":1}
    components={key:None if value is None else value*weights[key]
                for key,value in user.items()}
    if remaining_allowance_eur is not None:
        from money_units import amount
        components["remaining_allowance"]=amount(remaining_allowance_eur)
    components["known_tickets"]=included
    subtotal=sum((value for value in components.values() if value is not None),Decimal(0))
    return {"status":"complete_user_inputs_not_full_trip" if not missing else "partial",
            "missing_manual_inputs":missing,
            "known_tickets_eur":float(included),
            "airfare_covered_ticket_ids":sorted(excluded),
            "airfare_covered_sample_eur":round(float(Decimal(str(sample["known_sample_subtotal_eur"]))-included),2),
            "components_eur":{key:None if value is None else float(value) for key,value in components.items()},
            "manual_plus_known_reference_eur":round(float(subtotal),2),
            "illustrative_italy_total_eur":round(float(subtotal),2) if not missing else None,
            "illustrative_italy_total_brl":round(float(subtotal*rate),2) if not missing else None,
            "global_budget_unchanged":True,
            "flight_double_count_prevented":True,
            "complete_2027_quote":False,
            "extra_night_included":bool(extra_night),
            "window":preview_nights(scenario,extra_night),
            "snapshot":snapshot,
             "priced_visit_scope":priced_visit_scope(visits) if snapshot is not None else None,
             "other_missing":sample["missing"]}


def italy_itinerary_places(payload:dict|None=None)->list[dict]:
    """One reference catalog in the same file as the honeymoon scenarios."""
    from copy import deepcopy
    data=payload if payload is not None else load_honeymoon()
    places=deepcopy(data["itinerary_places"])
    # Expand only the read model; original documentary records stay unique.
    for place in places:
        place["attractions"].extend(deepcopy(related_italy_experiences(data,place["id"])))
    return places


def proposal_snapshot(payload:dict,scenario_id:str)->dict:
    """Freeze the complete *proposal*, not a booking, for a traveler's review."""
    from copy import deepcopy
    sc=next((x for x in payload["scenarios"] if x["id"]==scenario_id),None)
    if sc is None:
        raise ValueError("Proposta italiana desconhecida")
    return {
        "variant":sc["id"],"label":sc["label"],
        "status":"proposta exploratória","source_retrieved_at":payload["retrieved_at"],
        "days":sc["days"],"nights":sc["nights"],
        "rome_nights":sc["rome_nights"],"coast_nights":sc["coast_nights"],
        "naples_nights":sc["naples_nights"],"coast_base_proposed":sc["coast_base"],
        "itinerary_place_ids":deepcopy(sc["itinerary_place_ids"]),
        "days_detail":deepcopy(sc["days_detail"]),
        "reserved":False,"hotel_confirmed":False,
    }



def flexible_proposal_snapshot(payload:dict,scenario_id:str,*,rome_nights:int,
                               coast_nights:int,naples_nights:int,coast_base:str,
                               itinerary_place_ids:list[str]|None=None,
                               days_detail:list[list[str]]|None=None,reset_editorial:bool=False,
                               previous_snapshot:dict|None=None,simulation_only:bool=False,
                               day_overrides:dict|None=None)->dict:
    """Build an editable hypothesis in the existing snapshot format.

    The original research remains immutable. No dates, bookings, ticket prices
    or attendance are inferred from a changed distribution. Free days are
    explicit editorial rows rather than unscheduled obligations.
    """
    from copy import deepcopy

    original=proposal_snapshot(payload,scenario_id)
    if previous_snapshot is not None:
        if previous_snapshot["variant"]!=scenario_id:
            raise ValueError("O programa anterior pertence a outro estilo")
        original=deepcopy(previous_snapshot)
    counts=(rome_nights,coast_nights,naples_nights)
    if (any(type(n) is not int for n in counts) or
            rome_nights<1 or coast_nights<1 or naples_nights<0 or
            not (7 if simulation_only else 9)<=sum(counts)<=14):
        raise ValueError("Distribua de "+("7" if simulation_only else "9")+" a 14 noites entre Roma e a costa; Nápoles é opcional")
    bases={b["id"]:b["label"] for b in payload["coast_bases"]}
    if coast_base not in bases:
        raise ValueError("Base costeira não pesquisada")
    places={p["id"]:p["name"] for p in payload["itinerary_places"]}
    same_distribution=(counts==(original["rome_nights"],original["coast_nights"],
                                original["naples_nights"]) and
                       coast_base==original["coast_base_proposed"])
    if itinerary_place_ids is None:
        # Keep existing selected stops when changing duration; only remove
        # the former overnight base and the overnight-only Naples stop.
        ids=list(original["itinerary_place_ids"])
        if coast_base!=original["coast_base_proposed"]:
            previous="italy_"+original["coast_base_proposed"]
            ids=[x for x in ids if x!=previous]
            if "italy_"+coast_base not in ids:
                ids.insert(1,"italy_"+coast_base)
        if naples_nights and "italy_naples" not in ids:
            ids.append("italy_naples")
        elif not naples_nights and original["naples_nights"]:
            ids=[x for x in ids if x!="italy_naples"]
    else:
        ids=deepcopy(itinerary_place_ids)
    required={"italy_rome","italy_"+coast_base}
    if naples_nights:
        required.add("italy_naples")
    if (not isinstance(ids,list) or any(not isinstance(x,str) for x in ids) or
            len(ids)!=len(set(ids)) or not required<=set(ids) or
            not set(ids)<=set(places)):
        raise ValueError("Destinos incompatíveis com as hospedagens ou o catálogo")
    nights=sum(counts)
    if days_detail is None:
        if same_distribution and ids==original["itinerary_place_ids"] and not reset_editorial:
            program=original["days_detail"]
        else:
            def free(place):
                return ["Dia livre",place,"Descanso, praia ou experiências à escolha.",
                        "low","a definir","flex"]
            def transfer(title,place,description):
                return [title,place,description,"low","a definir","logistics"]
            def fit(rows,capacity,place):
                # Do not silently discard a template activity on shortening.
                rows=deepcopy(rows)
                # Only explicitly free generated rows can be removed automatically.
                while len(rows)>capacity and len(rows)>1 and rows[-1][0]=="Dia livre" and rows[-1][2]=="Descanso, praia ou experiências à escolha.":
                    rows.pop()
                if len(rows)>capacity:
                    raise ValueError("Menos noites em "+place+
                                     ": revise o programa editorial antes de aplicar")
                return deepcopy(rows)+[free(place) for _ in range(capacity-len(rows))]
            old_rome=original["rome_nights"]
            old_coast=original["coast_nights"]
            old_rows=original["days_detail"]
            coast=places["italy_"+coast_base]
            if reset_editorial:
                program=[transfer("Chegada","Roma","Chegada, instalação e descanso.")]
                program.extend(free("Roma") for _ in range(rome_nights-1))
            else:
                program=fit(old_rows[:old_rome],rome_nights,"Roma")
            # Only reuse coastal transport descriptions when the departure
            # base and destination choices are unchanged.
            same_coast=(coast_base==original["coast_base_proposed"] and
                        (set(original["itinerary_place_ids"])-{"italy_naples"})<=
                        (set(ids)-{"italy_naples"}))
            if same_coast and not reset_editorial:
                coastal=deepcopy(old_rows[old_rome:old_rome+old_coast])
                # Flexible/rest days may be removed first when shortening.
                while len(coastal)>coast_nights and len(coastal)>1 and (
                        coastal[-1][0]=="Dia livre" and coastal[-1][2]=="Descanso, praia ou experiências à escolha."
                        or previous_snapshot is None and coastal[-1][5]=="flex"):
                    coastal.pop()
                program.extend(fit(coastal,coast_nights,coast))
            else:
                if previous_snapshot is not None and not reset_editorial:
                    raise ValueError("Mudança de base ou destinos: revise o programa anterior antes de reorganizar")
                program.append(transfer("Troca de base",coast,"Deslocamento e instalação; não é dia inteiro de turismo."))
                program.extend(free(coast) for _ in range(coast_nights-1))
            old_naples=original["naples_nights"]
            if old_naples and not reset_editorial:
                naples_rows=old_rows[old_rome+old_coast:-1]
                if not naples_nights:
                    if previous_snapshot is not None:
                        raise ValueError("Sem noites em Nápoles: revise o programa anterior antes de reorganizar")
                else:
                    program.extend(fit(naples_rows,naples_nights,"Nápoles"))
            elif naples_nights:
                program.append(transfer("Troca de base","Nápoles","Deslocamento e instalação."))
                program.extend(free("Nápoles") for _ in range(naples_nights-1))
            if same_coast and bool(old_naples)==bool(naples_nights) and not reset_editorial:
                program.append(deepcopy(old_rows[-1]))
            else:
                program.append(transfer("Saída da Itália","A definir","Transição para a França; logística a confirmar."))
    else:
        program=deepcopy(days_detail)
    if (not isinstance(program,list) or len(program)!=nights+1 or
            any(not isinstance(row,list) or len(row)!=6 or
                any(not isinstance(value,str) or len(value)>550 for value in row)
                for row in program)):
        raise ValueError("O programa deve conter uma linha editorial para cada dia")
    result = {**original,"days":nights+1,"nights":nights,
            "rome_nights":rome_nights,"coast_nights":coast_nights,
            "naples_nights":naples_nights,"coast_base_proposed":coast_base,
            "itinerary_place_ids":deepcopy(ids),"days_detail":deepcopy(program)}
    from italy_personalization_model import resolve_day_overrides
    overrides = resolve_day_overrides(original, result, day_overrides)
    result.pop("day_overrides", None)
    if overrides:
        result["day_overrides"] = overrides
    return result


def italy_budget_preview(payload,variant,values,eurfx,*,italy_days,remaining_allowance_eur=None,
                         airport_allocations=None,snapshot=None,visits=None):
    """FIN03B: a compatible, explicitly scoped hypothesis; no plan mutation.

    The 11-day option is the existing +1 coast night preview, not an automatic
    extension of TripPlan. Other durations require new research/distributions.
    Unknown remaining costs block adoption even if all six manual inputs exist.
    """
    if type(italy_days) is not int or (snapshot is None and italy_days not in (10,11)):
        raise ValueError("A pesquisa italiana cobre 10 dias ou 11 dias com uma noite adicional.")
    scenario=next((s for s in payload["scenarios"] if s["id"]==variant),None)
    if scenario is None:
        raise ValueError("Proposta italiana desconhecida")
    if snapshot is not None and (snapshot["days"]!=italy_days or snapshot["variant"]!=variant):
        raise ValueError("Distribuição incompatível com a etapa italiana")
    extra=snapshot is None and italy_days==11
    sample=ticket_sample(payload,variant,snapshot=snapshot,visits=visits)
    airport_ids={r["id"] for r in sample["items"]}&AIRPORT_TICKET_IDS
    allocations=airport_allocations or {}
    if set(allocations)-airport_ids or any(v not in (*AIRPORT_ALLOCATIONS,None) for v in allocations.values()):
        raise ValueError("Atribuição de traslado inválida.")
    excluded=[key for key,value in allocations.items() if value=="airfare"]
    preview=manual_italy_cost(payload,variant,values,eurfx,extra_night=extra,
                              remaining_allowance_eur=remaining_allowance_eur,
                              airfare_covered_ticket_ids=excluded,snapshot=snapshot,visits=visits)
    # Missing allocation is NOT permission to assume a cost belongs to Italy.
    # Its sample is visible for illustration but cannot be adopted.
    missing=list(preview["missing_manual_inputs"])
    if remaining_allowance_eur is None:
        missing.append("remaining_allowance")
    if any(allocations.get(k) is None for k in airport_ids):
        missing.append("airport_scope")
    preview["components_eur"].setdefault("remaining_allowance",None)
    coverage=italy_coverage_items(variant) if snapshot is None else [
        "Hospedagem, taxas e alimentação da distribuição escolhida.",
        "Revisar deslocamentos entre bases, alternativas terrestres, bagagens, transporte local e saída ao aeroporto.",
        "Cobrir atividades escolhidas sem referência e diferenças entre tarifas históricas e 2027; excluir opcionais não escolhidas.",
    ]
    if visits:
        selected={a for v in visits for a in v["attractions"]}
        if snapshot is None:
            coverage.append("Sem proposta adotada: os bilhetes do cenário são ilustrativos, não recalculados pelas visitas selecionadas.")
        for place in payload["itinerary_places"]:
            for activity in place["attractions"]:
                quote=activity.get("details",{}).get("advertised_eur")
                if activity["id"] not in selected or not quote:
                    continue
                unit={"person":"pessoa","couple":"casal","boat":"barco"}[quote["unit"]]
                info=activity["details"]
                coverage.append(activity["name"]+" — anúncio "+
                    ("desde " if quote["from"] else "")+
                    f"€{quote['amount']:g}/{unit} em {info['checked_at']}. "
                    "Não somado; confirmar e incluir em Outros passeios ou provisão sem duplicar alimentação. Fonte: "+
                    info["source_url"]+
                    (" · Condições: "+quote["conditions"] if quote.get("conditions") else ""))
                for offer in info.get("alternative_offers",[]):
                    coverage.append("Alternativa (não cumulativa): "+offer["label"]+f" — €{offer['amount']:g}/"+
                        {"person":"pessoa","couple":"casal","boat":"barco"}[offer["unit"]]+". "+offer["conditions"])
    return {**preview,"variant":variant,"label":scenario["label"],
            "coast_base":snapshot["coast_base_proposed"] if snapshot is not None else scenario["coast_base"],
            "window":preview["window"],"fx":eurfx,"source_date":payload["retrieved_at"],
            "airport_allocations":{k:allocations.get(k) for k in sorted(airport_ids)},
            "coverage_items":coverage,
            "missing_inputs":missing,"eligible":not missing,
            "replacement_brl":preview["illustrative_italy_total_brl"] if not missing else None}


def italy_coverage_items(variant):
    """Review checklist, derived from the existing itinerary's documented gaps.

    No amount is inferred. Optional visits may be explicitly excluded; the
    allowance covers only local costs not already represented by other inputs.
    """
    common=[
        "Hospedagem, taxas turísticas/hotel e refeições de toda a etapa.",
        "Transporte urbano, acesso hotel/estações/portos, bagagens e contingência terrestre se ferry cancelar.",
        "Variação de tarifas de 2026 para 2027 e taxas locais não incluídas.",
    ]
    specific={
        "balanced":["Maiori → aeroporto de Nápoles: transfer e último trecho não cobertos integralmente.",
                    "Amalfi/Ravello: ônibus, ingressos e retornos; Capri somente se incluída na hipótese."],
        "economy":["Salerno → hotel em Nápoles e acesso ao Alibus/transfer de saída; evitar contar o Alibus duas vezes.",
                   "Maiori/Minori e escolha Pompeia OU Positano: deslocamentos, guias e ingressos se incluídos."],
        "experience":["Minori → Positano e Ravello, retornos e transfer terrestre até aeroporto de Nápoles.",
                      "Capri, jardins e outros passeios opcionais somente se incluídos na hipótese."],
    }
    if variant not in specific:
        raise ValueError("Proposta italiana desconhecida")
    return common+specific[variant]


def italy_confirmation_fingerprint(scope,scenario,reference,values,remaining,preview,sample):
    """Bind consent to actual priced scope, not just a proposal identifier."""
    from hashlib import sha256
    payload=[scope,scenario["id"],reference,values,remaining,
             preview["variant"],preview["coast_base"],preview["window"],preview["fx"],
             preview["source_date"],preview["replacement_brl"],preview["components_eur"],
             preview["airport_allocations"],preview["coverage_items"],sample["items"],preview.get("snapshot")]
    return sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:24]


def validate_italy_details(payload:dict)->None:
    """Validate optional research without changing the saved TripPlan format."""
    from datetime import date
    from math import isfinite
    activities={a["id"]:a for p in payload["itinerary_places"] for a in p["attractions"]}
    refs={p["id"] for p in payload["prices"]}
    places={p["id"] for p in payload["itinerary_places"]}
    def source(row):
        if not row["source_url"].startswith("https://"):
            raise ValueError("Fonte turística inválida")
        date.fromisoformat(row["checked_at"])
    def duration(row):
        bounds=row["visit_minutes_range"]
        if (not isinstance(bounds,list) or len(bounds)!=2
                or any(type(x) is not int for x in bounds)
                or not 10<=bounds[0]<=bounds[1]<=600
                or row["effort"] not in {"low","medium","high"}):
            raise ValueError("Duração editorial ou esforço inválido")
    for a in activities.values():
        r=a.get("details")
        if r is None:
            continue
        source(r)
        duration(r)
        if (r["duration_status"]!="editorial_assumption" or r["valid_for_2027"] is not False
                or r["source_kind"] not in {"official_tourism","operator","local_guide"}
                or not all(isinstance(r[k],str) and r[k].strip()
                           for k in ("category","description","planning"))):
            raise ValueError("Detalhe turístico inválido")
        if r.get("price_ref") is not None and r["price_ref"] not in refs:
            raise ValueError("Referência financeira inexistente")
        if r.get("cost_kind") not in (None,"published","free_public_space","variable_consumption","unknown"):
            raise ValueError("Tipo de custo inválido")
        if r.get("published_minutes_range") is not None:
            duration({**r,"visit_minutes_range":r["published_minutes_range"]})
            if r["source_kind"]!="operator" or not r.get("published"):
                raise ValueError("Duração publicada sem evidência")
        if not set(r.get("related_place_ids",[]))<=places:
            raise ValueError("Destino de referência inexistente")
        quote=r.get("advertised_eur")
        for quote in ([quote] if quote is not None else [])+r.get("alternative_offers",[]):
            if (r["source_kind"]!="operator" or r.get("price_ref") is not None
                or type(quote["amount"]) not in (int,float) or not isfinite(quote["amount"])
                or quote["amount"]<=0 or quote["unit"] not in {"person","couple","boat"}
                or type(quote["from"]) is not bool):
                raise ValueError("Preço anunciado inválido")
    group_ids=set()
    for group in payload.get("optional_groups",[]):
        duration(group)
        ids=group["activity_ids"]
        if (group["id"] in group_ids or not ids or len(ids)!=len(set(ids))
                or not set(ids)<=set(activities)):
            raise ValueError("Agrupamento turístico inválido")
        group_ids.add(group["id"])
    for candidate in payload.get("complementary_destinations",[]):
        source(candidate)
        if candidate["decision"]=="extension":
            if candidate["related_activity_id"] not in activities:
                raise ValueError("Extensão turística inexistente")
        elif candidate["decision"]!="defer" or candidate["related_activity_id"] is not None:
            raise ValueError("Decisão turística inválida")


TRANSFER_FILE=FILE.parent/"italy_transfer_risks_2027.json"


def load_italy_transfers(path:Path=TRANSFER_FILE)->dict:
    """Reject malformed route evidence and any accidental confirmation of a trip."""
    from datetime import date
    from math import isfinite
    payload=json.loads(path.read_text(encoding="utf-8"))
    if payload["schema_version"]!=1:
        raise ValueError("Logística italiana incompatível")
    ids=set()
    bases={"maiori","minori","amalfi","salerno"}
    for leg in payload["legs"]:
        if leg["id"] in ids or not set(leg.get("base_ids",bases))<=bases:
            raise ValueError("Grupo logístico inválido")
        ids.add(leg["id"])
        if (leg["complete_door_to_door_minutes"] is not None or
                leg["actual_2027_total_couple_eur"] is not None or
                leg["return_time_2027_confirmed"] is not False):
            raise ValueError("Deslocamento não confirmado tratado como confirmado")
        for field in ("operator_minutes","known_couple_sample_eur"):
            value=leg[field]
            if value is not None and (type(value) not in (int,float) or
                                      not isfinite(value) or value<0):
                raise ValueError("Referência logística inválida")
        for row in [leg,*leg.get("observations",[])]:
            if not row["source_url"].startswith("https://"):
                raise ValueError("Fonte logística inválida")
            date.fromisoformat(row["checked_at"])
        for observation in leg.get("observations",[]):
            if (observation["valid_for_2027"] is not False or not observation["period"]
                    or not observation["detail"] or observation.get("publication_kind","historical")
                    not in {"historical","published_2027_schedule"}):
                raise ValueError("Observação logística inválida")
    return payload


def related_italy_experiences(payload,place_id):
    """Read-only cross references; the canonical activity ID stays unique."""
    return [a for p in payload["itinerary_places"] if p["id"]!=place_id
            for a in p["attractions"]
            if place_id in a.get("details",{}).get("related_place_ids",[])]
