"""FIN07A/B adapter: Italian catalogue -> existing transient financial ledger.

No booking, no persisted decisions, no private data, no target-dependent prices.
A published tariff is an estimate input, not a quote for the trip dates.
"""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import re

from financial_adoption_model import italy_financial_scope
from italy_housing_model import (load_italy_housing, stay_reference, food_profile_components,
                                 comparison_calendar_conflicts)
from italy_honeymoon_model import load_honeymoon, ticket_sample, AIRPORT_TICKET_IDS, UNITS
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
    if first and last:
        a,b=date.fromisoformat(first),date.fromisoformat(last)
        if status=="historical_september":
            try:
                return a<=start.replace(year=a.year)<=end.replace(year=b.year)<=b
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
    alternatives=[f'{o["id"]}: €{o["nightly_eur_min"]}–{o["nightly_eur_max"]}/noite'
                  for _,o,_ in candidates]
    if not candidates:
        return None,"Sem oferta de casal compatível com cidade, banheiro e janela."
    signatures=[(p["id"],o["room"],o["nightly_eur_min"],o["nightly_eur_max"],
                 o["breakfast"],o["tax"],o["mandatory_fees"],o["conditions"],o["cancellation"])
                for p,o,_ in candidates]
    if (any(s!=signatures[0] for s in signatures)
            or candidates[0][1]["nightly_eur_min"]!=candidates[0][1]["nightly_eur_max"]):
        return None,"Alternativas sem preço central defensável: "+"; ".join(alternatives)
    return candidates[0],"Referência única/equivalente de quarto exclusivo para casal no período documentado."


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
            "evidence_kind":"estimate","source":"ITA03 / FIN06C3 / FIN03B",
            "reason":reason,"provenance":rows}


def _empty(plan,reason):
    return normalize_italy_estimate({"italy_days":plan["italy_days"],"scope":italy_financial_scope(plan),
        "components":{k:_component([],reason) for k in ITALY_ESTIMATE_LABELS}})


def _ticket_period_matches(price,start,end):
    p=price.get("published_period")
    if p and not (date.fromisoformat(p["start"])<=start<=end<=date.fromisoformat(p["end"])):
        return False
    if price.get("effective_from") and start<date.fromisoformat(price["effective_from"]):
        return False
    return price["status"].startswith("operator_published_")


def researched_italy_estimate(plan,eur_fx,*,housing=None,honeymoon=None):
    """Resolve compatible references only; leave missing costs explicit."""
    fx=amount(eur_fx,strictly_positive=True)
    snapshot=plan.get("italy_proposal")
    if snapshot is None:
        return _empty(plan,"Distribuição italiana ainda não definida; não inferir hospedagens.")
    days=plan["italy_days"]
    visits=[v for v in plan.get("flexible_visits",[]) if v["stage"]=="Itália"]
    counts=[snapshot[k+"_nights"] for k in ("rome","coast","naples")]
    if (snapshot["days"]!=days or sum(counts)!=days-1
            or counts[0]<1 or counts[1]<1 or counts[2]<0):
        return _empty(plan,"Distribuição italiana incompatível com a duração ativa.")
    if comparison_calendar_conflicts(snapshot,visits,plan["departure_date"]):
        return _empty(plan,"Conflito de calendário italiano; revise a distribuição/visitas.")
    try:
        housing=load_italy_housing() if housing is None else housing
        honeymoon=load_honeymoon() if honeymoon is None else honeymoon
    except (OSError,ValueError,KeyError,TypeError):
        return _empty(plan,"Catálogo público de evidências indisponível ou inválido.")
    start=date.fromisoformat(plan["departure_date"])
    end=start+timedelta(days=days-1)
    rows={k:[] for k in ITALY_ESTIMATE_LABELS}
    lodging_notes=[]
    taxes_notes=[]
    included=0
    breakfast_unknown=False
    cursor=start
    cities=("rome",snapshot["coast_base_proposed"],"naples")
    for city,nights in zip(cities,counts):
        if not nights:
            continue
        choice,reason=select_lodging(housing,city,cursor,nights)
        if choice is None:
            lodging_notes.append(f"{city}, {nights} noites: {reason}")
            taxes_notes.append(city+": hospedagem não escolhida; taxas pendentes.")
            breakfast_unknown=True
        else:
            prop,offer,ref=choice
            url=offer.get("source_url",prop["source_url"])
            rows["lodging"].append(_entry(offer["id"],url,prop["checked_at"],"couple_night",
                offer["nightly_eur_min"],nights,fx,offer["period"],offer["conditions"]))
            if offer["breakfast"]=="included":
                included+=nights
            elif offer["breakfast"]=="unknown":
                breakfast_unknown=True
            tax=offer["tax"]
            if ref["tax_reference_eur"] is not None and tax["per_person_night_eur"]>0:
                charged=min(nights,tax["max_nights"]) if tax["max_nights"] is not None else nights
                rows["taxes"].append(_entry(offer["id"]+":tax",tax["source_url"],tax["checked_at"],
                    "person_night",tax["per_person_night_eur"],2*charged,fx,
                    tax.get("effective_from"),tax["status"]))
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

    # The chosen itinerary variant is the explicit profile; existing ITA03
    # editorial meals are not a price average. Breakfasts paid by the selected
    # room reference are deducted once, even if unrelated mandatory fees remain.
    profile_id={"economy":"economy","balanced":"balanced","experience":"comfortable"}[snapshot["variant"]]
    profile=next(x for x in housing["food_profiles"] if x["id"]==profile_id)
    meals=food_profile_components(profile,days,included)
    for key,value in meals.items():
        if value is not None and value>0:
            quantity=days-included if key=="breakfast_per_couple" else days
            rows["food"].append(_entry("food:"+profile_id+":"+key,"data/italy_housing_references_2027.json",
                housing["checked_at"],"couple_day",profile[key],quantity,fx,
                "hipótese editorial",housing["food_profile_status"]))

    # FIN03B determines the distinct tickets for the selected route/visits.
    # No airport sample is attributed without an explicit FIN03B decision.
    sample=ticket_sample(honeymoon,snapshot["variant"],snapshot=snapshot,visits=visits)
    prices={p["id"]:p for p in honeymoon["prices"]}
    ticket_pending=[]
    for item in sample["items"]:
        p=prices[item["id"]]
        if p["id"] in AIRPORT_TICKET_IDS:
            continue
        if not _ticket_period_matches(p,start,end) or p["unit"]=="person_each_way":
            ticket_pending.append(p["id"]+": preço desde, período incompatível ou retorno não confirmado.")
            continue
        if p["category"]=="admission":
            category="attractions"
        elif p["category"]=="tax":
            category="taxes"
        elif p["id"] in {"rome_salerno","salerno_maiori","salerno_minori","salerno_amalfi"}:
            category="intercity"
        else:
            category="local_transport"
        rows[category].append(_entry(p["id"],p["source_url"],p.get("retrieved_at",honeymoon["retrieved_at"]),
            p["unit"],p["eur_per_person"],2*UNITS[p["unit"]],fx,
            p.get("published_period",p.get("effective_from",p["status"])),p["notes"]))
    # Other selected activities remain visible rather than assuming every
    # advertised experience is equivalent to the selected variant/conditions.
    selected={a for v in visits for a in v["attractions"]}
    covered={"italy_rome__1":"colosseum_forum","italy_rome__2":"vatican_online",
             "italy_rome__3":"pantheon","italy_pompeii__1":"pompeii_express"}
    counted={x["reference_id"] for x in rows["attractions"]}
    activity_pending=sorted(a for a in selected if covered.get(a) not in counted)
    notes="; ".join(ticket_pending) or "Tarifas publicadas não são cotações 2027."
    components={
        "lodging":_component(rows["lodging"],"; ".join(lodging_notes) or
            "Diárias compatíveis, sem confirmação de disponibilidade 2027; taxas separadas.",
            complete=not lodging_notes),
        "food":_component(rows["food"],f"Perfil editorial {profile_id}; {included} cafés incluídos deduzidos."
            +(" Inclusão de outros cafés ainda desconhecida." if breakfast_unknown else ""),
            complete=not breakfast_unknown and all(v is not None for v in meals.values())),
        "intercity":_component(rows["intercity"],"Trechos entre hospedagens, demais preços e conexões pendentes. "+notes),
        "local_transport":_component(rows["local_transport"],"Frequência urbana, última milha e retornos a validar. "+notes),
        "attractions":_component(rows["attractions"],"Ingressos selecionados; adicionais não quantificados: "+
            (", ".join(activity_pending) or "revalidar condições e disponibilidade")),
        "taxes":_component(rows["taxes"],"; ".join(taxes_notes) or "Taxas e encargos de 2027 a validar."),
        "airport_transfer":_component([],"Traslados sem atribuição explícita entre Itália e aéreo; não duplicar."),
        "other":_component([],"Bagagens, serviços de praia, experiências adicionais e demais despesas a validar."),
    }
    return normalize_italy_estimate({"italy_days":days,"scope":italy_financial_scope(plan),"components":components})
