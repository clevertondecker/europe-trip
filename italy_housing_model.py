"""ITA03: small documentary short-stay catalogue, not a booking or price engine.

The existing ITA01 snapshot owns the stay distribution and FIN03B owns sums,
currency, fixed tickets, airport allocations, adoption and global reconciliation.
"""
from __future__ import annotations

import json
from decimal import Decimal
from datetime import date, timedelta
import re
from pathlib import Path
from evidence_validation import is_https_url, parse_iso_date
from money_units import amount

FILE=Path(__file__).resolve().parent/"data"/"italy_housing_references_2027.json"
CITIES={"rome","maiori","minori","amalfi","salerno","positano","naples"}
SEPTEMBER_REFERENCES={"published_2027_season","historical_september","seasonal_undated"}
CONTEXT_ONLY={"old_historical","generic_undated","candidate_only","dated_stay_context"}
FOOD_FIELDS=("breakfast_per_couple","lunch_per_couple","dinner_per_couple","snacks_drinks_per_couple")


def _optional_amount(value):
    if value is None:
        return None
    if type(value) not in (float,int):
        raise ValueError("Valor monetário inválido")
    return amount(value)


def load_italy_housing(path:Path=FILE):
    payload=json.loads(path.read_text(encoding="utf-8"))
    validate_italy_housing(payload)
    return payload


def validate_italy_housing(payload):
    if payload["schema_version"]!=1 or payload["currency"]!="EUR":
        raise ValueError("Contrato de hospedagem italiana incompatível")
    parse_iso_date(payload["checked_at"])
    property_ids,property_names,offer_ids,cin_ids,urls=set(),set(),set(),set(),set()
    booking_ids=set()
    for prop in payload["properties"]:
        key=(prop["city"],prop["name"].strip().casefold())
        if (prop["id"] in property_ids or key in property_names
                or prop["city"] not in CITIES or prop["travelers"]!=2
                or prop["exclusive_room_or_unit"] is not True
                or prop["private_bath"] not in (True,False,None)
                or not is_https_url(prop["source_url"])):
            raise ValueError("Hospedagem italiana inválida ou duplicada")
        cin=prop.get("cin")
        url=prop["source_url"].rstrip("/")
        if url in urls or cin is not None and (
                not isinstance(cin,str) or not re.fullmatch(r"IT[A-Z0-9]{13,20}",cin)
                or cin in cin_ids):
            raise ValueError("Identidade de hospedagem duplicada ou inválida")
        urls.add(url)
        if cin is not None:
            cin_ids.add(cin)
        property_ids.add(prop["id"])
        property_names.add(key)
        parse_iso_date(prop["checked_at"])
        if not prop["offers"]:
            raise ValueError("Hospedagem sem referência ou candidato")
        if not all(is_https_url(url) for url in prop.get("extra_sources",[])):
            raise ValueError("Fonte complementar inválida")
        for offer in prop["offers"]:
            if (offer["id"] in offer_ids or not offer["id"].startswith(prop["id"]+"_")
                    or offer["status"] not in SEPTEMBER_REFERENCES|CONTEXT_ONLY
                    or not offer["period"].strip() or not offer["conditions"].strip()
                    or offer["breakfast"] not in {"included","extra","unknown"}
                    or offer["availability_confirmed"] is not False
                    or offer["reserved"] is not False):
                raise ValueError("Referência de hospedagem inválida")
            if offer["status"] == "dated_stay_context":
                _validate_dated_total(prop,offer,booking_ids)
            elif "published_stay_total" in offer:
                raise ValueError("Total datado não é tarifa sazonal")
            if "honeymoon_fit" in offer:
                fit=offer["honeymoon_fit"]
                if (not isinstance(fit,dict) or set(fit)!={"variants","reason"}
                        or not isinstance(fit["variants"],list) or not fit["variants"]
                        or len(fit["variants"])!=len(set(fit["variants"]))
                        or not set(fit["variants"])<={"balanced","experience"}
                        or not isinstance(fit["reason"],str) or not fit["reason"].strip()
                        or prop["private_bath"] is not True
                        or offer["nightly_eur_min"]!=offer["nightly_eur_max"]
                        or offer["status"] not in SEPTEMBER_REFERENCES):
                    raise ValueError("Referência de conforto sem documentação compatível")
            if "planning_range" in offer:
                band=offer["planning_range"]
                if (set(band)!={"economy_eur","conservative_eur","sources","reason"}
                        or not band["sources"] or not all(is_https_url(u) for u in band["sources"])
                        or not band["reason"] or _optional_amount(band["economy_eur"]) is None
                        or _optional_amount(band["conservative_eur"]) is None
                        or not 0<band["economy_eur"]<=offer["nightly_eur_min"]
                        or band["conservative_eur"]<offer["nightly_eur_max"]):
                    raise ValueError("Faixa complementar de hospedagem inválida")
            if offer.get("evidence_kind","tariff_table") not in {"tariff_table","observed_calendar","indicative_tariff_table"}:
                raise ValueError("Tipo de evidência inválido")
            if offer.get("evidence_kind")=="indicative_tariff_table" and (
                    offer["status"]!="published_2027_season" or not offer["period_end"]):
                raise ValueError("Tarifa indicativa exige temporada publicada delimitada")
            if offer.get("evidence_kind")=="observed_calendar" and (
                    offer["status"]!="historical_september" or not offer["period_start"] or not offer["period_end"]):
                raise ValueError("Calendário histórico exige período observado")
            if not is_https_url(offer.get("source_url",prop["source_url"])):
                raise ValueError("Fonte da categoria inválida")
            start,end=(parse_iso_date(offer[k]) if offer[k] is not None else None
                       for k in ("period_start","period_end"))
            if start and end and start>end:
                raise ValueError("Vigência invertida")
            if offer["status"]=="published_2027_season" and (
                    start is None or start.year!=2027 or end and end.year!=2027):
                raise ValueError("Temporada 2027 sem evidência temporal")
            if offer["status"]=="historical_september" and (
                    start is None or end is None or not start<=date(2026,9,30)
                    or not end>=date(2026,9,1)):
                raise ValueError("Histórico de setembro incompatível")
            if offer["cancellation"] is not None and not offer["cancellation"].strip():
                raise ValueError("Condição de cancelamento inválida")
            if set(offer["mandatory_fees"])!={"cleaning_eur","service_eur","other_eur"}:
                raise ValueError("Taxas complementares inválidas")
            for value in offer["mandatory_fees"].values():
                _optional_amount(value)
            offer_ids.add(offer["id"])
            lo,hi=(_optional_amount(offer[k]) for k in ("nightly_eur_min","nightly_eur_max"))
            unpriced = offer["status"] in {"candidate_only","dated_stay_context"}
            if (unpriced and (lo is not None or hi is not None)
                    or not unpriced and (lo is None or lo<=0)
                    or hi is not None and (lo is None or hi<lo)
                    or offer["status"] in SEPTEMBER_REFERENCES and hi is None):
                raise ValueError("Preço anunciado incoerente")
            if offer["tax"] is not None:
                rate=_optional_amount(offer["tax"]["per_person_night_eur"])
                cap=offer["tax"]["max_nights"]
                tax=offer["tax"]
                if (rate is None or cap is not None and (type(cap) is not int or cap<1)
                        or tax["cap_status"] not in {"all_nights","published_limit","unknown"}
                        or (tax["cap_status"]=="published_limit")!=(cap is not None)
                        or not is_https_url(tax["source_url"])):
                    raise ValueError("Taxa publicada inválida")
                parse_iso_date(tax["checked_at"])
                start,end=(parse_iso_date(tax[k]) if tax[k] is not None else None
                           for k in ("effective_from","effective_to"))
                if start and end and start>end:
                    raise ValueError("Vigência de taxa inválida")
            minimum=offer["min_nights"]
            if minimum is not None and (type(minimum) is not int or minimum<1):
                raise ValueError("Estadia mínima inválida")
    for row in payload["food_evidence"]:
        if row["city"] not in CITIES or not is_https_url(row["source_url"]):
            raise ValueError("Fonte de alimentação inválida")
        parse_iso_date(row["checked_at"])
        for item in row["items"]:
            if item["unit"] not in {"person_dish","person_drink","person_meal","person_cover","shared_bottle"} or _optional_amount(item["eur"]) is None:
                raise ValueError("Preço de prato inválido")
    for item in payload.get("leisure_evidence",[]):
        if not is_https_url(item["source_url"]) or _optional_amount(item["eur"]) is None or not item["unit"] or not item["period"]:
            raise ValueError("Referência de lazer inválida")
        parse_iso_date(item["checked_at"])
    local_ids=set()
    for row in payload.get("local_transport_evidence",[]):
        if (not row["id"] or row["id"] in local_ids or row["city"] not in CITIES
                or row["unit"] not in {"person_ticket","person_pass"}
                or _optional_amount(row["amount_eur"]) is None or row["amount_eur"]<=0
                or not is_https_url(row["source_url"]) or not row["name"] or not row["period"] or not row["conditions"]):
            raise ValueError("Referência urbana italiana inválida")
        local_ids.add(row["id"])
        parse_iso_date(row["checked_at"])
    for transfer in payload.get("transfer_references",[]):
        if (not transfer["base_ids"] or not set(transfer["base_ids"])<=CITIES
                or not is_https_url(transfer["source_url"])
                or _optional_amount(transfer["eur_per_vehicle"]) is None):
            raise ValueError("Transfer de referência inválido")
        parse_iso_date(transfer["checked_at"])
    ids=set()
    for profile in payload["food_profiles"]:
        if profile["id"] in ids or any(_optional_amount(profile[k]) is None for k in FOOD_FIELDS):
            raise ValueError("Hipótese alimentar inválida")
        if "basis_notes" in profile:
            notes=profile["basis_notes"]
            if (not isinstance(notes,dict) or set(notes)!=set(FOOD_FIELDS)
                    or any(not isinstance(v,str) or not v.strip() for v in notes.values())):
                raise ValueError("Fundamentação alimentar incompleta")
        ids.add(profile["id"])


def _validate_dated_total(prop, offer, seen):
    from urllib.parse import urlsplit, parse_qs
    row=offer.get("published_stay_total")
    fields={"booking_id","checkin","checkout","travelers","currency","lodging",
            "published_taxes_and_fees","amount","checked_at"}
    if not isinstance(row,dict) or set(row)!=fields:
        raise ValueError("Contrato de total publicado inválido")
    ident=row["booking_id"]
    if not isinstance(ident,str) or not ident.isdecimal() or ident in seen:
        raise ValueError("Identidade Booking inválida ou repetida")
    start,end,checked=(parse_iso_date(row[k]) for k in ("checkin","checkout","checked_at"))
    if (start.year!=2027 or end.year!=2027 or not checked<=start<end
            or type(row["travelers"]) is not int or row["travelers"]!=2 or row["currency"]!="EUR"):
        raise ValueError("Janela, moeda ou ocupação inválida")
    a,b,total=(_optional_amount(row[k]) for k in ("lodging","published_taxes_and_fees","amount"))
    if any(v is None for v in (a,b,total)) or a<=0 or b<0 or a+b!=total:
        raise ValueError("Total publicado não reconciliado")
    url=urlsplit(offer["source_url"])
    query=parse_qs(url.query)
    if (url.hostname!="www.booking.com" or not url.path.startswith("/hotel/it/")
            or query.get("checkin")!=[row["checkin"]] or query.get("checkout")!=[row["checkout"]]
            or query.get("group_adults")!=["2"] or query.get("group_children")!=["0"]
            or query.get("no_rooms")!=["1"] or query.get("selected_currency")!=["EUR"]):
        raise ValueError("URL de total publicado incompatível")
    if (offer["breakfast"]!="unknown" or offer["tax"] is not None
            or any(v is not None for v in offer["mandatory_fees"].values())
            or offer["period_start"]!=row["checkin"]
            or offer["period_end"]!=(end-timedelta(days=1)).isoformat()
            or any(k in offer for k in ("honeymoon_fit","planning_range"))):
        raise ValueError("Total contextual não confirma encargos, café ou elegibilidade")
    seen.add(ident)


def dated_stay_references(payload, city, checkin, nights):
    """Read-only exact-window totals; no extrapolation or automatic selection."""
    if checkin is None or type(nights) is not int or nights<1:
        return []
    checkout=(parse_iso_date(checkin)+timedelta(days=nights)).isoformat()
    result=[]
    for prop in payload["properties"]:
        if prop["city"]!=city:
            continue
        for offer in prop["offers"]:
            if offer["status"]!="dated_stay_context":
                continue
            row=offer["published_stay_total"]
            if (row["checkin"],row["checkout"])!=(checkin,checkout):
                continue
            result.append({**row,"name":prop["name"],"category":prop["type"],
                           "room":offer["room"],"region":prop["region"],
                           "private_bath":prop["private_bath"],"source_url":offer["source_url"],
                           "conditions":offer["conditions"],"adoptable":False})
    return sorted(result,key=lambda r:(r["category"],r["amount"],r["booking_id"]))


def stay_reference(prop,offer,nights,*,checkin=None):
    """Arithmetic illustration of a published nightly reference; never a quote.

    Generic, old and unpriced offers remain contextual. An unverified bathroom
    or missing mandatory costs is visible, not silently treated as suitable.
    """
    if type(nights) is not int or nights<1:
        raise ValueError("Número de noites inválido")
    if offer["id"] not in {o["id"] for o in prop["offers"]}:
        raise ValueError("Oferta de outra hospedagem")
    eligible=(offer["status"] in SEPTEMBER_REFERENCES
              and prop["private_bath"] is True
              and (offer["min_nights"] is None or nights>=offer["min_nights"]))
    observed=offer.get("evidence_kind")=="observed_calendar"
    observed_nights=None
    extrapolated=False
    if observed:
        start,end=(parse_iso_date(offer[k]) for k in ("period_start","period_end"))
        observed_nights=(end-start).days+1
        extrapolated=nights>observed_nights
    date_match=None
    if checkin is not None:
        checkin=parse_iso_date(checkin)
        last=checkin+timedelta(days=nights-1)
        if offer["period_start"] and offer["period_end"]:
            start,end=(parse_iso_date(offer[k]) for k in ("period_start","period_end"))
            date_match=start<=checkin<=last<=end
            if offer["status"]=="historical_september" and checkin.year!=start.year:
                if observed:
                    try:
                        historical_start=checkin.replace(year=start.year)
                        extrapolated=extrapolated or not start<=historical_start<=historical_start+timedelta(days=nights-1)<=end
                    except ValueError:
                        extrapolated=True
                date_match=None
        elif offer["period_start"] and checkin<parse_iso_date(offer["period_start"]):
            date_match=False
    if date_match is False or extrapolated:
        eligible=False
    lo,hi=(_optional_amount(offer[k]) for k in ("nightly_eur_min","nightly_eur_max"))
    room_range=[float(lo*nights) if lo is not None else None,
                float(hi*nights) if hi is not None else None]
    tax=offer["tax"]
    tax_sample=None
    if tax is not None and tax["cap_status"]!="unknown":
        charged=min(nights,tax["max_nights"]) if tax["max_nights"] is not None else nights
        tax_sample=float(_optional_amount(tax["per_person_night_eur"])*2*charged)
    return {"property_id":prop["id"],"offer_id":offer["id"],"city":prop["city"],
            "nights":nights,"room_reference_range_eur":room_range,
            "tax_reference_eur":tax_sample,
            "tax_cap_documented":tax is not None and tax["cap_status"]!="unknown",
            "date_match":date_match,"observed_nights":observed_nights,"extrapolated":extrapolated,
            "mandatory_fees":dict(offer["mandatory_fees"]),
            "breakfast":offer["breakfast"],"eligible_reference":eligible,
            "reference_status":offer["status"],"confirmed_total_eur":None,
            "availability_confirmed":False,"reserved":False}


def food_profile_components(food, days, breakfasts_covered):
    """Shared FIN03B consumption quantities; no market average or quote."""
    if (type(days) is not int or days < 1 or type(breakfasts_covered) is not int
            or not 0 <= breakfasts_covered <= days):
        raise ValueError("Quantidade de refeições inválida")
    meals={k:_optional_amount(food.get(k)) for k in FOOD_FIELDS}
    return {k:None if v is None else v*(days-breakfasts_covered if k=="breakfast_per_couple" else days)
            for k,v in meals.items()}


def prepare_fin03b_inputs(snapshot,stays,food,*,breakfasts_covered,
                          extra_local_transport=None,additional_admissions=None,simulation_only=False):
    """Map explicitly chosen hypotheses to existing FIN03B fields.

    stays has city slots Rome/coast/Naples with nightly room and *total*
    mandatory fees for that stay. None is unknown; zero must be declared.
    Each stay declares its own breakfasts already paid, from zero to its nights.
    The aggregate must match those explicit declarations. A weighted daily food hypothesis
    preserves the existing FIN03B total. No persistence or adoption occurs.
    """
    nights={slot:snapshot[slot+"_nights"] for slot in ("rome","coast","naples")}
    if (any(type(n) is not int or n<0 for n in nights.values())
            or sum(nights.values())+1!=snapshot["days"]
            or snapshot["days"] not in range(8 if simulation_only else 10,16)
            or not nights["rome"] or not nights["coast"]):
        raise ValueError("Distribuição incompatível com ITA01")
    if set(stays)-set(nights):
        raise ValueError("Hospedagem de etapa desconhecida")
    expected={"rome":"rome","coast":snapshot["coast_base_proposed"],"naples":"naples"}
    values={}
    covered=0
    for slot,n in nights.items():
        if not n:
            if stays.get(slot) is not None:
                raise ValueError("Não inclua hospedagem em etapa sem noites")
            continue
        row=stays.get(slot)
        if row is None:
            values[slot+"_hotel_night"]=None
            continue
        if row["city"]!=expected[slot]:
            raise ValueError("Hospedagem incompatível com a base selecionada")
        included=row.get("breakfasts_covered",0)
        if type(included) is not int or not 0<=included<=n:
            raise ValueError("Cafés incluídos excedem as noites da hospedagem")
        if included and (row.get("breakfast_included") is not True
                         or row["nightly_eur"] is None or row["mandatory_fees_eur"] is None):
            raise ValueError("Cafés incluídos exigem hipótese de hospedagem com cobertura explícita")
        covered+=included
        nightly,fees=(_optional_amount(row[k]) for k in ("nightly_eur","mandatory_fees_eur"))
        values[slot+"_hotel_night"]=(None if nightly is None or fees is None
                                    else float((nightly*n+fees)/n))
    days=snapshot["days"]
    if type(breakfasts_covered) is not int or breakfasts_covered!=covered:
        raise ValueError("Quantidade de cafés já incluídos inválida")
    meals=food_profile_components(food,days,breakfasts_covered)
    values["food_couple_per_day"]=(None if any(v is None for v in meals.values())
                                    else float(sum(meals.values(),Decimal(0))/days))
    for field,v in (("extra_local_transport",extra_local_transport),
                    ("additional_admissions",additional_admissions)):
        parsed=_optional_amount(v)
        values[field]=None if parsed is None else float(parsed)
    return values


def compare_fin03b_hypotheses(payload,variants,visits,eurfx):
    """Compare explicitly entered hypotheses with the same visit basket.

    Delegate all money, duration and ticket calculations to FIN03B.
    No alternative is adopted; incomplete estimates remain incomplete.
    """
    from italy_honeymoon_model import italy_budget_preview, AIRPORT_TICKET_IDS
    # Defensive contract: the same documented airport leg cannot move between
    # fixed Passagens and Italy depending on which alternative is evaluated.
    shared={}
    for variant in variants:
        for aid,allocation in (variant.get("airport_allocations") or {}).items():
            if aid not in AIRPORT_TICKET_IDS or allocation is None:
                continue
            if aid in shared and shared[aid]!=allocation:
                raise ValueError("Atribuição de traslado divergente entre alternativas: "+aid)
            shared[aid]=allocation
    result=[]
    for variant in variants:
        snapshot=variant["snapshot"]
        preview=italy_budget_preview(payload,snapshot["variant"],variant["values"],eurfx,
            italy_days=snapshot["days"],snapshot=snapshot,visits=visits,
            remaining_allowance_eur=variant.get("remaining_allowance_eur"),
            airport_allocations=variant.get("airport_allocations"))
        conflicts=variant.get("calendar_conflicts",[])
        if conflicts:
            preview={**preview,"eligible":False,"replacement_brl":None,
                     "missing_inputs":[*preview["missing_inputs"],"calendar_conflicts"]}
        result.append({"label":variant["label"],"base":snapshot["coast_base_proposed"],
                       "days":snapshot["days"],"preview":preview})
    return result


def global_duration_rows(compared,scenario,french,plan,fx,*,rent_month=None):
    """Existing unified-budget sensitivity; no modification of the canonical plan.

    French reference costs are used unless a monthly rent hypothesis is entered.
    Invalid total durations are displayed as outside the current plan, not projected.
    """
    from unified_budget import scenario_total
    from trip_plan_model import MIN_TOTAL_DAYS, MAX_TOTAL_DAYS
    rows=[]
    for item in compared:
        p=item["preview"]
        # Include the actual remaining trip duration, not only generic reference periods.
        periods={30,45,60,plan["total_days"]-item["days"]}
        if item["days"]==15:
            periods.add(55)
        for days in sorted(periods):
            total_days=item["days"]+days
            compatible=(MIN_TOTAL_DAYS<=total_days<=MAX_TOTAL_DAYS and
                        plan["vacation_days"]>item["days"]+plan["setup_days"])
            row={"italy_days":item["days"],"france_days":days,"total_days":total_days,
                 "compatible":compatible,"italy_brl":p["replacement_brl"],
                 "total_brl":None,"margin_brl":None,"france_brl":None,
                 "available_for_france_brl":None}
            if compatible and p["eligible"] and p["replacement_brl"] is not None:
                result=scenario_total(scenario,french,french_days=days,
                    outings_weekly=0,outing_couple_eur=0,fx_brl_per_eur=fx,
                    use_budget_dining=True,reprice_euro_components=True,
                    rent_override_eur_month=rent_month,lodging_nights=days-1,
                    italy_override_brl=p["replacement_brl"])
                france=sum(result["new_components"].values())
                row.update(total_brl=result["total"],margin_brl=result["margin"],
                           france_brl=round(france,2),
                           available_for_france_brl=round(france+result["margin"],2))
            rows.append(row)
    return rows


def exit_comparison(options):
    """Same final night; only costs which differ between exit strategies.

    Keep costs for the rest of the trip outside this comparison. Each transport
    field is the complete incremental cost of that segment, not a fare added
    to existing FIN03B tickets. Zero requires an explicit input.
    """
    rows=[]
    for option in options:
        fields=("last_night_eur","to_last_hotel_eur","to_airport_eur","other_delta_eur")
        vals=[_optional_amount(option.get(k)) for k in fields]
        total=None if any(v is None for v in vals) else float(sum(vals,Decimal(0)))
        rows.append({"label":option["label"],"total_eur":total,
                     "missing": [k for k,v in zip(fields,vals) if v is None],
                     "known_subtotal_eur":float(sum((v for v in vals if v is not None),Decimal(0)))})
    return rows


def evidence_coverage(payload,nights):
    """Count independent properties rather than treating room variants as new evidence."""
    rows=[]
    for city in sorted(CITIES):
        props=[p for p in payload["properties"] if p["city"]==city]
        eligible=[(p,o) for p in props for o in p["offers"]
                  if stay_reference(p,o,nights)["eligible_reference"]]
        rows.append({"city":city,"properties":len(props),"eligible_properties":len({p["id"] for p,o in eligible}),
                     "published_2027":len({p["id"] for p,o in eligible if o["status"]=="published_2027_season"}),
                     "historical":len({p["id"] for p,o in eligible if o["status"]=="historical_september"}),
                     "undated":len({p["id"] for p,o in eligible if o["status"]=="seasonal_undated"})})
    return rows


def comparison_calendar_conflicts(snapshot,visits,departure):
    """Only detect documented calendar conflicts; never claim full feasibility."""
    start=parse_iso_date(departure)
    coast=start+timedelta(days=snapshot["rome_nights"])
    naples=coast+timedelta(days=snapshot["coast_nights"])
    end=start+timedelta(days=snapshot["days"]-1)
    warnings=[]
    for visit in visits:
        period=visit.get("period")
        exact=visit.get("exact_date")
        dest=visit["destination_id"]
        if period=="Última noite em Nápoles" and not snapshot["naples_nights"]:
            warnings.append(dest+": sem noite em Nápoles para o período selecionado")
        if exact:
            day=parse_iso_date(exact)
            if not start<=day<=end:
                warnings.append(dest+": data fora da etapa italiana")
            elif period=="Durante Roma" and not start<=day<coast:
                warnings.append(dest+": data fora da estadia em Roma")
            elif period=="Durante a Costa Amalfitana" and not coast<=day<naples:
                warnings.append(dest+": data fora da estadia costeira")
            elif period=="Última noite em Nápoles" and not naples<=day<end:
                warnings.append(dest+": data fora da estadia em Nápoles")
    return warnings


def researched_duration_examples(payload, housing, fx):
    """Illustrative fixed basket for A-D, not the user's plan or a quote.

    Room and food assumptions feed the original FIN03B. The hotel-fee
    allowances are explicit planning inputs (not confirmed totals).
    Keep the remaining allowance unset so a partial estimate is not adoptable.
    """
    from italy_honeymoon_model import flexible_proposal_snapshot
    properties={o["id"]:(p,o) for p in housing["properties"] for o in p["offers"]}
    room,rome_offer=properties["optimus_bb_double"]
    coast,coast_offer=properties["pensione_reale_double"]
    profile=next(p for p in housing["food_profiles"] if p["id"]=="balanced")
    local=next(p for p in housing["local_transport_evidence"] if p["id"]=="rome_bit")
    transfer=next(p for p in housing["transfer_references"] if p["name"].startswith("DT Service — Maiori"))
    visits=[{"destination_id":"italy_rome","attractions":["italy_rome__1","italy_rome__2","italy_rome__3"]},
            {"destination_id":"italy_amalfi","attractions":[]},
            {"destination_id":"italy_positano","attractions":[]}]
    rows=[]
    for label,days,europe,rome_nights in (("A",10,60,4),("B",12,60,4),("C",15,60,5),("D",15,55,5)):
        coast_nights=days-1-rome_nights
        snap=flexible_proposal_snapshot(payload,"balanced",rome_nights=rome_nights,
            coast_nights=coast_nights,naples_nights=0,coast_base="maiori",reset_editorial=True)
        # Room-only evidence remains separate from the editorial tax allowances.
        rref=stay_reference(room,rome_offer,rome_nights)
        cref=stay_reference(coast,coast_offer,coast_nights)
        # Rome: higher of two undated direct observations, not a September quote.
        rome_nightly=rome_offer["nightly_eur_max"]
        # Rome: operator tax per person/night; no late arrival assumed.
        # Coast: €8/couple/night explicit illustrative allowance, NOT a tariff.
        # Additional fees remain unknown and block completeness.
        rome_fees=rome_offer["tax"]["per_person_night_eur"]*2*rome_nights
        coast_fees=8*coast_nights
        stays={
            "rome":{"city":"rome","nightly_eur":rome_nightly,"mandatory_fees_eur":rome_fees,
                    "breakfast_included":rome_offer["breakfast"]=="included","breakfasts_covered":rome_nights},
            "coast":{"city":"maiori","nightly_eur":coast_offer["nightly_eur_min"],"mandatory_fees_eur":coast_fees,
                     "breakfast_included":coast_offer["breakfast"]=="included","breakfasts_covered":coast_nights},
        }
        # Editorial frequency: two BIT tickets/person/Rome night. Private
        # coast-to-NAP transfer once; no alternative bus or Alibus added.
        local_eur=local["amount_eur"]*4*rome_nights+transfer["eur_per_vehicle"]
        vals=prepare_fin03b_inputs(snap,stays,profile,breakfasts_covered=days-1,
            extra_local_transport=local_eur,additional_admissions=0)
        compared=compare_fin03b_hypotheses(payload,[{"label":label,"snapshot":snap,"values":vals,
            "remaining_allowance_eur":None,"airport_allocations":{"fco_termini":"italy"}}],visits,fx)[0]
        rows.append({**compared,"europe_days":europe,"total_days":days+europe,
                     "room_eur":rref["room_reference_range_eur"][1]+cref["room_reference_range_eur"][0],
                     "room_low_context_eur":rref["room_reference_range_eur"][0]+cref["room_reference_range_eur"][0],
                     "fee_allowance_eur":rome_fees+coast_fees,"coast_fee_allowance_eur":coast_fees,
                     "breakfasts_included":days-1,"rome_nights":rome_nights,"coast_nights":coast_nights,
                     "missing":["Tarifas e disponibilidade 2027","Taxa costeira e suplementos reais",
                                "Cartão/transportes locais adicionais, malas, alternativas de ferry",
                                "Provisão restante e experiências opcionais"],
                     "room_sources":[rome_offer.get("source_url",room["source_url"]),coast["source_url"]],
                     "room_names":[room["name"],coast["name"]],
                     "room_daily_eur":[rome_nightly,coast_offer["nightly_eur_min"]],
                     "room_periods":[rome_offer["period"],coast_offer["period"]],
                     "rome_tax_rate_couple":rome_offer["tax"]["per_person_night_eur"]*2,
                     "rome_tax_source":rome_offer["tax"]["source_url"],
                     "food_profile":dict(profile),"local_ticket_eur":local["amount_eur"],
                     "local_source":local["source_url"],"transfer_eur":transfer["eur_per_vehicle"],
                     "transfer_source":transfer["source_url"],
                     "reference_only":True})
    return rows


def researched_global_examples(examples,scenario,french,plan,fx):
    """Sensitivity only: substitute the partial Italy amount, retaining other
    historical provisions. Never label this a complete or adoptable total."""
    from unified_budget import scenario_total, italy_reference_amount
    from trip_plan_model import MIN_TOTAL_DAYS, MAX_TOTAL_DAYS
    rows=[]
    for row in examples:
        days=row["europe_days"]
        partial=round(row["preview"]["manual_plus_known_reference_eur"]*fx,2)
        args=dict(french_days=days,outings_weekly=0,outing_couple_eur=0,
                  fx_brl_per_eur=fx,use_budget_dining=True,reprice_euro_components=True,
                  lodging_nights=days-1)
        baseline=scenario_total(scenario,french,**args)
        result=scenario_total(scenario,french,italy_override_brl=partial,**args)
        rows.append({"label":row["label"],"italy_days":row["days"],"europe_days":days,
            "total_days":row["total_days"],"historical_italy_brl":italy_reference_amount(scenario),
            "partial_italy_brl":partial,"historical_comparison_brl":baseline["total"],
            "partial_sensitivity_brl":result["total"],
            "europe_components_brl":round(sum(result["new_components"].values()),2),
            "calendar_compatible":MIN_TOTAL_DAYS<=row["total_days"]<=MAX_TOTAL_DAYS and plan["vacation_days"]>row["days"]+plan["setup_days"],
            "complete_total_brl":None,"adoptable":False})
    return rows


def current_duration_rows(data, source_live, plan, eur_fx, chf_fx, *, adoptions=None, groups=None,
                          private_quote_collection=None):
    """Compare only the duration of the same itinerary through the canonical ledger."""
    from planning_workflow_model import compare_alternative
    from route_budget_model import grounded_itinerary_projection
    from trip_plan_model import MIN_TOTAL_DAYS, MAX_TOTAL_DAYS
    from stay_financial_projection import food_period_counts
    from rec08_economic_comparison_model import housing_window
    rows=[]
    for total in sorted({MIN_TOTAL_DAYS,50,55,60,65,MAX_TOTAL_DAYS,plan["total_days"]}):
        comparison=compare_alternative(plan,{"total_days":total},groups=groups)
        candidate=comparison["alternative"]
        window=housing_window(candidate)
        periods=food_period_counts(candidate)
        row={"total_days":total,"italy_days":candidate["italy_days"],
             "france_days":total-candidate["italy_days"],"nights":window["nights"],
             "food_periods":periods,"conflicts":comparison["timing_conflicts"],"report":None}
        if comparison["can_apply_official"]:
            row["report"]=grounded_itinerary_projection(data,source_live,candidate,
                eur_fx=eur_fx,chf_fx=chf_fx,adoptions=adoptions,groups=groups,
                private_quote_collection=private_quote_collection)
        rows.append(row)
    return rows
