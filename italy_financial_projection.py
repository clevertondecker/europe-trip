"""FIN07A/B adapter: Italian catalogue -> existing transient financial ledger.

No booking, no persisted decisions, no private data, no target-dependent prices.
A published tariff is an estimate input, not a quote for the trip dates.
"""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import re

from financial_adoption_model import italy_financial_scope
from italy_housing_model import (load_italy_housing, validate_italy_housing, stay_reference,
                                 food_profile_components, comparison_calendar_conflicts)
from italy_honeymoon_model import (load_honeymoon, validate_honeymoon, ticket_sample,
                                   AIRPORT_TICKET_IDS, UNITS, visit_transport_reference_ids)
from money_units import amount
from unified_budget import ITALY_ESTIMATE_LABELS, normalize_italy_estimate

CENT=Decimal("0.01")
MONTHS={name:i for i,name in enumerate(
    ("janeiro","fevereiro","março","abril","maio","junho","julho","agosto",
     "setembro","outubro","novembro","dezembro"),1)}


def _period_matches(offer,start,nights):
    """Require the whole stay to fit the documented window.

    Only explicit numeric day/month intervals or lists of full months are
    interpreted from undated seasonal text. Ambiguous prose is contextual.
    """
    end=start+timedelta(days=nights-1)
    status=offer["status"]
    first,last=offer["period_start"],offer["period_end"]
    if status not in ("published_2027_season","historical_september","seasonal_undated"):
        return False
    if first and last:
        a,b=date.fromisoformat(first),date.fromisoformat(last)
        if status=="historical_september":
            if start.year!=end.year or a.year!=b.year:
                return False
            try:
                return a<=start.replace(year=a.year)<=end.replace(year=a.year)<=b
            except ValueError:
                return False
        return a<=start<=end<=b
    if status=="published_2027_season" and first and not last:
        a=date.fromisoformat(first)
        # Existing ITA03 Salerno table explicitly extends to December.
        return "a dezembro" in offer["period"].lower() and a<=start<=end<=date(a.year,12,31)
    if status!="seasonal_undated" or first or last:
        return False
    period=offer["period"].lower().split(";")[0].strip()
    match=re.fullmatch(r"(\d{1,2})/(\d{1,2})\s*[–-]\s*(\d{1,2})/(\d{1,2})",period)
    if match:
        d1,m1,d2,m2=map(int,match.groups())
        try:
            return date(start.year,m1,d1)<=start<=end<=date(start.year,m2,d2)
        except ValueError:
            return False
    names=[x.strip() for x in re.split(r",|\s+e\s+",period)]
    if names and all(n in MONTHS for n in names):
        return all((start+timedelta(days=i)).month in {MONTHS[n] for n in names}
                   for i in range(nights))
    return False


def lodging_candidates(housing,city,start,nights):
    candidates=[]
    for prop in housing["properties"]:
        if (prop["city"]!=city or prop["travelers"]!=2
                or prop["exclusive_room_or_unit"] is not True or prop["private_bath"] is not True):
            continue
        for offer in prop["offers"]:
            if not _period_matches(offer,start,nights):
                continue
            ref=stay_reference(prop,offer,nights,checkin=start.isoformat())
            if not ref["eligible_reference"] or ref["room_reference_range_eur"][0] is None:
                continue
            if nights<2 and "mínimo de 2 noites" in offer["conditions"].lower():
                continue
            candidates.append((prop,offer,ref))
    return sorted(candidates,key=lambda x:(x[0]["id"],x[1]["id"]))


def select_lodging(housing,city,start,nights):
    """Choose only a unique point price or genuinely equivalent alternatives.

    Different properties, rooms, inclusions, tax/fee conditions or published
    ranges remain alternatives; neither cheapest nor midpoint is selected.
    """
    candidates=lodging_candidates(housing,city,start,nights)
    alternatives=[f'{prop["name"]} ({o["id"]}): €{o["nightly_eur_min"]}–{o["nightly_eur_max"]}/noite'
                  f' · {o["period"]} · café: {o["breakfast"]} · {o.get("source_url",prop["source_url"])}'
                  for prop,o,_ in candidates]
    # Explicitly indicative operator tables are useful scenario context, but
    # do not represent a unique point price for the stay. Keep them visible
    # without promoting them into the canonical automatic subtotal.
    indicative=[x for x in candidates if x[1].get("evidence_kind")=="indicative_tariff_table"]
    candidates=[x for x in candidates if x[1].get("evidence_kind")!="indicative_tariff_table"]
    context=(" · Tabelas indicativas (não selecionadas automaticamente): "+
             "; ".join(f'{p["name"]} ({o["id"]}): €{o["nightly_eur_min"]}–{o["nightly_eur_max"]}/noite · {o["period"]} · {o.get("source_url",p["source_url"])}'
                       for p,o,_ in indicative)) if indicative else ""
    if not candidates:
        return None,"Sem oferta pontual de casal compatível com cidade, banheiro e janela."+context
    signatures=[(p["id"],o["room"],o["nightly_eur_min"],o["nightly_eur_max"],
                 o["breakfast"],o["tax"],o["mandatory_fees"],o["conditions"],o["cancellation"],
                 o["min_nights"],o["status"],o["period"],o["period_start"],o["period_end"])
                for p,o,_ in candidates]
    if (any(s!=signatures[0] for s in signatures)
            or candidates[0][1]["nightly_eur_min"]!=candidates[0][1]["nightly_eur_max"]):
        return None,"Alternativas sem preço central defensável: "+"; ".join(alternatives)
    return candidates[0],"Referência pontual única/equivalente de quarto exclusivo para casal no período documentado."+context


def select_honeymoon_lodging(housing,city,start,nights,variant):
    """Editorial comfort reference, not a reservation or cheapest-rate rule."""
    candidates=lodging_candidates(housing,city,start,nights)
    preferred=[x for x in candidates if variant in x[1].get("honeymoon_fit",{}).get("variants",[])]
    if variant!="economy" and preferred:
        if len(preferred)!=1:
            return None,"Múltiplas referências de conforto compatíveis; escolha ainda necessária."
        prop,offer,ref=preferred[0]
        return (prop,offer,ref),("Hipótese de planejamento para lua de mel: "+offer["honeymoon_fit"]["reason"]+
            " · "+("Tabela indicativa, não preço exato para as datas." if offer.get("evidence_kind")=="indicative_tariff_table"
                   else "Tarifa publicada, não cotação para as datas."))
    choice,reason=select_lodging(housing,city,start,nights)
    if variant!="economy":
        reason+=" · Adequação ao conforto de lua de mel ainda não documentada; não tratar como orçamento completo."
    return choice,reason


def _comfort_option_signature(option):
    choice,segments=option
    _,o,_=choice
    tax=o["tax"]
    tax_scope=None if tax is None else tuple(tax.get(k) for k in (
        "per_person_night_eur","max_nights","cap_status","status",
        "effective_from","effective_to"))
    return (o["status"],o.get("evidence_kind"),o["breakfast"],tax_scope,
            tuple(sorted(o["mandatory_fees"].items())),o["cancellation"],
            o["min_nights"],sum(n for _,_,n in segments))


def _comfort_option_total(option):
    return sum(Decimal(str(o["nightly_eur_max"] if o["nightly_eur_max"] is not None
                           else o["nightly_eur_min"]))*n for _,o,n in option[1])


def _comparable_comfort_options(options):
    """Prefer evidence covering 2027; do not rank distinct commercial scopes."""
    if not options:
        return []
    # An older seasonal reference cannot displace a compatible published
    # 2027 planning reference solely because it adds another candidate.
    statuses=("published_2027_season","historical_september","seasonal_undated")
    for status in statuses:
        preferred=[x for x in options if x[0][1]["status"]==status]
        if preferred:
            break
    else:
        return []
    if len({x[0][0]["id"] for x in preferred})!=len(preferred):
        return []
    if any(_comfort_option_signature(x)!=_comfort_option_signature(preferred[0])
           for x in preferred):
        return []
    return sorted(preferred,key=lambda x:(_comfort_option_total(x),x[0][0]["id"],x[0][1]["id"]))


def _comfortable_planning_reference(options):
    ordered=_comparable_comfort_options(options)
    return ordered[len(ordered)//2] if ordered else None


def _comfortable_planning_options(housing,city,start,nights,variant):
    """Whole-stay alternatives, no cross-property segmentation."""
    if variant=="economy":
        return []
    from itertools import groupby
    preferred=[(x,[(x[0],x[1],nights)]) for x in lodging_candidates(housing,city,start,nights)
               if variant in x[1].get("honeymoon_fit",{}).get("variants",[])]
    options=list(preferred)
    full_ids={x[0][0]["id"] for x in preferred}
    for prop in housing["properties"]:
        if (prop["id"] in full_ids or prop["city"]!=city or prop["travelers"]!=2
                or prop["exclusive_room_or_unit"] is not True or prop["private_bath"] is not True):
            continue
        daily=[]
        for i in range(nights):
            day=start+timedelta(days=i)
            offers=[o for o in prop["offers"] if variant in o.get("honeymoon_fit",{}).get("variants",[])
                     and o["status"]=="published_2027_season" and _period_matches(o,day,1)
                     and o["nightly_eur_min"]==o["nightly_eur_max"] and o["nightly_eur_min"] is not None
                     and (o["min_nights"] is None or o["min_nights"]<=nights)]
            if len(offers)!=1:
                daily=[]
                break
            daily.append(offers[0])
        if (daily and len({o["room"] for o in daily})==1
                and all(o["tax"]==daily[0]["tax"] and o["mandatory_fees"]==daily[0]["mandatory_fees"]
                        and o["breakfast"]==daily[0]["breakfast"]
                        and o["cancellation"]==daily[0]["cancellation"] for o in daily)):
            segments=[]
            for _,group in groupby(daily,key=lambda o:o["id"]):
                block=list(group)
                segments.append((prop,block[0],len(block)))
            first=daily[0]
            options.append(((prop,first,stay_reference(prop,first,segments[0][2],checkin=start.isoformat())),segments))
    return options


def _planning_lodging(housing,city,start,nights,variant):
    """Keep strict selectors intact; resolve comparable planning references.

    Enumerate full-window offers and same-room adjacent published bands.
    No cross-property split, artificial hotel averaging or assumed discount.
    """
    choice,reason=select_honeymoon_lodging(housing,city,start,nights,variant)
    if variant!="economy":
        options=_comfortable_planning_options(housing,city,start,nights,variant)
        if options:
            comparable=_comparable_comfort_options(options)
            reference=_comfortable_planning_reference(comparable)
            if reference is None:
                return None,[],"Alternativas confortáveis com escopos distintos; estimativa central não combinada."
            selected,segments=reference
            if len(comparable)>1:
                return selected,segments,(
                    f"Referência observada central superior de {len(comparable)} propriedades comparáveis; "
                    "mantém composição do imóvel de referência, não escolha nem reserva. "
                    "Taxas desconhecidas e disponibilidade continuam pendentes.")
            if len(segments)==1:
                return selected,segments,("Referência de conforto aplicável ao período; "
                    "precedência da evidência publicada para 2027 sobre referência histórica; não cotação." if len(options)>1 else reason)
            return selected,segments,(
                "Hipótese de planejamento para o mesmo quarto, com tarifas publicadas por faixa; não cotação.")
    if choice is not None:
        return choice,[(choice[0],choice[1],nights)],reason
    dated=[x for x in lodging_candidates(housing,city,start,nights)
           if x[1]["status"]=="published_2027_season"
           and x[1]["nightly_eur_max"] is not None]
    if len(dated)==1:
        prop,offer,ref=dated[0]
        return dated[0],[(prop,offer,nights)],(
            "Referência indicativa publicada; valor nominal superior adotado para planejamento, "
            "desconto não garantido; conforto e disponibilidade a validar.")
    # A collection of indicative tariff tables is not a comparable market
    # range. Preserve a unique explicitly documented planning range instead
    # of losing the provision when unrelated indicative alternatives appear.
    # Never pick the first/cheapest or break a tie between planning ranges.
    if dated and all(o.get("evidence_kind")=="indicative_tariff_table" for _,o,_ in dated):
        ranged=[x for x in dated if x[1].get("planning_range") is not None]
        if len(ranged)==1:
            prop,offer,ref=ranged[0]
            return ranged[0],[(prop,offer,nights)],(
                "Única faixa de planejamento documentada; outras tabelas indicativas "
                "não formam amostra comercial equivalente. Valor nominal superior, "
                "não escolha nem reserva; conforto e disponibilidade a validar.")
    return None,[],reason


def _entry(ref,source,checked,unit,unit_amount,quantity,fx,period,conditions):
    total=(amount(unit_amount)*amount(quantity)*fx).quantize(CENT,rounding=ROUND_HALF_UP)
    return {"reference_id":ref,"source_url":source,"checked_at":checked,"currency":"EUR",
            "unit":unit,"unit_amount":float(amount(unit_amount)),"quantity":quantity,
            "fx":float(fx),"period":period,"conditions":conditions,"amount_brl":float(total)}


def _component(rows,reason,*,complete=False):
    # One canonical BRL subtotal: sum individually rounded reference rows.
    if not rows:
        return {"amount_brl":None,"coverage":"unknown","evidence_kind":"unknown","reason":reason}
    total=sum((amount(x["amount_brl"]) for x in rows),Decimal(0))
    return {"amount_brl":float(total),"coverage":"complete" if complete else "partial",
            "evidence_kind":"published_price" if total==0 else "estimate",
            "documented_free":total==0,"source":"ITA03 / FIN06C3 / FIN03B",
            "reason":reason,"provenance":rows}


def _not_selected(reason):
    return {"amount_brl":None,"coverage":"not_applicable","evidence_kind":"not_applicable","reason":reason}


def _empty(plan,code,reason):
    return normalize_italy_estimate({"italy_days":plan["italy_days"],"scope":italy_financial_scope(plan),
        "blocker":{"code":code,"detail":reason},
        "components":{k:_component([],reason) for k in ITALY_ESTIMATE_LABELS}})


def _ticket_period_matches(price,start,end):
    p=price.get("published_period")
    if p and not (date.fromisoformat(p["start"])<=start<=end<=date.fromisoformat(p["end"])):
        return False
    if price.get("effective_from") and start<date.fromisoformat(price["effective_from"]):
        return False
    return price["status"].startswith("operator_published_")


def _tax_period(tax,start,nights):
    """Current validity or explicitly labelled previous-season reference."""
    end=start+timedelta(days=nights-1)
    first,last=(date.fromisoformat(tax[k]) if tax.get(k) else None
                for k in ("effective_from","effective_to"))
    if first and start<first:
        return None
    if last and end>last:
        if (first and first.year==last.year==2026 and start.year==end.year==2027
                and first<=start.replace(year=2026)<=end.replace(year=2026)<=last):
            return "Referência histórica 2026; regra de 2027 não confirmada"
        return None
    return "Vigência publicada; revalidar regra e incidência em 2027"


def _ticket_window(price,visits,start,end,counts):
    # Exact visit dates are authoritative. Where no date is selected use the
    # entire stage rather than invent a day or a timetable.
    ref=price["id"]
    mapped={"colosseum_forum":"italy_rome__1","vatican_online":"italy_rome__2",
            "pantheon":"italy_rome__3","pompeii_express":"italy_pompeii__1"}
    candidates=[v for v in visits if (mapped.get(ref) in v["attractions"] if ref in mapped
                else v["destination_id"]=="italy_capri" if ref.endswith("_capri_rt") or ref=="capri_landing"
                else False)]
    if len(candidates)==1 and candidates[0].get("exact_date"):
        day=date.fromisoformat(candidates[0]["exact_date"])
        return day,day
    if ref in {"rome_salerno","rome_salerno_ic_first","rome_salerno_ic_second","salerno_maiori","salerno_minori","salerno_amalfi"}:
        day=start+timedelta(days=counts[0])
        return day,day
    return start,end


def researched_italy_estimate(plan,eur_fx,*,housing=None,honeymoon=None):
    """Resolve compatible references only; leave missing costs explicit."""
    fx=amount(eur_fx,strictly_positive=True)
    snapshot=plan.get("italy_proposal")
    if snapshot is None:
        return _empty(plan,"missing_proposal","Ainda não há proposta italiana adotada: defina o estilo e a distribuição de noites no roteiro.")
    days=plan["italy_days"]
    visits=[v for v in plan.get("flexible_visits",[]) if v["stage"]=="Itália"]
    counts=[snapshot.get(k+"_nights") for k in ("rome","coast","naples")] if isinstance(snapshot,dict) else [None]*3
    if (any(type(n) is not int for n in counts) or snapshot.get("days")!=days or sum(counts)!=days-1
            or counts[0]<1 or counts[1]<1 or counts[2]<0):
        return _empty(plan,"distribution_mismatch",f"A distribuição italiana salva não corresponde aos {days} dias do roteiro. Revise o total de {days-1} noites e adote a proposta novamente.")
    conflicts=comparison_calendar_conflicts(snapshot,visits,plan["departure_date"])
    if conflicts:
        details="; ".join(x.replace("italy_","").replace("_"," ") for x in conflicts)
        return _empty(plan,"calendar_conflict","Visitas incompatíveis com a distribuição italiana: "+details+". Revise períodos e datas.")
    try:
        if housing is None:
            housing=load_italy_housing()
        else:
            validate_italy_housing(housing)
        if honeymoon is None:
            honeymoon=load_honeymoon()
        else:
            validate_honeymoon(honeymoon)
        if (snapshot["variant"] not in {s["id"] for s in honeymoon["scenarios"]}
                or snapshot["coast_base_proposed"] not in {b["id"] for b in honeymoon["coast_bases"]}
                or not {"economy","balanced","comfortable"}<={p["id"] for p in housing["food_profiles"]}):
            raise ValueError("Catálogo incompatível com a proposta")
    except (OSError,ValueError,KeyError,TypeError):
        return _empty(plan,"catalog_unavailable","Catálogo italiano de preços indisponível ou incompatível. Atualize a página; se persistir, revise a instalação do aplicativo.")
    start=date.fromisoformat(plan["departure_date"])
    end=start+timedelta(days=days-1)
    rows={k:[] for k in ITALY_ESTIMATE_LABELS}
    lodging_notes=[]
    lodging_choices=[]
    taxes_notes=[]
    included=0
    breakfast_unknown=False
    cursor=start
    cities=("rome",snapshot["coast_base_proposed"],"naples")
    for city,nights in zip(cities,counts):
        if not nights:
            continue
        choice,segments,reason=_planning_lodging(housing,city,cursor,nights,snapshot["variant"])
        if choice is None:
            lodging_notes.append(f"{city}, {nights} noites: {reason}")
            taxes_notes.append(city+": hospedagem não escolhida; taxas pendentes.")
            breakfast_unknown=True
        else:
            prop,offer,ref=choice
            lodging_choices.append(f"{city}: {prop['name']} ({nights} noites). "+reason)
            if offer.get("evidence_kind")=="indicative_tariff_table":
                lodging_notes.append(city+": tabela indicativa, valor exato e disponibilidade pendentes.")
            if snapshot["variant"]!="economy" and snapshot["variant"] not in offer.get("honeymoon_fit",{}).get("variants",[]):
                lodging_notes.append(city+": referência parcial; adequação ao padrão de conforto não documentada.")
            if offer["status"]!="published_2027_season":
                lodging_notes.append(city+": vigência de preço em 2027 pendente.")
            url=offer.get("source_url",prop["source_url"])
            for segment_prop,segment_offer,segment_nights in segments:
                price=segment_offer["nightly_eur_max"] if segment_offer["nightly_eur_max"] is not None else segment_offer["nightly_eur_min"]
                rows["lodging"].append(_entry(segment_offer["id"],segment_offer.get("source_url",segment_prop["source_url"]),
                    segment_prop["checked_at"],"couple_night",price,segment_nights,fx,segment_offer["period"],
                    segment_offer["conditions"]+" · "+reason))
            if offer["breakfast"]=="included":
                included+=nights
            elif offer["breakfast"]=="unknown":
                breakfast_unknown=True
            tax=offer["tax"]
            tax_period=_tax_period(tax,cursor,nights) if tax is not None else None
            if ref["tax_reference_eur"] is not None and tax_period and tax["per_person_night_eur"]>0:
                charged=min(nights,tax["max_nights"]) if tax["max_nights"] is not None else nights
                rows["taxes"].append(_entry(offer["id"]+":tax",tax["source_url"],tax["checked_at"],
                    "person_night",tax["per_person_night_eur"],2*charged,fx,
                    {"start":tax.get("effective_from"),"end":tax.get("effective_to")},tax["status"]+" · "+tax_period))
            elif prop["id"]=="pensione_reale" and cursor.month==9 and (cursor+timedelta(days=nights-1)).month==9:
                # Same-city 3-star hotel publishes EUR3, while an intermediary
                # for this property lists EUR1.50 without a verified year.
                # Use the higher documented proxy; not a municipal quote.
                rows["taxes"].append(_entry(offer["id"]+":tax","https://www.hotelderosamaiori.it/",
                    "2026-12-12","person_night",3,2*min(nights,10),fx,"Setembro; proxy de hotel local",
                    "Provisão prudente, EUR3/adulto/noite; categoria e vigência de Pensione Reale a confirmar."))
                taxes_notes.append(city+": imposto turístico estimado por referência local; confirmar.")
            elif "taxa turística incluídos" in offer["conditions"].lower():
                taxes_notes.append(city+": operador anuncia taxa turística incluída; não somar novamente, confirmar 2027.")
            else:
                taxes_notes.append(city+": taxa turística não quantificada.")
            # ITA03 fees are per-stay explicit values, not assumed zero.
            for fee,value in ref["mandatory_fees"].items():
                if value is None:
                    taxes_notes.append(city+": "+fee+" não confirmado.")
                elif value>0:
                    rows["taxes"].append(_entry(offer["id"]+":"+fee,url,prop["checked_at"],
                        "couple_stay",value,1,fx,offer["period"],offer["conditions"]))
        cursor+=timedelta(days=nights)

    # The itinerary style maps to an editorial consumption assumption, not a
    # confirmed food preference or a price average. Breakfasts paid by the selected
    # room reference are deducted once, even if unrelated mandatory fees remain.
    profile_id={"economy":"economy","balanced":"balanced","experience":"comfortable"}[snapshot["variant"]]
    profile=next(x for x in housing["food_profiles"] if x["id"]==profile_id)
    meals=food_profile_components(profile,days,included)
    for key,value in meals.items():
        if value is not None and value>0:
            quantity=days-included if key=="breakfast_per_couple" else days
            rows["food"].append(_entry("food:"+profile_id+":"+key,"data/italy_housing_references_2027.json",
                housing["checked_at"],"couple_day",profile[key],quantity,fx,
                "hipótese editorial",housing["food_profile_status"]+
                (" · "+profile.get("basis_notes",{}).get(key,"") if profile.get("basis_notes",{}).get(key) else "")))

    # Reuse the documented FIN06C3 editorial frequency (two BIT tickets per
    # adult per Rome night), not the entire fixed Rome/Maiori example. No pass
    # or card supplement is added for the same rides.
    local_notes=["Roma: hipótese editorial FIN06C3 de duas viagens BIT por adulto/noite; "
                 "quantidade real, passes, cartão e demais deslocamentos a validar."]
    bit=next((x for x in housing.get("local_transport_evidence",[]) if
              x["id"]=="rome_bit" and x["city"]=="rome" and x["unit"]=="person_ticket"),None)
    if bit is not None and bit["amount_eur"]>0:
        rows["local_transport"].append(_entry(bit["id"],bit["source_url"],bit["checked_at"],
            bit["unit"],bit["amount_eur"],4*counts[0],fx,bit["period"],
            bit["conditions"]+" · Frequência editorial FIN06C3, não escolha confirmada."))
    else:
        local_notes.append("Tarifa BIT compatível indisponível.")
    transfer_notes=["Transição à França e conexão com aéreo sem atribuição confirmada."]
    if counts[2]:
        base=snapshot["coast_base_proposed"]
        transfers=[x for x in housing.get("transfer_references",[]) if base in x["base_ids"]]
        # The operator explicitly distinguishes station/airport from city-centre
        # supplements. For a separate overnight in Naples, station drop-off is
        # a transparent land-transfer hypothesis; no airport leg is counted.
        if len(transfers)==1 and base in ("maiori","minori") and transfers[0]["name"].startswith("DT Service"):
            x=transfers[0]
            rows["intercity"].append(_entry("dt_service:"+base+":naples_station",x["source_url"],
                x["checked_at"],"vehicle_oneway",x["eur_per_vehicle"],1,fx,
                "referência sem data de viagem",
                x["conditions"]+" · Hipótese: desembarque na estação de Nápoles; hotel/última milha pendentes."))
            transfer_notes.append("Costa → estação de Nápoles: hipótese de transfer terrestre para pernoite distinto, sem trecho aéreo.")
        else:
            transfer_notes.append("Costa → Nápoles: tarifa ou zona/destino divergente; cotação pendente.")
    else:
        transfer_notes.append("Sem pernoite em Nápoles: saída costeira para aeroporto/França não atribuída.")
    # FIN03B determines the distinct tickets for the selected route/visits.
    # No airport sample is attributed without an explicit FIN03B decision.
    sample=ticket_sample(honeymoon,snapshot["variant"],snapshot=snapshot,visits=visits)
    prices={p["id"]:p for p in honeymoon["prices"]}
    ticket_pending=[]
    taxes_ticket_pending=[]
    for item in sample["items"]:
        p=prices[item["id"]]
        # The official ordinary IC fare is a planning alternative, not the
        # promotional high-speed floor. A first-class experience profile is
        # an explicit editorial assumption, not a purchase.
        if p["id"]=="rome_salerno":
            candidate=prices.get("rome_salerno_ic_first" if snapshot["variant"]=="experience"
                                 else "rome_salerno_ic_second")
            if candidate is not None:
                p=candidate
        if p["id"] in AIRPORT_TICKET_IDS:
            continue
        ticket_start,ticket_end=_ticket_window(p,visits,start,end,counts)
        if not _ticket_period_matches(p,ticket_start,ticket_end) or p["unit"]=="person_each_way":
            pending=p["id"]+": preço desde, período incompatível ou retorno não confirmado."
            (taxes_ticket_pending if p["category"]=="tax" else ticket_pending).append(pending)
            continue
        if p["category"]=="admission":
            category="attractions"
        elif p["category"]=="tax":
            category="taxes"
        elif p["id"] in {"rome_salerno","rome_salerno_ic_first","rome_salerno_ic_second","salerno_maiori","salerno_minori","salerno_amalfi"}:
            category="intercity"
        else:
            category="local_transport"
        rows[category].append(_entry(p["id"],p["source_url"],p.get("retrieved_at",honeymoon["retrieved_at"]),
            p["unit"],p["eur_per_person"],2*UNITS[p["unit"]],fx,
            p.get("published_period",p.get("effective_from",p["status"])),p["notes"]))
    # Use ITA02/ITA03 activity details only for actually selected activities,
    # deduplicate FIN03B tickets and do not assume a shared/privative variant.
    selected={a for v in visits for a in v["attractions"]}
    activity_index={a["id"]:a for place in honeymoon["itinerary_places"] for a in place["attractions"]}
    counted={x["reference_id"] for x in rows["attractions"]}
    activity_pending=[]
    # Use canonical visits, not proposed stops or editorial/wishlist text.
    # Every selected destination has a scoped transport explanation, even
    # without selected activities or a qualified monetary reference.
    places={p["id"]:p["name"] for p in honeymoon["itinerary_places"]}
    counted_transport={r["reference_id"] for r in rows["local_transport"]}
    counted_taxes={r["reference_id"] for r in rows["taxes"]}
    overnight={"italy_rome","italy_"+snapshot["coast_base_proposed"]}
    if counts[2]:
        overnight.add("italy_naples")
    for visit in sorted(visits,key=lambda v:v["destination_id"]):
        dest=visit["destination_id"]
        name=places.get(dest,dest)
        refs=visit_transport_reference_ids(honeymoon,snapshot["coast_base_proposed"],dest)
        if dest in overnight:
            local_notes.append(name+": hospedagem já prevista na distribuição; deslocamentos específicos da visita a validar.")
        elif refs and set(refs)<=counted_transport|counted_taxes and set(refs)&counted_transport:
            local_notes.append(name+": referência de deslocamento considerada; acesso local, condições e operação a confirmar.")
        else:
            local_notes.append(name+": deslocamento da visita a pesquisar; percurso, modo e preço não suficientemente demonstrados.")
        if not visit["attractions"]:
            activity_pending.append(name+": atividades a definir; nenhum ingresso presumido.")
    for aid in sorted(selected):
        activity=activity_index.get(aid)
        if activity is None:
            activity_pending.append(aid+": experiência fora do catálogo.")
            continue
        detail=activity.get("details") or {}
        name=activity["name"]
        if detail.get("price_ref") in counted:
            continue
        if detail.get("cost_kind")=="free_public_space" and detail.get("source_url"):
            rows["attractions"].append(_entry(aid,detail["source_url"],detail["checked_at"],"public_access",
                0,1,fx,"acesso público",detail["planning"]))
            continue
        q=detail.get("advertised_eur")
        # A cooking class includes lunch; without an explicit meal assignment,
        # adding its whole price would overlap the daily food provision.
        if (q and not q["from"] and not detail.get("alternative_offers")
                and not q.get("conditions") and detail.get("source_kind")=="operator"
                and detail.get("category")!="Gastronomia" and q["unit"] in ("person","couple","boat")):
            rows["attractions"].append(_entry(aid,detail["source_url"],detail["checked_at"],
                q["unit"],q["amount"],2 if q["unit"]=="person" else 1,fx,
                "preço anunciado, sem data específica",detail["planning"]))
        else:
            activity_pending.append(name+": confirmar preço, variante, condições ou sobreposição com alimentação.")
    # Beach equipment is optional, not implicit in a selected beach visit;
    # the 2025 municipal rate remains contextual until quantity/choice is known.
    # These are scope decisions, not another set of expenses. Show the
    # compatible published samples without allocating them to the subtotal.
    # FIN03B requires explicit assignment to Italy or airfare.
    airport_samples=[item for item in sample["items"] if item["id"] in AIRPORT_TICKET_IDS]
    airport_notes=["Atribua cada traslado de aeroporto à Itália ou a Passagens em Traslados e demais custos (FIN03B)."]
    for item in airport_samples:
        p=prices[item["id"]]
        if _ticket_period_matches(p,start,end) and p["unit"]=="person_oneway":
            airport_notes.append(f"{item['name']}: €{item['couple_sample_eur']:g} para o casal, referência publicada a revalidar; valor ainda não somado.")
    if not counts[2]:
        airport_notes.append("Saída da costa: aeroporto ou conexão terrestre com a França ainda a definir; não pressupor Nápoles.")
    airport_notes.append("Acesso entre estação/porto e hospedagem deve ser contabilizado uma única vez no transporte.")
    other_notes=["Bagagem aérea pertence à revisão de Passagens; eventual bagagem em trem/ferry e serviços locais não incluídos exigem revisão de cobertura, sem duplicar transporte ou taxas.",
                 "Informe somente gastos necessários ainda ausentes na provisão restante de FIN03B; opcionais não escolhidos não são despesas obrigatórias."]
    if any(activity_index.get(a,{}).get("details",{}).get("category")=="Praia" for a in selected):
        other_notes.append("Equipamento de praia: referência municipal de Maiori 2025 é contextual; não inferir quantidade nem contratar serviço.")
    if not selected and not visits:
        attraction_component=_not_selected("Nenhuma experiência selecionada; não representa custo zero da etapa.")
    else:
        attraction_component=_component(rows["attractions"],"Acessos/ingressos selecionados; "
            +("; ".join(activity_pending) if activity_pending else "revalidar condições e disponibilidade"),
            complete=not activity_pending)
    notes="; ".join(ticket_pending) or "Tarifas publicadas não são cotações 2027."
    components={
        "lodging":_component(rows["lodging"],"; ".join(lodging_choices+lodging_notes)+
            " · Sem confirmação de disponibilidade 2027; taxas separadas.",
            complete=not lodging_notes),
        "food":_component(rows["food"],f"Hipótese editorial {profile_id} vinculada ao estilo do roteiro; {included} cafés incluídos deduzidos."
            +(" Inclusão de outros cafés ainda desconhecida." if breakfast_unknown else ""),
            complete=not breakfast_unknown and all(v is not None for v in meals.values())),
        "intercity":_component(rows["intercity"],"Trechos entre hospedagens: "+"; ".join(transfer_notes)+". "+notes),
        "local_transport":_component(rows["local_transport"],"; ".join(local_notes)+" Última milha e retornos a validar. "+notes),
        "attractions":attraction_component,
        "taxes":_component(rows["taxes"],"; ".join(taxes_notes+taxes_ticket_pending) or "Taxas e encargos de 2027 a validar."),
        "airport_transfer":_component([]," ".join(airport_notes)),
        "other":_component([], " ".join(other_notes)),
    }
    return normalize_italy_estimate({"italy_days":days,"scope":italy_financial_scope(plan),"components":components,
                                     "contingency_pct":20})


def fin03b_reference_inputs(plan,eur_fx,*,housing=None,honeymoon=None):
    """Copy only defensible lodging/food references into the existing manual editor.

    No adoption, airport assignment, fees, extra transport or admissions assumed.
    Read original EUR provenance; never reverse rounded BRL or copy the automatic
    total into FIN03B, whose ticket basket and remaining allowance differ.
    """
    if not plan.get("italy_proposal"):
        return {}
    try:
        housing=load_italy_housing() if housing is None else housing
        estimate=researched_italy_estimate(plan,eur_fx,housing=housing,honeymoon=honeymoon)
    except (OSError,ValueError,KeyError,TypeError):
        return {}
    if estimate.get("blocker"):
        return {}
    components=estimate["components"]
    snapshot=plan["italy_proposal"]
    offers={o["id"]:p["city"] for p in housing["properties"] for o in p["offers"]}
    values={}
    for slot,city in (("rome","rome"),("coast",snapshot["coast_base_proposed"]),("naples","naples")):
        nights=snapshot[slot+"_nights"]
        if not nights:
            continue
        rows=[r for r in components["lodging"]["provenance"]
              if offers.get(r["reference_id"])==city and r["unit"]=="couple_night"]
        if sum(r["quantity"] for r in rows)!=nights:
            continue
        total=sum((amount(r["unit_amount"])*r["quantity"] for r in rows),Decimal(0))
        values[slot+"_hotel_night"]=float((total/nights).quantize(CENT,rounding=ROUND_HALF_UP))
    # A manual hotel may be different from the automatic reference. Do not
    # transfer its breakfast discount into an independently edited daily rate.
    # Copy the full researched meal profile; the user may then deduct confirmed
    # breakfasts through the existing hotel/meal editor.
    profile_id={"economy":"economy","balanced":"balanced","experience":"comfortable"}[snapshot["variant"]]
    profile=next(p for p in housing["food_profiles"] if p["id"]==profile_id)
    meals=food_profile_components(profile,plan["italy_days"],0)
    if all(v is not None for v in meals.values()):
        total=sum((amount(v) for v in meals.values()),Decimal(0))
        values["food_couple_per_day"]=float((total/plan["italy_days"]).quantize(CENT,rounding=ROUND_HALF_UP))
    return values


def _option_documented_total(option,start,nights):
    """Whole-stay reference and documented charges; unknown is not zero."""
    choice,segments=option
    prop,offer,_=choice
    room=_comfort_option_total(option)
    tax=offer["tax"]
    included_tax="taxa turística incluídos" in offer["conditions"].lower()
    if tax is None:
        tax_value=Decimal(0) if included_tax else None
    elif tax["cap_status"]!="unknown" and _tax_period(tax,start,nights):
        charged=min(nights,tax["max_nights"]) if tax["max_nights"] is not None else nights
        tax_value=Decimal(str(tax["per_person_night_eur"]))*2*charged
    else:
        tax_value=None
    fees=offer["mandatory_fees"]
    complete=tax_value is not None and all(v is not None for v in fees.values())
    known=room+(tax_value if tax_value is not None else Decimal(0))+sum(
        (Decimal(str(v)) for v in fees.values() if v is not None),Decimal(0))
    return {"property_id":prop["id"],"offer_ids":[o["id"] for _,o,_ in segments],
            "room_eur":room,"known_expense_eur":known,"complete":complete,
            "sources":list(dict.fromkeys(o.get("source_url",p["source_url"]) for p,o,_ in segments)),
            "breakfast":offer["breakfast"],"tax_eur":tax_value,"mandatory_fees":dict(fees)}


def _lodging_alternative_ranges(housing,plan,provenance,tax_rows):
    """Use the existing canonical selection, never reselect a hotel.

    Complete comparable alternatives can inform the range. Otherwise the
    observed room-only dispersion is retained as context, not a new ledger
    total or a fictional complete stay.
    """
    snapshot=plan.get("italy_proposal")
    if not snapshot or not plan.get("departure_date"):
        return []
    counts=[snapshot.get(k+"_nights") for k in ("rome","coast","naples")]
    if any(type(n) is not int or n<0 for n in counts):
        return []
    cursor=date.fromisoformat(plan["departure_date"])
    results=[]
    for city,nights in zip(("rome",snapshot.get("coast_base_proposed"),"naples"),counts):
        if not nights:
            continue
        options=_comparable_comfort_options(_comfortable_planning_options(
            housing,city,cursor,nights,snapshot["variant"]))
        if len(options)>1:
            # Match offer IDs, segment counts and canonical FX. No new choice.
            city_rows=[r for r in provenance if any(r["reference_id"]==o["id"]
                for option in options for _,o,_ in option[1])]
            canonical={(r["reference_id"],r["quantity"]) for r in city_rows}
            matched=[option for option in options
                     if {(o["id"],n) for _,o,n in option[1]}==canonical]
            fxs={Decimal(str(r["fx"])) for r in city_rows}
            if len(matched)==1 and len(fxs)==1:
                fx=next(iter(fxs))
                observed=[_option_documented_total(o,cursor,nights) for o in options]
                selected=_option_documented_total(matched[0],cursor,nights)
                ids=set(selected["offer_ids"])
                selected_tax=sum((Decimal(str(r["amount_brl"])) for r in tax_rows
                    if r["reference_id"].split(":")[0] in ids),Decimal(0))
                canonical_total=sum((Decimal(str(r["amount_brl"])) for r in city_rows),Decimal(0))+selected_tax
                # Same breakfast scope is required by the option group. All
                # mandatory charges must also be documented and reconcile
                # before an observed total can replace the contextual band.
                complete=all(o["complete"] for o in observed) and abs(
                    selected["known_expense_eur"]*fx-canonical_total)<=CENT*len(city_rows)
                results.append({"city":city,"nights":nights,"options":observed,
                    "selected_offer_ids":selected["offer_ids"],"count":len(observed),
                    "room_min_brl":min(o["room_eur"] for o in observed)*fx,
                    "room_max_brl":max(o["room_eur"] for o in observed)*fx,
                    "complete_scope":complete,"canonical_total_brl":canonical_total,
                    "observed_total_min_brl":min(o["known_expense_eur"] for o in observed)*fx if complete else None,
                    "observed_total_max_brl":max(o["known_expense_eur"] for o in observed)*fx if complete else None})
        cursor+=timedelta(days=nights)
    return results


def italy_lodging_planning_summary(report,plan):
    """Read the actual canonical lodging rows, never reselect a hotel.
    
    Known lodging-related tax rows remain in the same subtotal. Other ticket
    taxes are not included. Range is contextual, not another ledger expense.
    """
    if report.get("italy_decision_origin")!="automatic":
        return None
    by_key={r["key"]:r for r in report.get("rows") or ()}
    lodging=by_key.get("italy_lodging")
    if not lodging or lodging["amount_brl"] is None:
        return None
    housing=load_italy_housing()
    offers={o["id"]:(p,o) for p in housing["properties"] for o in p["offers"]}
    provenance=lodging.get("provenance",[])
    expected=plan["italy_days"]-1
    covered=sum(p["quantity"] for p in provenance)
    if covered!=expected:
        return None
    ids={p["reference_id"] for p in provenance}
    taxes=sum((Decimal(str(r["amount_brl"])) for r in by_key.get("italy_taxes",{}).get("provenance",[])
               if r["reference_id"].split(":")[0] in ids),Decimal(0))
    likely=Decimal(str(lodging["amount_brl"]))+taxes
    economy=likely
    conservative=likely
    missing=[]
    sources=[]
    alternatives=_lodging_alternative_ranges(housing,plan,provenance,
        by_key.get("italy_taxes",{}).get("provenance",[]))
    complete_ids={ident for group in alternatives if group["complete_scope"]
                  for ident in group["selected_offer_ids"]}
    for group in alternatives:
        sources.extend(url for option in group["options"] for url in option["sources"])
        if group["complete_scope"]:
            economy-=max(Decimal(0),group["canonical_total_brl"]-group["observed_total_min_brl"])
            conservative+=max(Decimal(0),group["observed_total_max_brl"]-group["canonical_total_brl"])
    for row in provenance:
        ident=row["reference_id"]
        if ident in complete_ids:
            continue
        price=Decimal(str(row["unit_amount"]))
        qty=Decimal(str(row["quantity"]))
        fx=Decimal(str(row["fx"]))
        match=offers.get(ident)
        band=match[1].get("planning_range") if match else None
        if not band:
            missing.append(ident)
            continue
        economy-=max(Decimal(0),price-Decimal(str(band["economy_eur"])))*qty*fx
        conservative+=max(Decimal(0),Decimal(str(band["conservative_eur"]))-price)*qty*fx
        sources.extend(band["sources"])
    return {"economy_brl":economy.quantize(CENT,rounding=ROUND_HALF_UP),
            "likely_brl":likely.quantize(CENT,rounding=ROUND_HALF_UP),
            "conservative_brl":conservative.quantize(CENT,rounding=ROUND_HALF_UP),
            "nights":covered,"missing_ranges":missing,"sources":list(dict.fromkeys(sources)),
            "confidence":"low","limitations":"Amostra limitada; custos de substituição, reajustes, café e encargos podem variar. "
            "Não é distribuição representativa nem teto."+(
                " Alternativas comparáveis de quarto com encargos desconhecidos permanecem contextuais."
                if any(not a["complete_scope"] for a in alternatives) else ""),
            **({"alternative_room_ranges":alternatives} if alternatives else {})}
