"""FIN08: read-only rent/transport tradeoff on the REC08 comparison basket.

A rent gap is a break-even threshold, not a savings claim. LOG01D supplies
historical directional ranges; no fare or route is inferred here.
"""
from decimal import Decimal, ROUND_HALF_UP

from housing_finance_model import planning_housing_reference
from log01d_fare_planning_model import project_fare_planning
from money_units import amount


def _cents(value):
    return Decimal(str(value)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)


def _rent_context(base,window,rows,evidence,eur_fx,chf_fx):
    selected=planning_housing_reference(base,window,rows,evidence,eur_fx=eur_fx,chf_fx=chf_fx)
    if selected is None:
        return None
    if selected["kind"]=="seasonal":
        row=selected["row"]
        return {"amount_eur":_cents(row["rent_eur"]),"basis":"Tarifa sazonal individual; condições pendentes",
                "count":1,"sources":[row["source_url"]],"limitations":row["reason"],
                "utilities_scope":"Não confirmado","bedrooms":None}
    group=selected["group"]
    return {"amount_eur":_cents(group["central_eur"]),
            "basis":"Mediana documental" if group["count"]>1 else "Referência individual",
            "count":group["count"],"sources":[s["source_url"] for s in group["samples"]],
            "limitations":"Períodos inteiros ou 30 noites conforme modalidade; taxas, casal e 2027 a confirmar.",
            "utilities_scope":", ".join(group["utilities_included"]),"bedrooms":group["bedrooms"]}


def compare_rent_transport(projection,rows,evidence,*,eur_fx,chf_fx):
    """Compare one common set of visits per pair, without adopting prices."""
    fx=amount(eur_fx,strictly_positive=True)
    amount(chf_fx,strictly_positive=True)
    window=projection["basket"]
    fares=project_fare_planning(projection)
    cities={}
    for base in projection["base_ids"]:
        rent=_rent_context(base,window,rows,evidence,eur_fx,chf_fx)
        if rent is not None:
            rent["amount_brl"]=_cents(rent["amount_eur"]*fx)
        visits=fares["cities"][base]["visits"]
        cities[base]={"rent":rent,"paired_destinations":list(fares["cities"][base]["paired_destination_ids"]),
                      "pending_destinations":list(fares["cities"][base]["pending_destination_ids"]),
                      "visits":visits}
    pairs=[]
    for p in fares["pairs"]:
        a,b=p["base_ids"]
        ar,br=cities[a]["rent"],cities[b]["rent"]
        comparable_rent=(ar is not None and br is not None)
        gap=_cents(ar["amount_brl"]-br["amount_brl"]) if comparable_rent else None
        transport=p["difference_range_eur"]
        transport_brl=tuple(_cents(Decimal(str(x))*fx) for x in transport) if transport is not None else None
        # Signed A minus B. Combine only when both rents and a common
        # transport scope exist; never fill missing visits with zero.
        partial=(tuple(_cents(gap+x) for x in transport_brl)
                 if gap is not None and transport_brl is not None else None)
        cheaper=(a if gap<0 else b if gap>0 else None) if gap is not None else None
        pairs.append({"base_ids":[a,b],"rent_difference_brl":gap,"lower_rent_base":cheaper,
                      "break_even_extra_transport_brl":abs(gap) if cheaper else None,
                      "shared_destination_ids":list(p["destination_ids"]),
                      "omitted_destination_ids":list(p["omitted_destination_ids"]),
                      "common_transport_difference_brl":transport_brl,
                      "partial_difference_brl":partial,
                      "all_destinations_paired":not p["omitted_destination_ids"] and bool(p["destination_ids"]),
                      "rent_scope_equivalent":False,"net_savings_brl":None,"winner":None})
    return {"cities":cities,"pairs":pairs,"destination_ids":list(window["destination_ids"]),
            "nights":window["nights"],"eur_fx":float(fx),"valid_for_2027":False,
            "official_plan_modified":False,"applied_to_official_budget":False}


def load_rent_transport_comparison(projection):
    """Adapter to existing FIN02 and DATA26A, without private hypotheses."""
    from base_research_expanded_model import load_research
    from data26a_housing_evidence_model import project_housing_evidence
    from housing_finance_model import housing_finance_options
    from rec06_base_research_model import load_rec06
    research=load_research(include_candidates=True)
    evidence=project_housing_evidence(research=research)
    rows=housing_finance_options(projection["basket"],research,evidence,load_rec06())
    return compare_rent_transport(projection,rows,evidence,eur_fx=projection["fx"]["EUR_BRL"],
                                  chf_fx=projection["fx"]["CHF_BRL"])
