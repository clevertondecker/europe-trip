"""FIN08: read-only rent/transport tradeoff on the REC08 comparison basket.

A rent gap is a break-even threshold, not a savings claim. LOG01D supplies
historical directional ranges; no fare or route is inferred here.
"""
from decimal import Decimal, ROUND_HALF_UP

from log01d_fare_planning_model import project_fare_planning
from money_units import amount


def _cents(value):
    return Decimal(str(value)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)


from stay_financial_projection import housing_planning_summary as _rent_context

def compare_rent_transport(projection,rows,evidence,*,eur_fx,chf_fx):
    """Compare one common set of visits per pair, without adopting prices."""
    fx=amount(eur_fx,strictly_positive=True)
    amount(chf_fx,strictly_positive=True)
    window=projection["basket"]
    fares=project_fare_planning(projection)
    cities={}
    for base in projection["base_ids"]:
        rent=_rent_context(base,window,rows,evidence,eur_fx,chf_fx)
        if rent is not None and "amount_brl" not in rent:
            rent["amount_brl"]=_cents(rent["amount_eur"]*fx)
        visits=fares["cities"][base]["visits"]
        cities[base]={"rent":rent,"paired_destinations":list(fares["cities"][base]["paired_destination_ids"]),
                      "pending_destinations":list(fares["cities"][base]["pending_destination_ids"]),
                      "visits":visits}
    pairs=[]
    for p in fares["pairs"]:
        a,b=p["base_ids"]
        ar,br=cities[a]["rent"],cities[b]["rent"]
        # A monthly display without quantified extras is not comparable to
        # a provisioned stay. Require affirmative coverage from the producer.
        comparable_rent=(ar is not None and br is not None
                         and all(r.get("comparison_scope") in ("provisioned", "documented")
                                 for r in (ar,br)))
        comparison_issue=(None if comparable_rent else
                          "missing_reference" if ar is None or br is None else "incompatible_coverage")
        rent_gap=_cents(ar["amount_brl"]-br["amount_brl"]) if comparable_rent else None
        gap=(_cents(ar["expense_brl"]-br["expense_brl"])
             if comparable_rent and "expense_brl" in ar and "expense_brl" in br else rent_gap)
        transport=p["difference_range_eur"]
        transport_brl=tuple(_cents(Decimal(str(x))*fx) for x in transport) if transport is not None else None
        # Signed A minus B. Combine only when both rents and a common
        # transport scope exist; never fill missing visits with zero.
        partial=(tuple(_cents(gap+x) for x in transport_brl)
                 if gap is not None and transport_brl is not None else None)
        cheaper=(a if gap<0 else b if gap>0 else None) if gap is not None else None
        housing_range=None
        if comparable_rent and ar.get("band_brl") and br.get("band_brl"):
            housing_range=(_cents(ar["band_brl"]["economy"]-br["band_brl"]["conservative"]),
                           _cents(ar["band_brl"]["conservative"]-br["band_brl"]["economy"]))
        partial_range=(tuple(_cents(h+t) for h,t in zip(housing_range,transport_brl))
                       if housing_range is not None and transport_brl is not None else None)
        pairs.append({"base_ids":[a,b],"rent_difference_brl":rent_gap,"housing_difference_brl":gap,"lower_rent_base":cheaper,
                      "break_even_extra_transport_brl":abs(gap) if cheaper else None,
                      "shared_destination_ids":list(p["destination_ids"]),
                      "omitted_destination_ids":list(p["omitted_destination_ids"]),
                      "common_transport_difference_brl":transport_brl,
                      "partial_difference_brl":partial,"housing_difference_range_brl":housing_range,
                      "partial_stress_range_brl":partial_range,
                      "housing_order_can_reverse":housing_range is not None and housing_range[0]<=0<=housing_range[1],
                      "all_destinations_paired":not p["omitted_destination_ids"] and bool(p["destination_ids"]),
                      "housing_comparison_issue":comparison_issue,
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
