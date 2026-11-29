"""REC08: shared, read-only economic evidence, never an official budget."""
from collections import defaultdict
from calendar import monthrange
from copy import deepcopy
from datetime import date, timedelta
from decimal import Decimal
from destination_identity import outing_destination_id
from money_units import known_brl
from official_budget_model import REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
from ux44_finance_comparison_model import compare_city_costs
from rec04_housing_costs import housing_cashflow

COMPONENTS = ("housing", "intercity", "urban_transport", "groceries", "dining", "last_mile")

def _add_months(day, months):
    index=day.year*12+day.month-1+months
    year, month0=divmod(index,12)
    return date(year,month0+1,min(day.day,monthrange(year,month0+1)[1]))


def comparison_basket(destination_ids, plan=None):
    ids = list(dict.fromkeys(outing_destination_id(d) for d in destination_ids))
    if not ids:
        raise ValueError("Escopo econômico vazio")
    if plan is None:
        start, end = date(2027,9,29), date(2027,11,27)
        basis = "reference_59_nights"
    else:
        departure = date.fromisoformat(plan["departure_date"])
        start = departure + timedelta(days=plan["italy_days"])
        end = departure + timedelta(days=plan["total_days"]-1)
        basis = "plan_calendar_assumption"
    nights = (end-start).days
    if not 1 <= nights <= 100:
        raise ValueError("Janela de estadia inválida")
    visits = []
    for d in ids:
        dates = sorted(day for day, stored in (plan or {}).get("assignments", {}).items()
                       if outing_destination_id(stored) == d and start <= date.fromisoformat(day) < end)
        visits.append({"destination_id":d, "dates":dates,
                       "kind":"dated_day" if len(dates)==1 else
                              "grouping_unresolved" if dates else "hypothetical_one_visit"})
    rolling=1
    while _add_months(start,rolling) < end:
        rolling+=1
    return {"checkin":start.isoformat(),"checkout":end.isoformat(),"nights":nights,
            "travelers":2,"window_basis":basis,"visits":visits,"destination_ids":ids,
            "calendar_months":(end.year-start.year)*12+end.month-start.month+1,
            "rolling_month_periods":rolling,
            "grouping_confirmed":False,"official_plan_modified":False}

def _range(values):
    return [min(values),max(values)] if values else None

def _brl(amount,currency):
    return known_brl({currency:amount},REFERENCE_EUR_BRL,REFERENCE_CHF_BRL) if currency in ("EUR","CHF") else None

def _housing(base,city,basket,sources):
    from base_research_expanded_model import observed_housing
    listings=[]
    for x in sources["rec06"]["housing"]:
        if x["base_id"]!=base:
            continue
        row=deepcopy(x)
        surcharge=x["short_stay_surcharge_eur_month"]
        threshold=x["short_stay_threshold_months"]
        row["short_stay_monthly_reference_eur"]=(round(x["monthly_eur_incl_charges"]+surcharge,2)
            if surcharge is not None
            and date.fromisoformat(basket["checkout"]) < _add_months(date.fromisoformat(basket["checkin"]),threshold)
            and date.fromisoformat(basket["checkout"]) >= _add_months(date.fromisoformat(basket["checkin"]),x["minimum_months"]) else None)
        listings.append(row)
    matched=[]
    for group in sources["housing"]["by_base"].get(base,{}).get("groups",[]):
        if (group["checkin"],group["checkout"])!=(basket["checkin"],basket["checkout"]):
            continue
        for record in group["records"]:
            q=record["quote"]; e=record["evaluation"]
            if (q["travelers"]!=2 or q["available_on_dates"] is not True
                    or q["mandatory_fees_verified"] is not True or e["expense_total"] is None
                    or any(q[k] is not True for k in ("private_entire_unit","furnished","short_stay_allowed"))):
                continue
            value=_brl(e["expense_total"],q["currency"])
            if value is None:
                continue
            deposit=q["refundable_deposit"]
            cash=(_brl(e["upfront_cash_exposure"],q["currency"])
                  if e["upfront_cash_exposure"] is not None else None)
            if q["currency"]=="EUR":
                cash=housing_cashflow(fx_brl_per_eur=REFERENCE_EUR_BRL,
                     refundable_deposit_eur=deposit,projected_total_brl=value)["initial_cash_reference_brl"]
            matched.append({"listing_id":record["listing_id"],"currency":q["currency"],
                            "expense":e["expense_total"],"expense_brl":value,"deposit":deposit,
                            "cash_brl":cash,"source_url":q["source_url"],"checked_at":q["checked_at"],
                            "contract_terms":record["contract_terms"],"cancellation_terms":record["cancellation_terms"],
                            "missing_requirements":record["missing_requirements"],"independently_verified":False})
    return {"historical_summary":observed_housing(city),"historical_offers":deepcopy(city["housing_offers"]),
            "rec06_listings":listings,"same_window_observations":matched,
            "documented_expense_range_brl":_range([x["expense_brl"] for x in matched]),
            "status":"documented_observations" if matched else "unknown","booking_confirmed":False}

def _rail(base,basket,local_ids,sources):
    refs=defaultdict(list)
    for row in sources["fares"].get("references",[])+sources["fares"].get("return_references",[]):
        # Do not double-count corroborated historical claims and calendar rows.
        if row["status"]!="observed_calendar":
            continue
        key=(outing_destination_id(row["origin_id"]),outing_destination_id(row["destination_id"]))
        refs[key].append(deepcopy(row))
    legacy=defaultdict(list)
    for row in sources.get("legacy_rail",{}).get("observations",[]):
        if (row.get("mode")!="rail" or row.get("fare_from_eur_person_oneway") is None
                or not row.get("source_url") or not row.get("evidence_date")):
            continue
        key=(outing_destination_id(row["origin_id"]),outing_destination_id(row["destination_id"]))
        legacy[key].append(deepcopy(row))
    quotes=defaultdict(list)
    for record in sources["rail_quotes"]["records"]:
        q=record["quote"]; out=record["outbound"]; back=record["inbound"]
        if (record["scope"]!="roundtrip" or not record["complete_documentation"] or not back
                or not record["return_calendar_documented"] or not record["same_destination_station"]
                or not record["same_base_station"] or q["travelers"]!=2 or q["total_minor"] is None):
            continue
        day=out["departure_at"][:10]
        if back["departure_at"][:10]!=day:
            continue
        key=(outing_destination_id(out["origin_id"]),outing_destination_id(out["destination_id"]),day)
        quotes[key].append(deepcopy(q))
    rows=[]
    for visit in basket["visits"]:
        d=visit["destination_id"]; local=d in local_ids
        matched=quotes.get((base,d,visit["dates"][0]),[]) if visit["kind"]=="dated_day" and not local else []
        rows.append({"destination_id":d,"local":local,"visit":deepcopy(visit),
             "outbound_references":deepcopy(refs.get((base,d),[])),
             "inbound_references":deepcopy(refs.get((d,base),[])),
             "legacy_outbound":deepcopy(legacy.get((base,d),[])),
             "legacy_inbound":deepcopy(legacy.get((d,base),[])),
             "roundtrip_observations":deepcopy(matched),
             "expense_range_brl":[0,0] if local else None,
             "status":"not_applicable_intercity" if local else "unknown"})
    # A complete calendar offer alone does not confirm eligibility, grouping
    # or a booked return. Never double a one-way fare or add unrelated offers.
    return {"visits":rows,"missing_destination_ids":[x["destination_id"] for x in rows if not x["local"]],
            "documented_expense_range_brl":[0,0] if all(x["local"] for x in rows) else None,
            "return_verified":False}

def _urban(base,basket,sources):
    current=next((x for x in sources["rec06"]["urban"] if x["base_id"]==base),None)
    standard=sources["market"]["urban_references"].get(base)
    if current:
        row=deepcopy(current)
        periods=(basket["calendar_months"] if base=="colmar" else
                 basket["rolling_month_periods"] if base=="freiburg" else None)
        # Freiburg rolling month and Colmar civil month are distinct.
        # Belfort is a usage cap, not an assumed number of journeys.
        row["hypothetical_couple_eur"]=round(current["amount_eur"]*2*periods,2) if periods is not None else None
        row["hypothetical_periods"]=periods
        return row
    if standard:
        return {**deepcopy(standard),"kind":"monthly_pass","amount_eur":standard["fare_eur_month_person"],
                "hypothetical_couple_eur":None,"hypothetical_periods":None}
    return None

def load_economic_sources(research):
    from city_market import project_market_evidence
    from data26a_housing_evidence_model import project_housing_evidence
    from data26b_rail_fare_evidence_model import load_rail_fares
    from data26b1_fare_reference_model import load_fare_references
    from rec06_base_research_model import load_rec06
    from rail_evidence_unified_model import load_rail_evidence
    from city_research_round2 import load_round2
    return {"market":project_market_evidence(),"legacy_rail":load_rail_evidence(),"round2":load_round2(),"housing":project_housing_evidence(research=research)["quotes"],
            "rail_quotes":load_rail_fares(),"fares":load_fare_references(),"rec06":load_rec06()}

def project_economics(base_ids,destination_ids,*,research,plan=None,local_by_base=None,sources=None):
    if not 1<=len(base_ids)<=5 or len(set(base_ids))!=len(base_ids):
        raise ValueError("Selecione uma a cinco bases distintas")
    basket=comparison_basket(destination_ids,plan)
    cities={x["id"]:x for x in research["cities"]}
    sources=load_economic_sources(research) if sources is None else sources
    common=sources["market"]["market"]["common_costs"]
    grocery=round(float(Decimal(str(common["groceries_eur_week_couple"]))*basket["nights"]/7),2)
    round2=sources.get("round2",{})
    dining={x["id"]:{"amount_eur_two":x["restaurant_two_midrange_eur"],
                    "source_url":x["restaurant_source_url"],"checked_at":round2.get("checked_at")}
            for x in round2.get("cities",[])}
    rows={}
    for base in base_ids:
        local={outing_destination_id(x) for x in (local_by_base or {}).get(base,[])}
        local|={d for d in basket["destination_ids"] if d==outing_destination_id(base)}
        housing=_housing(base,cities[base],basket,sources)
        rail=_rail(base,basket,local,sources)
        ranges={k:None for k in COMPONENTS}
        ranges["housing"]=housing["documented_expense_range_brl"]
        ranges["intercity"]=rail["documented_expense_range_brl"]
        known=[v for v in ranges.values() if v is not None]
        subtotal=[round(sum(x[i] for x in known),2) for i in (0,1)] if known else None
        illustrative=compare_city_costs({base:{"groceries":{"amount":grocery,"basis":"historical_reference",
            "source_url":common["source_url"]}}},nights=basket["nights"],travelers=2,
            eur_fx=REFERENCE_EUR_BRL)["cities"][base]
        rows[base]={"name":cities[base]["name"],"housing":housing,"intercity":rail,"urban":_urban(base,basket,sources),
                    "dining_reference":deepcopy(dining.get(base)),
                    "groceries_hypothesis":{"amount_eur":grocery,"amount_brl":illustrative["known_subtotal_brl"],
                        "weekly_eur_couple":common["groceries_eur_week_couple"],"source_url":common["source_url"],
                        "checked_at":sources["market"]["market"]["checked_at"],
                        "city_specific":False,"basis":"historical_common_basket_prorated_per_night"},
                    "documented_ranges_brl":ranges,"documented_subtotal_range_brl":subtotal,
                    "missing_components":[k for k in COMPONENTS if ranges[k] is None],
                    "complete_cost_range_brl":None,"budget_margin_brl":None}
    pairs=[]
    for i,a in enumerate(base_ids):
        for b in base_ids[i+1:]:
            shared=[k for k in COMPONENTS if rows[a]["documented_ranges_brl"][k] is not None
                    and rows[b]["documented_ranges_brl"][k] is not None]
            pairs.append({"base_ids":[a,b],"shared_components":shared,
                          "component_differences_brl":{k:[
                              round(rows[a]["documented_ranges_brl"][k][0]-rows[b]["documented_ranges_brl"][k][1],2),
                              round(rows[a]["documented_ranges_brl"][k][1]-rows[b]["documented_ranges_brl"][k][0],2)]
                              for k in shared},"overall_winner":None})
    return {"basket":basket,"base_ids":list(base_ids),"cities":rows,"pairs":pairs,
            "fx":{"EUR_BRL":REFERENCE_EUR_BRL,"CHF_BRL":REFERENCE_CHF_BRL,"basis":"UX127 historical reference, not live FX"},
            "regional_products":deepcopy(sources["fares"].get("regional_products",[])),
            "official_plan_modified":False,"applied_to_official_budget":False,"global_ranking":False}



def compare_explicit_hypotheses(projection, entries):
    """Full-window manual assumptions ONLY. Reuse UX44's expense and cash contract.

    One complete basket for each selected city, with no automatic price
    promotion or mutation. Compare shared categories when partial.
    """
    from ux44_finance_comparison_model import CATEGORIES, differences
    if set(entries)!=set(projection["base_ids"]):
        raise ValueError("Hipóteses devem corresponder às cidades selecionadas")
    b=projection["basket"]
    result={}
    for base in projection["base_ids"]:
        supplied=deepcopy(entries[base])
        if any(v.get("basis")!="manual_hypothesis" for k,v in supplied.items()
               if k!="deposit" and v is not None):
            raise ValueError("A simulação aceita somente hipóteses explícitas")
        city=compare_city_costs({base:supplied},nights=b["nights"],travelers=b["travelers"],
                                eur_fx=REFERENCE_EUR_BRL)["cities"][base]
        total=city["known_subtotal_eur"] if not city["missing_categories"] else None
        city["hypothetical_full_basket_eur"]=total
        city["hypothetical_full_basket_brl"]=city["known_subtotal_brl"] if total is not None else None
        city["hypothetical_cash_brl"]=housing_cashflow(fx_brl_per_eur=REFERENCE_EUR_BRL,
            refundable_deposit_eur=city["deposit_cash_hold_eur"],
            projected_total_brl=city["hypothetical_full_basket_brl"])["initial_cash_reference_brl"]
        result[base]=city
    shared=differences({"cities":result})
    complete=all(x["hypothetical_full_basket_eur"] is not None for x in result.values())
    return {"cities":result,"shared_categories":shared,"all_baskets_complete":complete,
            "lowest_hypothetical_bases":([b for b in result if result[b]["hypothetical_full_basket_eur"]==
                min(x["hypothetical_full_basket_eur"] for x in result.values())] if complete and len(result)>1 else []),
            "official_plan_modified":False,"applied_to_official_budget":False,
            "budget_margin_brl":None}
