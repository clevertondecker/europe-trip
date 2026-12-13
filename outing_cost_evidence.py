"""Source-aware supplemental outing costs; unknown is never interpreted as zero.

Existing fare/attraction prices are owned by attractions_model and not repeated.
"""
from __future__ import annotations
import json
from decimal import Decimal
from pathlib import Path
CATEGORIES={"local_transport","dining","extra_hotel","ticket","intercity_return","other"}
STATUS={"unknown","historical_observed","official_published","conditional"}
CURRENCIES={"EUR","CHF","BRL"}
UNITS={"couple","person","night","visit"}
FILE=Path(__file__).resolve().parent/"data"/"outing_cost_evidence_2027.json"

def validate_evidence(data:dict,catalog:dict|None=None)->dict:
    if data.get("schema_version")!=1 or not isinstance(data.get("items"),list):
        raise ValueError("Evidence schema invalid")
    destinations=None if catalog is None else {d["id"] for d in catalog["destinations"]}
    attraction_ids=None if catalog is None else {a["id"] for a in catalog["attractions"]}
    # Supplemental discovery destinations may have planning evidence without
    # being part of the 18 historical destinations. Do not expand core items.
    planning_destinations=destinations
    if destinations is not None:
        from ux62_supplemental_outings import supplemental_allowed
        planning_destinations=destinations|{row["destination_id"] for row in data.get("planning_references",[])
            if supplemental_allowed(row["destination_id"]) is not None}
    for item in data["items"]:
        if item["category"] not in CATEGORIES or item["status"] not in STATUS:
            raise ValueError("Unsupported cost item")
        if item.get("currency") not in CURRENCIES or item.get("unit") not in UNITS:
            raise ValueError("Invalid currency/unit")
        if destinations is not None and item.get("destination_id") not in destinations:
            raise ValueError("Unknown destination")
        if item.get("attraction_id") is not None and attraction_ids is not None and item["attraction_id"] not in attraction_ids:
            raise ValueError("Unknown attraction")
        if "occasion" in item and (item["occasion"]!="simple_lunch_main_dish"
                or item["category"]!="dining" or item["status"]!="conditional"
                or item["unit"]!="person" or item["currency"] not in ("EUR","CHF")):
            raise ValueError("Ocasião alimentar sem escopo compatível")
        if "excluded_weekdays" in item:
            weekdays=item["excluded_weekdays"]
            if (item.get("occasion")!="simple_lunch_main_dish" or not isinstance(weekdays,list)
                    or any(type(day) is not int or not 0<=day<=6 for day in weekdays)
                    or len(set(weekdays))!=len(weekdays) or len(weekdays)==7):
                raise ValueError("Restrição semanal de almoço inválida")
        value=item.get("amount")
        if value is None:
            if item["status"]!="unknown":raise ValueError("Known status without price")
        else:
            amount=Decimal(str(value))
            if not amount.is_finite() or amount<0:raise ValueError("Invalid amount")
            if item["status"]=="unknown":raise ValueError("Unverified numeric price")
            if not (isinstance(item.get("source_url"),str)
                    and item["source_url"].startswith("https://")
                    and item.get("verified_at") and item.get("validity_period")):
                raise ValueError("Price without dated verifiable source")
    # Unit references are alternatives, not incurred costs. They are kept
    # in the existing supplemental catalog and excluded from legacy sums.
    from evidence_validation import is_https_url, parse_iso_date
    seen=set()
    comparison_destinations=None
    if catalog is not None and any(r.get("comparison_only") is True for r in data.get("planning_references",[])):
        from trip01_supplemental_discovery import build_exploration_discovery
        comparison_destinations={r["id"] for r in build_exploration_discovery(catalog=catalog)["destinations"]}
    for row in data.get("planning_references",[]):
        allowed=comparison_destinations if row.get("comparison_only") is True else planning_destinations
        if (type(row.get("comparison_only",False)) is not bool
                or not row["id"] or row["id"] in seen
                or (allowed is not None and row["destination_id"] not in allowed)
                or row["category"] not in {"local_transport","extra_hotel"}
                or row["currency"] not in {"EUR","CHF"}
                or row["unit"] not in {"person_day","group_day","person_oneway","person_ticket","room_night"}
                or not is_https_url(row["source_url"])
                or not isinstance(row.get("additional_source_urls",[]),list)
                or any(not is_https_url(u) for u in row.get("additional_source_urls",[]))
                or not row["validity_period"] or not row["notes"]):
            raise ValueError("Referência complementar inválida")
        parse_iso_date(row["verified_at"])
        for v in (row["amount"],row.get("amount_max",row["amount"])):
            if type(v) not in (int,float) or not Decimal(str(v)).is_finite() or v<=0:
                raise ValueError("Preço complementar inválido")
        if row.get("amount_max",row["amount"])<row["amount"]:
            raise ValueError("Faixa complementar inválida")
        if ((row["category"]=="extra_hotel") != (row["unit"]=="room_night")
                or row["unit"]=="group_day" and
                (type(row.get("group_min")) is not int or type(row.get("group_max")) is not int
                 or not 1<=row["group_min"]<=2<=row["group_max"])):
            raise ValueError("Escopo de unidade complementar inválido")
        seen.add(row["id"])
    return data

def load_outing_evidence(path:Path=FILE,catalog:dict|None=None)->dict:
    return validate_evidence(json.loads(path.read_text(encoding="utf-8")),catalog)

def evidence_for_outing(destination_id:str,attraction_ids:list[str],
                        data:dict|None=None)->dict:
    data=validate_evidence(data or load_outing_evidence())
    selected=set(attraction_ids)
    items=[x for x in data["items"] if x["destination_id"]==destination_id
           and (x.get("attraction_id") is None or x["attraction_id"] in selected)]
    amounts={cur:Decimal("0") for cur in CURRENCIES}
    pending=[]
    for item in items:
        if item["amount"] is None or item["status"]=="conditional":pending.append(item)
        else:
            # No automatic multiplication of per-night/per-person costs without
            # nights and number of visitors explicitly modeled.
            if item["unit"] in ("couple","visit"):
                amounts[item["currency"]]+=Decimal(str(item["amount"]))
            else:pending.append(item)
    return {"items":items,"pending":pending,
            "known_by_currency":{k:float(v) for k,v in amounts.items()},
            "source_metadata":[{"category":x["category"],"source":x.get("source_url"),
                                "validity_period":x.get("validity_period")}
                               for x in items if x.get("source_url")]}


def planning_references_for_destination(destination_id, data=None, *, include_comparison_only=False):
    """Normalize only unit prices for two; never assume number of units/nights."""
    from destination_identity import outing_destination_id
    data=load_outing_evidence() if data is None else validate_evidence(data)
    destination_id=outing_destination_id(destination_id)
    result=[]
    for row in data.get("planning_references",[]):
        if (outing_destination_id(row["destination_id"])!=destination_id
                or row.get("comparison_only",False) and not include_comparison_only):
            continue
        multiplier=2 if row["unit"] in {"person_day","person_oneway","person_ticket"} else 1
        result.append({**row,"couple_unit_min":float(Decimal(str(row["amount"]))*multiplier),
                       "couple_unit_max":float(Decimal(str(row.get("amount_max",row["amount"])))*multiplier),
                       "included_in_budget":False})
    return result


def complementary_range(selections, eur_fx, chf_fx):
    """Calculate only selected additional units; alternatives never stack."""
    from decimal import ROUND_HALF_UP
    rates={"EUR":Decimal(str(eur_fx)), "CHF":Decimal(str(chf_fx))}
    if any(not x.is_finite() or x<=0 for x in rates.values()):
        raise ValueError("Câmbio inválido")
    seen=set()
    low=high=Decimal("0")
    for ref, qty in selections:
        key=(ref["destination_id"],ref["category"])
        if ref.get("included_in_budget"):
            raise ValueError("Referência já incluída no orçamento; não duplicar")
        if key in seen or type(qty) is not int or not 1<=qty<=100:
            raise ValueError("Seleção complementar duplicada ou quantidade inválida")
        seen.add(key)
        rate=rates[ref["currency"]]
        low+=Decimal(str(ref["couple_unit_min"]))*qty*rate
        high+=Decimal(str(ref["couple_unit_max"]))*qty*rate
    if not seen:
        raise ValueError("Nenhuma unidade selecionada")
    return tuple(float(x.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)) for x in (low,high))


def lunch_baseline_context(report):
    """Shared, fail-closed snapshot for the differential and hypothesis scope."""
    try:
        row=next((r for r in (report.get("rows") or ()) if r["key"]=="dining"),{})
        provenance=row.get("provenance") or ()
        if not isinstance(provenance,(list,tuple)):
            return None
        if any(not isinstance(x,dict) or not isinstance(x.get("reference_id"),str)
               for x in provenance):
            return None
        lunches=tuple(x for x in provenance if x["reference_id"].startswith("fin09a:lunch:"))
        return {"decision_origin":row.get("decision_origin"),
                "amount_brl":str(row["amount_brl"]) if row.get("amount_brl") is not None else None,
                "automatic":"dining" in (report.get("stay_automatic_keys") or ()),
                "lunches":lunches}
    except (KeyError,TypeError,AttributeError):
        return None


def lunch_calendar_context(detail):
    """Only calendar fields that can affect an explicitly selected lunch."""
    selection=detail.get("financial_selection") or {}
    return {"grouping_unresolved":bool(detail.get("grouping_unresolved")),
            "dates_incompatible":bool(selection.get("dates_incompatible")),
            "dates":selection.get("lunch_dates",()),
            "group_window":selection.get("lunch_group_window")}


def lunch_replacement_reference(report, ref):
    """One explicitly hypothetical couple lunch, compared with the actual automatic ledger.

    The FIN09A frequency is unchanged. This is a unit difference, not a new
    meal, an automatic itinerary cost, or a credit against the grocery basket.
    """
    from decimal import ROUND_HALF_UP
    if (ref.get("occasion")!="simple_lunch_main_dish" or ref.get("status")!="conditional"
            or ref.get("unit")!="person" or ref.get("currency") not in ("EUR","CHF")
            or ref.get("category")!="dining"):
        return None
    try:
        from datetime import date
        from evidence_validation import is_https_url
        from money_units import amount
        detail=report["destination_details"][ref["destination_id"]]
        calendar=lunch_calendar_context(detail)
        if calendar["grouping_unresolved"] or calendar["dates_incompatible"]:
            return None
        dates=calendar["dates"]
        excluded=ref.get("excluded_weekdays",[])
        if dates and not any(date.fromisoformat(day).weekday() not in excluded for day in dates):
            return None
        baseline_context=lunch_baseline_context(report)
        if (not baseline_context or not baseline_context["automatic"]
                or baseline_context["decision_origin"]!="automatic"
                or baseline_context["amount_brl"] is None):
            return None
        lunches=baseline_context["lunches"]
        if not lunches or any(not is_https_url(x.get("source_url")) for x in lunches):
            return None
        fx=amount(report["fx_eur"],strictly_positive=True)
        if any(x["currency"]!="EUR" or x["unit"]!="person_consumption"
               or amount(x["fx"])!=fx for x in lunches):
            return None
        quantity=sum((amount(x["quantity"]) for x in lunches),Decimal(0))
        if quantity<2:
            return None
        average=sum((amount(x["unit_amount"])*amount(x["quantity"]) for x in lunches),Decimal(0))/quantity
        rate=amount(report["fx_chf"] if ref["currency"]=="CHF" else report["fx_eur"],strictly_positive=True)
        cents=Decimal("0.01")
        baseline=(average*2*fx).quantize(cents,rounding=ROUND_HALF_UP)
        alternative=(amount(ref["amount"],strictly_positive=True)*2*rate).quantize(cents,rounding=ROUND_HALF_UP)
        # No credit or automatic consumption change from a contextual menu.
        if alternative<baseline:
            return None
        return {"baseline_brl":baseline,"alternative_brl":alternative,
                "difference_brl":alternative-baseline,
                "max_couple_lunches":int(quantity/2),
                "baseline_sources":tuple(dict.fromkeys(x["source_url"] for x in lunches))}
    except (ValueError,KeyError,TypeError,AttributeError,ArithmeticError):
        return None
