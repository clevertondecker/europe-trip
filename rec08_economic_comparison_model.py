"""REC08: shared, read-only economic evidence, never an official budget."""
from collections import defaultdict
from functools import lru_cache
from calendar import monthrange
from copy import deepcopy
from datetime import date, timedelta
from decimal import Decimal
from destination_identity import outing_destination_id
from money_units import known_brl
from official_budget_model import REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
from ux44_finance_comparison_model import compare_city_costs
from rec04_housing_costs import housing_cashflow

COMPONENTS = ("housing", "intercity", "urban_transport", "groceries", "dining", "last_mile", "extra_hotel", "attractions")

def _add_months(day, months):
    index=day.year*12+day.month-1+months
    year, month0=divmod(index,12)
    return date(year,month0+1,min(day.day,monthrange(year,month0+1)[1]))


def housing_window(plan=None):
    """Same stage window used by REC08 and private accommodation research."""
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
    return {"checkin":start.isoformat(),"checkout":end.isoformat(),"nights":nights,
            "window_basis":basis,"travelers":2}


def comparison_basket(destination_ids, plan=None, *, sensitivity_window=None):
    ids = sorted(set(outing_destination_id(d) for d in destination_ids))
    if not ids:
        raise ValueError("Escopo econômico vazio")
    if sensitivity_window is not None:
        if plan is not None:
            raise ValueError("Janela de sensibilidade não pode usar roteiro oficial")
        start, nights = sensitivity_window
        if type(start) is not date or type(nights) is not int or nights not in (30, 40, 50) or start.year != 2027 or start.month not in (10, 11, 12):
            raise ValueError("Janela FIN22 inválida")
        stay = {"checkin": start.isoformat(), "checkout": (start + timedelta(days=nights)).isoformat(),
                "nights": nights, "window_basis": "fin22_sensitivity", "travelers": 2}
    else:
        stay=housing_window(plan)
    start,end=map(date.fromisoformat,(stay["checkin"],stay["checkout"]))
    nights,basis=stay["nights"],stay["window_basis"]
    visits = []
    assignments = (plan or {}).get("assignments", {})
    # Adjacent assignments to different cities may share a journey. The
    # current TripPlan has no explicit multi-city ticket or group identity.
    by_day = {date.fromisoformat(day):outing_destination_id(stored)
              for day,stored in assignments.items() if start <= date.fromisoformat(day) < end}
    for d in ids:
        dates = sorted(day for day, stored in (plan or {}).get("assignments", {}).items()
                       if outing_destination_id(stored) == d and start <= date.fromisoformat(day) < end)
        days=[date.fromisoformat(day) for day in dates]
        contiguous=bool(days) and (days[-1]-days[0]).days+1==len(days)
        shared=any(by_day.get(day+timedelta(days=delta)) not in (None,d)
                   for day in days for delta in (-1,1))
        kind=("grouping_unresolved" if shared or (days and not contiguous) else
              "dated_day" if len(days)==1 else "dated_span" if days else "hypothetical_one_visit")
        visits.append({"destination_id":d, "dates":dates,"kind":kind,
                       "shared_journey_possible":shared,
                       "candidate_external_nights":len(days)-1 if kind=="dated_span" else
                                                  0 if kind=="dated_day" else None})
    rolling=1
    while _add_months(start,rolling) < end:
        rolling+=1
    return {"checkin":start.isoformat(),"checkout":end.isoformat(),"nights":nights,
            "travelers":2,"window_basis":basis,"visits":visits,"destination_ids":ids,
            "calendar_months":(end.year-start.year)*12+end.month-start.month+1-int(end.day==1),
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
        from housing_finance_model import rec06_monthly_terms
        terms=rec06_monthly_terms(x,basket)
        row["short_stay_monthly_reference_eur"]=(terms["monthly"] if terms["applicable"] and terms["surcharge_applies"] else None)
        row["housing_monthly_terms"]=terms
        listings.append(row)
    matched=[]
    for group in sources["housing"]["by_base"].get(base,{}).get("groups",[]):
        if (group["checkin"],group["checkout"])!=(basket["checkin"],basket["checkout"]):
            continue
        for record in group["records"]:
            q=record["quote"]; e=record["evaluation"]
            from housing_finance_model import structured_price_eligible
            if not structured_price_eligible(record):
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
                            "missing_requirements":record["missing_requirements"],"independently_verified":False,
                            "amenities":{k:q.get(k) for k in ("internet_verified","work_space_verified",
                                        "kitchen_verified","laundry_verified","station_access_verified")}})
    # Keep the canonical DATA47B groups separate from historical prices and
    # same-window quotes. No extrapolated total, financial adoption or booking.
    from housing_finance_model import monthly_reference_terms
    monthly = sources.get("monthly_housing", {})
    references = [{**deepcopy(x), "stay_terms": monthly_reference_terms(x, basket)}
                  for x in monthly.get("records_by_base", {}).get(base, [])]
    return {"monthly_references": references,
            "monthly_reference_groups": deepcopy(monthly.get("by_base", {}).get(base, [])),
            "historical_summary":observed_housing(city),"historical_offers":deepcopy(city["housing_offers"]),
            "rec06_listings":listings,"same_window_observations":matched,
            "documentary_candidates":deepcopy(sources.get("housing_candidates",{}).get("by_base",{}).get(base,[])),
            "documented_expense_range_brl":_range([x["expense_brl"] for x in matched]),
            "work_ready_expense_range_brl":_range([x["expense_brl"] for x in matched
                if all(x["amenities"].get(k) is True for k in ("internet_verified","work_space_verified","kitchen_verified"))]),
            "status":"documented_observations" if matched else "unknown","booking_confirmed":False}

def directional_reference_indexes(sources, *, include_fin18=True):
    """Same exact-pair index for REC08 and sparse itinerary lookups."""
    refs=defaultdict(list)
    for row in sources["fares"].get("references",[])+sources["fares"].get("return_references",[])+sources["fares"].get("additional_directional_references",[])+(sources["fares"].get("fin18_calendar_references",[]) if include_fin18 else []):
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
    return refs,legacy


def _rail(base,basket,local_ids,sources, *, include_fin18=True):
    refs,legacy=directional_reference_indexes(sources, include_fin18=include_fin18)
    from log01d_fare_planning_model import published_fin18_range_index
    published = published_fin18_range_index(sources) if include_fin18 else {}
    quotes=defaultdict(list)
    for record in sources["rail_quotes"]["records"]:
        q=record["quote"]; out=record["outbound"]; back=record["inbound"]
        key=(outing_destination_id(out["origin_id"]),outing_destination_id(out["destination_id"]))
        quotes[key].append(record)
    rows=[]
    for visit in basket["visits"]:
        d=visit["destination_id"]; local=d in local_ids
        found=[]; usable=[]
        for record in quotes.get((base,d),[]) if not local else []:
            q=record["quote"]; out=record["outbound"]; back=record["inbound"]
            reasons=[]
            if visit["kind"] not in ("dated_day","dated_span"):
                reasons.append("datas_ou_agrupamento_pendentes")
            elif (not back or out["departure_at"][:10]!=visit["dates"][0]
                  or back["departure_at"][:10]!=visit["dates"][-1]
                  or back["arrival_at"][:10]>=basket["checkout"]):
                reasons.append("datas_incompativeis")
            if not (record["scope"]=="roundtrip" and record["complete_documentation"] and back
                    and record["return_calendar_documented"] and record["same_destination_station"]
                    and record["same_base_station"] and q["travelers"]==2 and q["total_minor"] is not None):
                reasons.append("ida_volta_ou_condicoes_incompletas")
            # DATA26B's field is free text; only the documented 'none'
            # eligibility token means no special discount required.
            if q.get("discount_eligibility")!="none":
                reasons.append("elegibilidade_nao_demonstrada")
            value=_brl(q["total_minor"]/100,q["currency"]) if q["total_minor"] is not None else None
            if value is None:
                reasons.append("moeda_ou_valor_nao_comparavel")
            observation={**deepcopy(q),"expense_brl":value,"exclusion_reasons":reasons,
                         "usable_for_documentary_scenario":not reasons}
            found.append(observation)
            if not reasons:
                usable.append(observation)
        # Alternatives for one roundtrip are never summed. Comparable
        # commercial conditions yield a sample range, not a cheapest offer.
        signatures={tuple(q[k] for k in ("fare_class","fare_conditions","ticket_structure",
                          "refundability","changeability")) for q in usable}
        comparable=bool(usable) and len(signatures)==1
        price=[0,0] if local else _range([q["expense_brl"] for q in usable]) if comparable else None
        status=("not_applicable_intercity" if local else "documented_usable" if comparable else
                "offers_not_equivalent" if usable else "documented_not_usable" if found else "unknown")
        rows.append({"destination_id":d,"local":local,"visit":deepcopy(visit),
             "outbound_references":deepcopy(refs.get((base,d),[])),
             "inbound_references":deepcopy(refs.get((d,base),[])),
             "legacy_outbound":deepcopy(legacy.get((base,d),[])),
             "legacy_inbound":deepcopy(legacy.get((d,base),[])),
             "roundtrip_observations":found,"usable_quote_ids":[q["id"] for q in usable] if comparable else [],
             "expense_range_brl":price,"status":status,
             "scenario_basis":"candidate_overnight_span" if visit["kind"]=="dated_span" else
                              "explicit_dated_day" if visit["kind"]=="dated_day" else "unresolved"})
        if not local and (published.get((base,d)) or published.get((d,base))):
            rows[-1]["published_normal_ranges"] = {
                "outbound": deepcopy(published.get((base,d), [])),
                "inbound": deepcopy(published.get((d,base), [])),
            }
    totals=summarize_documented_ranges({x["destination_id"]:x["expense_range_brl"] for x in rows})
    return {"visits":rows,"missing_destination_ids":totals["missing"],
            "documented_expense_range_brl":totals["complete"],"documented_subtotal_range_brl":totals["subtotal"],
            "return_verified":False}


def summarize_documented_ranges(ranges):
    """Sum only nonoverlapping expense components with common scope."""
    known=[v for v in ranges.values() if v is not None]
    missing=[k for k,v in ranges.items() if v is None]
    subtotal=[round(sum(v[i] for v in known),2) for i in (0,1)] if known else None
    return {"subtotal":subtotal,"missing":missing,"complete":subtotal if not missing else None}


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

@lru_cache(maxsize=1)
def _itinerary_rail_sources():
    """Only versioned public rail evidence; shared REC08 producer, no market/session data."""
    from data26b_rail_fare_evidence_model import load_rail_fares
    from data26b1_fare_reference_model import load_fare_references
    from rail_evidence_unified_model import load_rail_evidence
    return {"legacy_rail": load_rail_evidence(include_fare_provenance=True),
            "rail_quotes": load_rail_fares(), "fares": load_fare_references()}


def project_itinerary_intercity(plan, destination_ids):
    """Narrow REC08 projection for the canonical selected route, not all base research."""
    base = outing_destination_id(plan["base_city"])
    basket = comparison_basket(destination_ids, plan)
    sources = _itinerary_rail_sources()
    # FIN18 is research evidence, not an adopted itinerary budget input.
    rail = _rail(base, basket, {base}, sources, include_fin18=False)
    return {"base_ids": [base], "cities": {base: {"intercity": rail}},
            "regional_products": relevant_products(sources["fares"].get("regional_products", []),
                                                   [base], basket["destination_ids"])}


def load_economic_sources(research):
    from city_market import project_market_evidence
    from data26a_housing_evidence_model import project_housing_evidence
    from data26b_rail_fare_evidence_model import load_rail_fares
    from data26b1_fare_reference_model import load_fare_references
    from rec06_base_research_model import load_rec06
    from rail_evidence_unified_model import load_rail_evidence
    from city_research_round2 import load_round2
    housing=project_housing_evidence(research=research)
    return {"market":project_market_evidence(),"legacy_rail":load_rail_evidence(include_fare_provenance=True),"round2":load_round2(),
            "housing":housing["quotes"],"housing_candidates":housing["candidates"],
            "monthly_housing":housing["monthly_offers"],
            "rail_quotes":load_rail_fares(),"fares":load_fare_references(),"rec06":load_rec06()}

def _full_window_evidence(base,basket,sources):
    """Optional upstream documentary totals, NOT estimates or UI inputs.

    No production source currently supplies complete stay-wide records for
    these categories. Keep this narrow seam for a future validated provider;
    each record is one full, nonoverlapping category for the exact basket.
    Housing and intercity retain DATA26A/B's dedicated contracts.
    """
    from evidence_validation import is_https_url
    from money_units import amount
    result={}
    allowed=set(COMPONENTS)-{"housing","intercity"}
    for record in sources.get("full_window_components",[]):
        if record.get("base_id")!=base or record.get("basket")!=basket:
            continue
        category=record.get("component")
        if (category not in allowed or record.get("basis")!="documented_full_component"
                or record.get("unit")!="couple_full_basket"
                or record.get("all_mandatory_costs_included") is not True
                or record.get("nonoverlapping_scope") is not True
                or not is_https_url(record.get("source_url"))):
            raise ValueError("Componente documental incompleto ou sobreposto")
        if category in result:
            raise ValueError("Mais de um total documental para a mesma rubrica")
        checked=date.fromisoformat(record["checked_at"])
        if checked > date.fromisoformat(basket["checkout"]):
            raise ValueError("Data documental incompatível")
        value=record.get("amount")
        if type(value) not in (int,float):
            raise ValueError("Preço documental desconhecido")
        amount(value)
        brl=_brl(value,record.get("currency"))
        if brl is None:
            raise ValueError("Moeda documental não suportada")
        result[category]={**deepcopy(record),"range_brl":[brl,brl]}
    return result


def project_economics(base_ids,destination_ids,*,research,plan=None,local_by_base=None,sources=None,market_observations=None,market_window=None,sensitivity_window=None):
    if not 1<=len(base_ids)<=5 or len(set(base_ids))!=len(base_ids):
        raise ValueError("Selecione uma a cinco bases distintas")
    basket=comparison_basket(destination_ids,plan,sensitivity_window=sensitivity_window)
    cities={x["id"]:x for x in research["cities"]}
    sources=load_economic_sources(research) if sources is None else sources
    from housing_assisted_model import market_projection
    market=market_projection(market_observations or [],list(cities),market_window)
    common=sources["market"]["market"]["common_costs"]
    grocery=round(float(Decimal(str(common["groceries_eur_week_couple"]))*basket["nights"]/7),2)
    from city_research_round2 import dining_references, coworking_references
    dining=dining_references(sources.get("round2",{}))
    coworking=coworking_references(sources.get("round2",{}))
    rows={}
    for base in base_ids:
        local={outing_destination_id(x) for x in (local_by_base or {}).get(base,[])}
        local|={d for d in basket["destination_ids"] if d==outing_destination_id(base)}
        housing=_housing(base,cities[base],basket,sources)
        housing["assisted_market"]=market[base]
        rail=_rail(base,basket,local,sources)
        ranges={k:None for k in COMPONENTS}
        ranges["housing"]=housing["documented_expense_range_brl"]
        ranges["intercity"]=rail["documented_expense_range_brl"]
        # Principal lodging is retained during external nights. Extra hotel
        # is zero only when all selected nonlocal outings have single dates.
        if all(x["local"] or x["visit"]["kind"]=="dated_day" for x in rail["visits"]):
            ranges["extra_hotel"]=[0,0]
        additional=_full_window_evidence(base,basket,sources)
        for category,record in additional.items():
            if ranges[category] is not None and ranges[category]!=record["range_brl"]:
                raise ValueError("Componente documental contradiz despesa não aplicável")
            ranges[category]=record["range_brl"]
        totals=summarize_documented_ranges(ranges)
        illustrative=compare_city_costs({base:{"groceries":{"amount":grocery,"basis":"historical_reference",
            "source_url":common["source_url"]}}},nights=basket["nights"],travelers=2,
            eur_fx=REFERENCE_EUR_BRL)["cities"][base]
        rows[base]={"base_id":base,"name":cities[base]["name"],"housing":housing,"intercity":rail,"urban":_urban(base,basket,sources),
                    "dining_reference":deepcopy(dining.get(base)),
                    "coworking_reference":deepcopy(coworking.get(base)),
                    "groceries_hypothesis":{"amount_eur":grocery,"amount_brl":illustrative["known_subtotal_brl"],
                        "weekly_eur_couple":common["groceries_eur_week_couple"],"source_url":common["source_url"],
                        "checked_at":sources["market"]["market"]["checked_at"],
                        "city_specific":False,"basis":"historical_common_basket_prorated_per_night"},
                    "documented_ranges_brl":ranges,"documented_subtotal_range_brl":totals["subtotal"],
                    "additional_documented_components":additional,
                    "missing_components":totals["missing"],
                    "complete_cost_range_brl":totals["complete"],"budget_margin_brl":None}
    pairs=[]
    for i,a in enumerate(base_ids):
        for b in base_ids[i+1:]:
            shared=[k for k in COMPONENTS if rows[a]["documented_ranges_brl"][k] is not None
                    and rows[b]["documented_ranges_brl"][k] is not None and k!="housing"]
            # A shared window alone does not make accommodations equivalent.
            ra,rb=rows[a]["housing"]["work_ready_expense_range_brl"],rows[b]["housing"]["work_ready_expense_range_brl"]
            if ra is not None and rb is not None:
                shared.insert(0,"housing")
            def bounds(city,k):
                return rows[city]["housing"]["work_ready_expense_range_brl"] if k=="housing" else rows[city]["documented_ranges_brl"][k]
            pairs.append({"base_ids":[a,b],"shared_components":shared,
                          "component_differences_brl":{k:[
                              round(bounds(a,k)[0]-bounds(b,k)[1],2),
                              round(bounds(a,k)[1]-bounds(b,k)[0],2)]
                              for k in shared},"overall_winner":None})
    corridors = sources["fares"].get("fin18_regional_corridors", [])
    return {"basket":basket,"base_ids":list(base_ids),"cities":rows,"pairs":pairs,
            **({"fin18_regional_corridors": deepcopy(corridors)} if corridors else {}),
            "fx":{"EUR_BRL":REFERENCE_EUR_BRL,"CHF_BRL":REFERENCE_CHF_BRL,"basis":"UX127 historical reference, not live FX"},
            "regional_products":relevant_products(sources["fares"].get("regional_products",[]),base_ids,basket["destination_ids"]),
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
        housing=supplied.get("housing") or {}
        origin=housing.get("housing_origin") or {}
        if origin.get("utilities_fully_included") is True:
            extra=supplied.get("utilities_internet") or {}
            if extra.get("amount") not in (None, ""):
                from ux44_finance_comparison_model import _money
                if _money(extra["amount"]) != 0:
                    raise ValueError("Contas já incluídas na referência de moradia")
        provenance={}
        for k,v in supplied.items():
            if k=="deposit" or v is None:
                continue
            if v.get("basis") not in ("manual_hypothesis","planning_estimate"):
                raise ValueError("A simulação aceita somente hipóteses explícitas")
            if v["basis"]=="planning_estimate" and not v.get("source_url"):
                raise ValueError("Estimativa exige fonte")
            provenance[k]=deepcopy(v)
            # UX44 performs the same arithmetic; REC08 preserves adoption
            # provenance separately, not as a confirmed historical total.
            v["basis"]="manual_hypothesis"
        city=compare_city_costs({base:supplied},nights=b["nights"],travelers=b["travelers"],
                                eur_fx=REFERENCE_EUR_BRL)["cities"][base]
        total=city["known_subtotal_eur"] if not city["missing_categories"] else None
        city["input_provenance"]=provenance
        city["hypothetical_full_basket_eur"]=total
        city["hypothetical_full_basket_brl"]=city["known_subtotal_brl"] if total is not None else None
        city["hypothetical_cash_brl"]=housing_cashflow(fx_brl_per_eur=REFERENCE_EUR_BRL,
            refundable_deposit_eur=city["deposit_cash_hold_eur"],
            projected_total_brl=city["hypothetical_full_basket_brl"])["initial_cash_reference_brl"]
        result[base]=city
    shared=differences({"cities":result})
    complete=all(x["hypothetical_full_basket_eur"] is not None for x in result.values())
    common_subtotals={base:round(sum(x["amounts_eur"][base] for x in shared),2)
                      for base in result} if shared else {}
    return {"cities":result,"shared_categories":shared,"shared_subtotals_eur":common_subtotals,
            "all_baskets_complete":complete,
            "lowest_hypothetical_bases":([b for b in result if result[b]["hypothetical_full_basket_eur"]==
                min(x["hypothetical_full_basket_eur"] for x in result.values())] if complete and len(result)>1 else []),
            "official_plan_modified":False,"applied_to_official_budget":False,
            "budget_margin_brl":None}


def relevant_products(products, bases, destinations):
    """Curated geographic relevance only; not a coverage or fare calculator."""
    bases=set(bases); destinations=set(destinations)
    alsace={"mulhouse","colmar","strasbourg","obernai","riquewihr","haut_koenigsbourg","basel","kehl"}
    grand_est=alsace|{"metz","nancy","reims","luxembourg","paris"}
    swiss={"basel","interlaken","bern","lucerne","zurich","wengen","lauterbrunnen"}
    def relevant(p):
        k=p["id"]
        if k=="fluo_group_weekend": return bool(bases&grand_est and destinations&grand_est)
        if k.startswith("alsa_"): return bool(bases&alsace and destinations&alsace)
        if k.startswith("dual_"): return bool(("mulhouse" in bases and "freiburg" in destinations) or
                                             ("freiburg" in bases and "mulhouse" in destinations))
        if k=="sbb_saver_day_no_card": return bool((bases|destinations)&swiss)
        if k in ("lorraine_luxembourg","saar_lor_lux","db_luxemburg_spezial","db_rheinland_pfalz_two","sncb_luxembourg_weekend"):
            return bool((bases|destinations)&{"luxembourg","metz","nancy","trier","saarbrucken","arlon"})
        return False
    return [{**deepcopy(p),"potentially_relevant":relevant(p)}
            for p in sorted(products,key=lambda p:(not relevant(p),p["id"]))]


def planning_references(row,basket):
    """Offer-level hypotheses, never auto-selected minimum or booked expense."""
    nights=basket["nights"]
    options=[]
    from housing_finance_model import (listing_key, monthly_stay_amount, monthly_finance_rows,
                                       missing_supplement_fields, evidence_token, rec06_monthly_caveats)
    window=[basket.get("checkin"),basket.get("checkout")]
    seen=set()
    for x in row["housing"]["rec06_listings"]:
        # A more precise REC06 record supersedes its older alias even when
        # its terms rule it out for the current stay.
        seen.add(listing_key(x["source_url"]))
        terms=x.get("housing_monthly_terms")
        if terms is not None and not terms["applicable"]:
            continue
        monthly=terms["monthly"] if terms is not None else x["short_stay_monthly_reference_eur"]
        if monthly is None:
            if x["short_stay_surcharge_eur_month"] is not None:
                continue  # unresolved short-stay applicability
            monthly=x["monthly_eur_incl_charges"]
        context=rec06_monthly_caveats(x,row["housing"].get("monthly_references",[]))
        options.append({"name":x["name"],"monthly_eur":monthly,
                        "amount_eur":round(monthly_stay_amount(monthly,nights),2),"source_url":x["source_url"],
                        "finance_id":"historical_rec06:"+str(listing_key(x["source_url"])),"finance_window":window,
                        "basis":"planning_estimate","size_m2":x["size_m2"],"bedrooms":x["bedrooms"],
                        "cleaning_eur":x["cleaning_eur"],"deposit_eur":x["deposit_eur"],
                        "limitations":"Pró-rata de 30 noites; verificar contrato, contas, taxas e 2027." +
                            (" " + " ".join(context["caveats"]) if context else ""),
                        **({"rec06_caveats":context["caveats"]} if context else {})})
    for option in monthly_finance_rows(row["housing"].get("monthly_references", []), basket, seen):
        # REC08/UX44's existing explicit hypothesis contract is EUR-only.
        # FIN02 retains original currencies; no implicit FX assumption here.
        if option["currency"] != "EUR":
            continue
        x = option["monthly_reference"]
        options.append({"name":option["name"], "monthly_eur":option["amount"],
                        "amount_eur":round(monthly_stay_amount(option["amount"], nights),2),
                        "source_url":option["source_url"], "finance_id":option["id"],
                        "finance_window":window, "basis":"planning_estimate",
                        "size_m2":x["size_m2"], "bedrooms":x["bedrooms"],
                        "cleaning_eur":option["components"]["cleaning_fee"],
                        "deposit_eur":option["deposit"], "requires_confirmation":True,
                        "monthly_data47b":True, "price_unit":option["unit"],
                        "checked_at":option["checked_at"],
                        "utilities_included":list(option["utilities_included"]),
                        "utilities_excluded":list(option["utilities_excluded"]),
                        "utilities_fully_included":"utilities_total" not in missing_supplement_fields(option),
                        "reference_token":evidence_token(option, basket, row.get("base_id")),
                        "limitations":" ".join(option["limitations"])})
    for x in row["housing"]["historical_offers"]:
        source=x.get("listing_url") or x.get("catalogue_url")
        if (not source or (x.get("listing_url") and listing_key(source) in seen)
                or x.get("two_adults_confirmed") is False):
            continue
        if x.get("listing_url"):
            seen.add(listing_key(source))
        options.append({"name":x["observed_title_or_address"],"monthly_eur":x["monthly_eur"],
                        "amount_eur":round(monthly_stay_amount(x["monthly_eur"],nights),2),"source_url":source,
                        "finance_id":"historical_expanded:"+str(row.get("base_id") or "")+":"+str(x["listing_ref"]),
                        "finance_window":window, "requires_confirmation":True,
                        "basis":"planning_estimate","size_m2":x.get("size_m2"),"bedrooms":None,
                        "cleaning_eur":None,"deposit_eur":None,
                        "limitations":"Amostra histórica; pró-rata de 30 noites, taxas e contas pendentes."})
    from housing_assisted_model import stable_id, market_amount_brl
    for x in row["housing"].get("assisted_market",{}).get("priced",[]):
        options.append({"name":x["name"]+" · Airbnb","monthly_eur":x["monthly_eur"],
                        "amount_eur":round(x["total_eur"]*nights/x["nights"],2),
                        "source_url":x["source_url"],"basis":"planning_estimate",
                        "size_m2":x.get("size_m2"),"bedrooms":x.get("bedrooms"),"cleaning_eur":None,
                        "deposit_eur":round(market_amount_brl(x["refundable_deposit"],x["currency"])/REFERENCE_EUR_BRL,2) if x["refundable_deposit"] is not None else None,
                        "market_observation":True,"observation_id":stable_id(x),
                        "market_window":[x["checkin"],x["checkout"]],
                        "finance_id":"assisted:"+stable_id(x),"finance_window":window,
                        "limitations":f'Airbnb: {x["checkin"]} a {x["checkout"]}, consulta {x["checked_at"]}; '
                        'total com taxas já incluídas; proporção por noite, sazonalidade e descontos podem variar. Não é cotação da viagem.'})
    return options


def accepted_estimate(amount, source_url, assumption):
    """Source and explicit assumption accompany a user-adopted estimate."""
    return {"amount":amount,"basis":"planning_estimate","source_url":source_url,"assumption":assumption}


def planning_entries(projection, choices, common_grocery=None):
    """Compose the existing UX44 inputs, preserving unknowns and provenance.

    Common grocery is only adopted by an explicit user choice. Per-city
    entries override it, including explicit zero or intentional unknown.
    """
    return {base:{**({"groceries":deepcopy(common_grocery)} if common_grocery is not None else {}),
                  **deepcopy(choices.get(base,{}))} for base in projection["base_ids"]}


def economic_context(projection, plan_id, identity, scope=None):
    """Same research context across comparison and simulation, not selection."""
    from hashlib import sha256
    import json
    return sha256(json.dumps({"basket":projection["basket"],"plan_id":plan_id,
                             "identity":identity,"scope":scope},sort_keys=True).encode()).hexdigest()[:20]


# DATA47E: exploratory comparisons, separate from adopted REC08 hypotheses.
STAY_SCENARIOS = {"economy": ("Econômico", 4), "balanced": ("Intermediário", 8),
                  "comfortable": ("Confortável", 12)}


def scenario_housing_options(projection):
    """FIN02-qualified EUR monthly identities with REC08 price precedence.

    The newer monthly record qualifies the identity/window; REC06 can be
    the authoritative estimate for its short-stay tariff. Never reintroduce
    an alias that REC08 suppressed, or use preliminary/expanded offers.
    A sample range is not a market average. No automatic selection.
    """
    from housing_finance_model import listing_key, monthly_finance_rows, rec06_monthly_caveats
    result={}
    basket=projection["basket"]
    for base,row in projection["cities"].items():
        housing=row["housing"]
        eligible={listing_key(r["source_url"]):r for r in
                  monthly_finance_rows(housing.get("monthly_references",[]),basket,set())
                  if r["currency"]=="EUR"}
        options=[]
        for option in planning_references(row,basket):
            if option.get("monthly_data47b"):
                options.append({**option,"scenario_price_basis":"monthly_reference"})
            elif option["finance_id"].startswith("historical_rec06:"):
                identity=listing_key(option["source_url"])
                if identity not in eligible:
                    continue
                # Preserve REC08/FIN02 precedence and its conservative
                # treatment of fees/utilities, not the indexed base price.
                source=next((x for x in housing["rec06_listings"]
                             if listing_key(x["source_url"])==identity),None)
                if (source is None or (source.get("advertised_capacity") or 0)<2
                        or not (source.get("housing_monthly_terms") or {}).get("applicable")):
                    continue
                context=rec06_monthly_caveats(source,housing.get("monthly_references",[]))
                options.append({**option,"scenario_price_basis":"rec06_precedence",
                    "checked_at":source["checked_at"],
                    "identity_source_url":eligible[identity]["source_url"],
                    "utilities_included":context.get("utilities_included",list(source.get("utilities_included",[]))),
                    "utilities_excluded":context.get("utilities_excluded",list(source.get("utilities_excluded",[]))),
                    **({"utilities_fully_included":False} if context else {}),
                    "limitations":option["limitations"]+
                        " Referência histórica detalhada prevalece sobre anúncio da mesma unidade; "
                        "sobretaxa de curta duração considerada quando aplicável."})
        result[base]=options
    return result


def scenario_dining_references(projection):
    """Reviewed aggregate only. Never average unrelated restaurant menus."""
    from city_research_round2 import dining_aggregate_usable
    result={}
    for base,row in projection["cities"].items():
        ref=row.get("dining_reference")
        result[base]=(deepcopy(ref) if dining_aggregate_usable(ref)
                      and ref.get("review_status")=="supported"
                      and ref.get("amount_eur_two") is not None
                      and ref.get("source_url") else None)
    return result


def scenario_urban_reference(row,basket):
    """Use REC08 periods; extend preview only where civil month is explicit."""
    urban=row.get("urban")
    if not urban:
        return None
    if urban.get("hypothetical_couple_eur") is not None:
        return deepcopy(urban)
    # The retained standard references explicitly state civil months.
    # FIN06C1: Metz was rechecked at the operator on 2026-12-08.
    # Lille remains pending because the billing period is not established.
    if (row.get("base_id") in ("nancy","mulhouse","strasbourg","metz")
            and urban.get("kind")=="monthly_pass"
            and "Mês civil" in urban.get("eligibility","")
            and urban.get("amount_eur") is not None):
        periods=basket["calendar_months"]
        return {**urban,"hypothetical_couple_eur":round(urban["amount_eur"]*2*periods,2),
                "hypothetical_periods":periods}
    return None


MANUAL_UTILITY_SCOPES = {
    "unknown": "Inclusão de contas desconhecida",
    "included": "Água, luz, aquecimento e internet incluídos",
    "excluded": "Água, luz, aquecimento e internet à parte",
}


def compare_stay_scenarios(projection, *, housing_ids=None, housing_monthly=None,
                           dinner_eur=None, use_groceries=True, use_urban=True,
                           extra_entries=None, use_local_dining=False,
                           dinner_frequencies=None, housing_utility_scopes=None,
                           groceries_eur=None, researched_groceries=False):
    """Qualify housing against the current projection for every public call."""
    return _compare_stay_scenarios(projection,scenario_housing_options(projection),
        housing_ids=housing_ids,housing_monthly=housing_monthly,dinner_eur=dinner_eur,
        use_groceries=use_groceries,use_urban=use_urban,extra_entries=extra_entries,
        use_local_dining=use_local_dining,dinner_frequencies=dinner_frequencies,
        housing_utility_scopes=housing_utility_scopes,groceries_eur=groceries_eur, researched_groceries=researched_groceries)


def _compare_stay_scenarios(projection, options, *, housing_ids=None, housing_monthly=None,
                            dinner_eur=None, use_groceries=True, use_urban=True,
                            extra_entries=None, use_local_dining=False,
                            dinner_frequencies=None, housing_utility_scopes=None,
                            groceries_eur=None, researched_groceries=False):
    """Same quantities/window across cities; reuse REC08/UX44 arithmetic.

    Dinner price is an explicit common manual assumption, not city evidence.
    Missing categories remain null. No writes or adoption into session state.
    """
    from ux44_finance_comparison_model import _money
    from decimal import ROUND_HALF_UP
    from housing_finance_model import monthly_stay_amount
    housing_ids=housing_ids or {}
    housing_monthly=housing_monthly or {}
    extra_entries=extra_entries or {}
    housing_utility_scopes=housing_utility_scopes or {}
    if any(set(values)-set(projection["base_ids"]) for values in
           (housing_ids,housing_monthly,extra_entries,housing_utility_scopes)):
        raise ValueError("Cidade fora do escopo")
    if set(housing_ids)&set(housing_monthly):
        raise ValueError("Escolha anúncio ou hipótese mensal manual, não ambos")
    if (set(housing_utility_scopes)-set(housing_monthly)
            or any(scope not in MANUAL_UTILITY_SCOPES for scope in housing_utility_scopes.values())):
        raise ValueError("Inclusão de contas exige aluguel manual e declaração válida")
    price=_money(dinner_eur)
    grocery_override=_money(groceries_eur) if use_groceries else None
    if type(researched_groceries) is not bool or (researched_groceries and (not use_groceries or grocery_override is not None)):
        raise ValueError("Escolha uma única referência de supermercado")
    grocery_research = None
    if researched_groceries:
        from city_market import routine_grocery_reference, routine_grocery_period_amount
        try:
            grocery_research = routine_grocery_reference()
            grocery_research["amount"] = routine_grocery_period_amount(projection["basket"]["nights"])
        except (OSError, KeyError, TypeError, ValueError) as exc:
            raise ValueError("Cesta pesquisada indisponível; selecione outra premissa") from exc
    local=scenario_dining_references(projection)
    local_active=bool(use_local_dining and all(local.values()))
    frequencies=({key:frequency for key,(_,frequency) in STAY_SCENARIOS.items()}
                 if dinner_frequencies is None else dinner_frequencies)
    if (set(frequencies)!=set(STAY_SCENARIOS)
            or any(type(n) is not int or not 0<=n<=30 for n in frequencies.values())
            or [frequencies[k] for k in STAY_SCENARIOS]!=sorted(frequencies.values())):
        raise ValueError("Frequências de jantar inválidas: use 0 a 30 em ordem crescente")
    results={}
    nights=projection["basket"]["nights"]
    for key,(label,_) in STAY_SCENARIOS.items():
        frequency=frequencies[key]
        count=int((Decimal(nights)*frequency/30).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
        entries={}
        for base in projection["base_ids"]:
            row=projection["cities"][base]
            fields={}
            pick=housing_ids.get(base)
            if pick is not None:
                chosen=next((o for o in options[base] if o["finance_id"]==pick),None)
                if chosen is None:
                    raise ValueError("Referência de moradia não compatível com o escopo atual")
                fields["housing"]=accepted_estimate(chosen["amount_eur"],chosen["source_url"],
                    chosen["limitations"])
                fields["housing"]["housing_origin"]={"utility_scope":{
                    "included":sorted(chosen.get("utilities_included",[])),
                    "excluded":sorted(chosen.get("utilities_excluded",[]))},
                    "utilities_fully_included":chosen.get("utilities_fully_included") is True}
                # No assumption that cleaning is additional or already included.
                # Zero utilities only when FIN02 explicitly establishes inclusion.
                if chosen.get("utilities_fully_included") is True:
                    fields["utilities_internet"]=accepted_estimate(0,chosen["source_url"],
                        "Contas integralmente incluídas na referência selecionada")
                if chosen["deposit_eur"] is not None:
                    fields["deposit"]=chosen["deposit_eur"]
            elif base in housing_monthly:
                monthly=_money(housing_monthly[base])
                if monthly is not None:
                    scope=housing_utility_scopes.get(base,"unknown")
                    utilities=["electricity","heating","internet","water"]
                    fields["housing"]={"basis":"manual_hypothesis",
                        "amount":round(monthly_stay_amount(float(monthly),nights),2),
                        "assumption":"Aluguel mensal manual do casal; pró-rata de 30 noites. "+MANUAL_UTILITY_SCOPES[scope],
                        "housing_origin":{"utility_scope":{
                            "included":utilities if scope=="included" else [],
                            "excluded":utilities if scope=="excluded" else []},
                            "utilities_fully_included":scope=="included",
                            "manual_utility_scope":scope}}
                    if scope=="included":
                        fields["utilities_internet"]={"basis":"manual_hypothesis","amount":0,
                            "assumption":"Contas integralmente incluídas conforme declaração manual"}
            if use_groceries:
                if grocery_research is not None:
                    fields["groceries"]=accepted_estimate(grocery_research["amount"], grocery_research["source_url"],
                        "Cesta ilustrativa FIN06C1, dois adultos, proporcional às noites; não preço local nem compra inicial; restaurantes adicionais.")
                elif grocery_override is not None:
                    fields["groceries"]={"basis":"manual_hypothesis","amount":float(grocery_override),
                        "assumption":"Cesta comum manual do casal para o período inteiro; restaurantes adicionais"}
                else:
                    g=row["groceries_hypothesis"]
                    fields["groceries"]=accepted_estimate(g["amount_eur"],g["source_url"],
                        "Cesta histórica comum para dois, proporcional às noites; não preço local")
            urban=scenario_urban_reference(row,projection["basket"])
            if use_urban and urban:
                fields["urban_transport"]=accepted_estimate(urban["hypothetical_couple_eur"],
                    urban["source_url"],"Dois passes conforme períodos documentais; elegibilidade a verificar")
            if local_active:
                ref=local[base]
                fields["dining"]=accepted_estimate(round(ref["amount_eur_two"]*count,2),
                    ref["source_url"],f"{count} jantares para dois; referência local revisada, não cotação")
            elif price is not None:
                fields["dining"]={"basis":"manual_hypothesis","amount":round(float(price*count),2),
                                  "assumption":f"{count} jantares do casal; preço comum hipotético"}
            # Manual supplements are full-stay amounts. Prevent contradictory
            # replacement of scenario-defined housing/food quantities.
            supplied=extra_entries.get(base,{})
            if set(supplied)-{"fees","utilities_internet","outings","urban_transport"}:
                raise ValueError("Complemento fora das rubricas permitidas")
            if "urban_transport" in fields and "urban_transport" in supplied:
                raise ValueError("Desative os passes documentados antes de informar transporte urbano manual")
            if "utilities_internet" in fields and "utilities_internet" in supplied:
                manual=supplied["utilities_internet"]
                if manual is None or _money(manual.get("amount"))!=0:
                    raise ValueError("Contas já incluídas na referência de moradia")
                supplied={k:v for k,v in supplied.items() if k!="utilities_internet"}
            fields.update(deepcopy(supplied))
            entries[base]=fields
        comparison=compare_explicit_hypotheses(projection,entries)
        # Comparison is not a recommendation even if a full hypothetical
        # basket is supplied; differences only for identical categories.
        results[key]={"label":label,"dinners":count,"dinners_per_30_nights":frequency,
                      "comparison":comparison}
    sensitivity=housing_sample_sensitivity(options)
    return {"scenarios":results,"housing_options":options,"housing_sensitivity":sensitivity,
            "basket":deepcopy(projection["basket"]),
            "dining_mode":"local_reviewed" if local_active else "common_hypothesis",
            "local_dining_missing":[base for base,ref in local.items() if ref is None],
            "official_plan_modified":False,"applied_to_official_budget":False}


def housing_sample_sensitivity(options):
    """Qualified sample spread, independent of editable financial assumptions."""
    # Sample spread, not market distribution. No implicit selection,
    # minimum adoption, or extrapolation to full living cost.
    sensitivity={}
    for base,items in options.items():
        monthly=[o["monthly_eur"] for o in items]
        amounts=[o["amount_eur"] for o in items]
        sensitivity[base]={"count":len(items),"monthly_range_eur":_range(monthly),
            "stay_range_eur":_range(amounts),
            "sample_spread_eur":round(max(amounts)-min(amounts),2) if len(amounts)>1 else None}
    return sensitivity


def _scenario_shared_scope(cities):
    """Same guard for the group and each pair; no independent price calculator."""
    from ux44_finance_comparison_model import differences
    shared_items=differences({"cities":cities})
    categories=[x["category"] for x in shared_items]
    origins=[(c["input_provenance"].get("housing") or {}).get("housing_origin",{})
             for c in cities.values()]
    scopes=[(origin.get("utility_scope"),origin.get("utilities_fully_included"))
            for origin in origins]
    uncertain=any(origin.get("manual_utility_scope")=="unknown" for origin in origins)
    different=any(scope!=scopes[0] for scope in scopes[1:])
    excluded=[]
    if "housing" in categories and "utilities_internet" not in categories and (different or uncertain):
        excluded.append("housing")
    if "utilities_internet" in categories and "housing" not in categories and (different or uncertain):
        excluded.append("utilities_internet")
    shared_items=[x for x in shared_items if x["category"] not in excluded]
    categories=[x["category"] for x in shared_items]
    subtotals={base:round(sum(x["amounts_eur"][base] for x in shared_items),2)
               for base in cities} if shared_items else {}
    return categories,subtotals,excluded


def stay_scenario_summary(report, style):
    """Group comparison plus independent pair intersections, never a ranking."""
    from itertools import combinations
    from ux44_finance_comparison_model import CATEGORIES
    current=report["scenarios"][style]
    comp=current["comparison"]
    categories,shared,excluded=_scenario_shared_scope(comp["cities"])
    rows={}
    for base,city in comp["cities"].items():
        rows[base]={"shared_eur":shared.get(base),
                    "housing_eur":(city["categories"]["housing"] or {}).get("amount_eur"),
                    "missing_categories":list(city["missing_categories"]),
                    "urban_eur":(city["categories"]["urban_transport"] or {}).get("amount_eur"),
                    "deposit_eur":city["deposit_cash_hold_eur"],
                    "full_hypothetical_eur":city["hypothetical_full_basket_eur"]}
    pairs=[]
    for a,b in combinations(rows,2):
        pair_categories,pair_shared,pair_excluded=_scenario_shared_scope(
            {base:comp["cities"][base] for base in (a,b)})
        if not pair_shared:
            continue
        delta=round(pair_shared[a]-pair_shared[b],2)
        pairs.append({"base_ids":[a,b],"difference_eur":delta,
            "difference_brl":round(delta*REFERENCE_EUR_BRL,2),
            "shared_categories":pair_categories,"shared_subtotals_eur":pair_shared,
            "excluded_non_equivalent":pair_excluded,
            "omitted_categories":[k for k in CATEGORIES if k not in pair_categories],
            "unmodeled_difference_can_reverse":set(pair_categories)!=set(CATEGORIES)})
    return {"label":current["label"],"dinners":current["dinners"],
            "rows":rows,"pairs":pairs,"shared_categories":categories,
            "all_baskets_complete":comp["all_baskets_complete"],
            "excluded_non_equivalent":excluded,
            "dining_mode":report.get("dining_mode","common_hypothesis"),
            "housing_sensitivity":deepcopy(report["housing_sensitivity"]),
            "official_plan_modified":False}
