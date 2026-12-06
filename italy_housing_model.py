"""ITA03: small documentary short-stay catalogue, not a booking or price engine.

The existing ITA01 snapshot owns the stay distribution and FIN03B owns sums,
currency, fixed tickets, airport allocations, adoption and global reconciliation.
"""
from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from evidence_validation import is_https_url, parse_iso_date
from money_units import amount

FILE=Path(__file__).resolve().parent/"data"/"italy_housing_references_2027.json"
CITIES={"rome","maiori","minori","amalfi","salerno","positano","naples"}
SEPTEMBER_REFERENCES={"published_2027_season","historical_september","seasonal_undated"}
CONTEXT_ONLY={"old_historical","generic_undated","candidate_only"}
FOOD_FIELDS=("breakfast_per_couple","lunch_per_couple","dinner_per_couple","snacks_drinks_per_couple")


def _money(value):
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
    property_ids,property_names,offer_ids=set(),set(),set()
    for prop in payload["properties"]:
        key=(prop["city"],prop["name"].strip().casefold())
        if (prop["id"] in property_ids or key in property_names
                or prop["city"] not in CITIES or prop["travelers"]!=2
                or prop["exclusive_room_or_unit"] is not True
                or prop["private_bath"] not in (True,False,None)
                or not is_https_url(prop["source_url"])):
            raise ValueError("Hospedagem italiana inválida ou duplicada")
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
            offer_ids.add(offer["id"])
            lo,hi=(_money(offer[k]) for k in ("nightly_eur_min","nightly_eur_max"))
            if (offer["status"]=="candidate_only" and (lo is not None or hi is not None)
                    or offer["status"]!="candidate_only" and (lo is None or lo<=0)
                    or hi is not None and (lo is None or hi<lo)
                    or offer["status"] in SEPTEMBER_REFERENCES and hi is None):
                raise ValueError("Preço anunciado incoerente")
            if offer["tax"] is not None:
                rate=_money(offer["tax"]["per_person_night_eur"])
                cap=offer["tax"]["max_nights"]
                if rate is None or cap is not None and (type(cap) is not int or cap<1):
                    raise ValueError("Taxa publicada inválida")
            minimum=offer["min_nights"]
            if minimum is not None and (type(minimum) is not int or minimum<1):
                raise ValueError("Estadia mínima inválida")
    for row in payload["food_evidence"]:
        if row["city"] not in CITIES or not is_https_url(row["source_url"]):
            raise ValueError("Fonte de alimentação inválida")
        parse_iso_date(row["checked_at"])
        for item in row["items"]:
            if item["unit"]!="person_dish" or _money(item["eur"]) is None:
                raise ValueError("Preço de prato inválido")
    ids=set()
    for profile in payload["food_profiles"]:
        if profile["id"] in ids or any(_money(profile[k]) is None for k in FOOD_FIELDS):
            raise ValueError("Hipótese alimentar inválida")
        ids.add(profile["id"])


def stay_reference(prop,offer,nights):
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
    lo,hi=(_money(offer[k]) for k in ("nightly_eur_min","nightly_eur_max"))
    room_range=[float(lo*nights) if lo is not None else None,
                float(hi*nights) if hi is not None else None]
    tax=offer["tax"]
    tax_sample=None
    if tax is not None:
        charged=min(nights,tax["max_nights"]) if tax["max_nights"] is not None else nights
        tax_sample=float(_money(tax["per_person_night_eur"])*2*charged)
    return {"property_id":prop["id"],"offer_id":offer["id"],"city":prop["city"],
            "nights":nights,"room_reference_range_eur":room_range,
            "tax_reference_eur":tax_sample,
            "tax_cap_documented":tax is not None and tax["max_nights"] is not None,
            "breakfast":offer["breakfast"],"eligible_reference":eligible,
            "reference_status":offer["status"],"confirmed_total_eur":None,
            "availability_confirmed":False,"reserved":False}


def prepare_fin03b_inputs(snapshot,stays,food,*,breakfasts_covered,
                          extra_local_transport=None,additional_admissions=None):
    """Map explicitly chosen hypotheses to existing FIN03B fields.

    stays has city slots Rome/coast/Naples with nightly room and *total*
    mandatory fees for that stay. None is unknown; zero must be declared.
    Breakfasts already paid in lodging or experiences are explicit counts,
    not inferred from unverified offers. A weighted daily food hypothesis
    preserves the existing FIN03B total. No persistence or adoption occurs.
    """
    nights={slot:snapshot[slot+"_nights"] for slot in ("rome","coast","naples")}
    if (any(type(n) is not int or n<0 for n in nights.values())
            or sum(nights.values())+1!=snapshot["days"]
            or snapshot["days"] not in range(10,16)
            or not nights["rome"] or not nights["coast"]):
        raise ValueError("Distribuição incompatível com ITA01")
    if set(stays)-set(nights):
        raise ValueError("Hospedagem de etapa desconhecida")
    expected={"rome":"rome","coast":snapshot["coast_base_proposed"],"naples":"naples"}
    values={}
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
        nightly,fees=(_money(row[k]) for k in ("nightly_eur","mandatory_fees_eur"))
        values[slot+"_hotel_night"]=(None if nightly is None or fees is None
                                    else float((nightly*n+fees)/n))
    days=snapshot["days"]
    if type(breakfasts_covered) is not int or not 0<=breakfasts_covered<=sum(nights.values()):
        raise ValueError("Quantidade de cafés já incluídos inválida")
    meals={k:_money(food.get(k)) for k in FOOD_FIELDS}
    if any(v is None for v in meals.values()):
        values["food_couple_per_day"]=None
    else:
        meal_total=sum((v*days for v in meals.values()),Decimal(0))
        meal_total-=meals["breakfast_per_couple"]*breakfasts_covered
        values["food_couple_per_day"]=float(meal_total/days)
    for field,v in (("extra_local_transport",extra_local_transport),
                    ("additional_admissions",additional_admissions)):
        parsed=_money(v)
        values[field]=None if parsed is None else float(parsed)
    return values


def compare_fin03b_hypotheses(payload,variants,visits,eurfx):
    """Compare explicitly entered hypotheses with the same visit basket.

    Delegate all money, duration and ticket calculations to FIN03B.
    No alternative is adopted; incomplete estimates remain incomplete.
    """
    from italy_honeymoon_model import italy_budget_preview
    result=[]
    for variant in variants:
        snapshot=variant["snapshot"]
        preview=italy_budget_preview(payload,snapshot["variant"],variant["values"],eurfx,
            italy_days=snapshot["days"],snapshot=snapshot,visits=visits,
            remaining_allowance_eur=variant.get("remaining_allowance_eur"),
            airport_allocations=variant.get("airport_allocations"))
        result.append({"label":variant["label"],"base":snapshot["coast_base_proposed"],
                       "days":snapshot["days"],"preview":preview})
    return result
