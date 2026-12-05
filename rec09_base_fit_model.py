"""Compose REC07/08 evidence. No score, new calculator, or official-plan authority."""
from copy import deepcopy
from itertools import combinations

from base_recommendation_model import comparison_examples
from destination_identity import outing_destination_id
from rec05_priority_research_model import prioritize_research
from rec08_economic_comparison_model import planning_references


def _interval_relation(a,b):
    if a is None or b is None:
        return "unknown"
    if a[1]<b[0]:
        return "lower"
    if b[1]<a[0]:
        return "higher"
    if a[0]==a[1]==b[0]==b[1]:
        return "tie"
    return "overlap"


def stay_work_evidence(row, coworking):
    h=row["housing"]
    observations=h["same_window_observations"]
    # Facts at property level, not city-wide connectivity claims.
    declared=[x["listing_id"] for x in observations if all(
        x["amenities"].get(k) is True for k in ("internet_verified","work_space_verified","kitchen_verified"))]
    listings=[{"name":x["name"],"size_m2":x["size_m2"],"bedrooms":x["bedrooms"],
               "advertised_internet":x["advertised_internet"],"internet_speed_mbps":x["internet_speed_mbps"],
               "internet_verified":x["internet_verified"],"remote_work_note":x["remote_work_note"],
               "source_url":x["source_url"],"checked_at":x["checked_at"]}
              for x in h["rec06_listings"]]
    candidates=[{"name":x["name"],"amenities":x["amenities"],
                 "advertised_internet":x["advertised_internet"],"source_url":x["source_url"],
                 "checked_at":x["checked_at"]} for x in h["documentary_candidates"]]
    return {"declared_work_ready_listing_ids":declared,"listing_references":listings,
            "documentary_candidates":candidates,"coworking":deepcopy(coworking),
            "assisted_market":deepcopy(h.get("assisted_market")),
            # No provider-verified exact-window accommodation or measured
            # two-person working setup is supplied by REC08's current contract.
            "two_person_remote_work_verified":False,"stay_comparable":False}


def compose_base_decision(recommendation,economics,round2,*,hypotheses=None,readiness=None,capabilities=None,local_context=None):
    bases=economics["base_ids"]
    ids=set(economics["basket"]["destination_ids"])
    dest={outing_destination_id(d["id"]):d for d in recommendation["destinations"]}
    candidates={c["base_id"]:c for c in recommendation["candidates"]}
    if (set(dest)!=ids or not 2<=len(bases)<=5 or len(set(bases))!=len(bases)
            or not set(bases)<=set(candidates) or set(economics["cities"])!=set(bases)):
        raise ValueError("Escopos logístico e econômico diferentes")
    if hypotheses is not None and set(hypotheses["cities"])!=set(bases):
        raise ValueError("Hipóteses de outra seleção")
    costs={c["id"]:c for c in round2["cities"]}
    rows={}
    for base in bases:
        c=candidates[base]; v=c["logistics"]; e=economics["cities"][base]
        if set(map(outing_destination_id,c["evidence"]))!=ids:
            raise ValueError("Matriz de destinos diferente")
        peers=[p for p in v["pairs"] if p["peer_id"] in bases]
        examples=comparison_examples(peers,bases)
        stay=stay_work_evidence(e,costs.get(base,{}).get("coworking"))
        stay["local_context"]=deepcopy((local_context or {}).get(base,{}))
        hyp=hypotheses["cities"][base] if hypotheses else None
        # Display the existing individual housing references, not a market
        # interval or a recommendation to adopt the lowest historical price.
        references=planning_references(e,economics["basket"]) if "historical_offers" in e["housing"] else []
        rows[base]={"name":e["name"],"logistics":{"bands":deepcopy(v["bands"]),
                "must_visit_pending":deepcopy(v["must_visit_pending"]),
                "must_visit_local":deepcopy(v["must_visit_local"]),
                "must_visit_nonrail":deepcopy(v["must_visit_nonrail"]),
                "examples":[deepcopy(p) for peer in examples for p in peers if p["peer_id"]==peer],
                "uncomparable_peer_ids":[p for p in v["uncomparable_peer_ids"] if p in bases]},
                "economics":{"documented_total_brl":deepcopy(e["complete_cost_range_brl"]),
                             "documented_subtotal_brl":deepcopy(e["documented_subtotal_range_brl"]),
                             "missing_components":list(e["missing_components"]),
                             "hypothetical_full_basket_eur":hyp["hypothetical_full_basket_eur"] if hyp else None,
                             "hypothetical_subtotal_eur":hyp["known_subtotal_eur"] if hyp else None,
                             "hypothetical_missing_categories":list(hyp["missing_categories"]) if hyp else [],
                             "hypotheses_active":hyp is not None,
                             "housing_references":[{"name":x["name"],"monthly_eur":x["monthly_eur"],
                                "size_m2":x["size_m2"],"source_url":x["source_url"]} for x in references if not x.get("market_observation")],
                             "budget_margin_brl":None},
                "stay":stay}
    economic_pairs={frozenset(p["base_ids"]):p for p in economics["pairs"]}
    pairs=[]
    for a,b in combinations(bases,2):
        p=next((p for p in candidates[a]["logistics"]["pairs"] if p["peer_id"]==b),None)
        economic=economic_pairs.get(frozenset((a,b)))
        ra,rb=rows[a],rows[b]
        ea,eb=ra["economics"],rb["economics"]
        # Complete monetary baskets are only comparable when all components
        # and accommodations are equivalent, not merely both non-null.
        documented_relation="unknown"
        if economic and not ea["missing_components"] and not eb["missing_components"]:
            from rec08_economic_comparison_model import COMPONENTS
            if set(economic["shared_components"])==set(COMPONENTS):
                documented_relation=_interval_relation(ea["documented_total_brl"],eb["documented_total_brl"])
        ha,hb=ea["hypothetical_full_basket_eur"],eb["hypothetical_full_basket_eur"]
        hypothetical_relation=_interval_relation([ha,ha] if ha is not None else None,
                                                 [hb,hb] if hb is not None else None)
        # A trade-off is descriptive and local to the exact pair: never a
        # combined winner or proof of actual full-journey convenience.
        relation=hypothetical_relation if hypothetical_relation!="unknown" else documented_relation
        opposing=bool(p and ((p["outcome"]=="win" and relation=="higher") or
                             (p["outcome"]=="loss" and relation=="lower")))
        # REC08 has already calculated the equivalent-category subtotals.
        # Preserve that denominator; partial values are never full costs.
        shared=hypotheses.get("shared_categories",[]) if hypotheses else []
        partial_differences=[{"category":x["category"],"a_eur":x["amounts_eur"][a],
                              "b_eur":x["amounts_eur"][b]}
                             for x in shared]
        pairs.append({"base_ids":[a,b],"logistics":deepcopy(p),"economic":deepcopy(economic),
                      "hypothetical_shared_categories":partial_differences,
                      "documented_relation":documented_relation,"hypothetical_relation":hypothetical_relation,
                      "hypothetical_difference_eur":round(ha-hb,2) if ha is not None and hb is not None else None,
                      "tradeoff":opposing,"tradeoff_basis":"hypothetical" if hypothetical_relation!="unknown" else "documentary",
                      "balanced_advantage":None,"reason":"Retorno, estadia equivalente e trabalho remoto não confirmados"})
    # Reuse REC05's ordering and take one relevant item per dimension/base,
    # rather than presenting a long queue dominated by one city.
    queue={"state":"unavailable","tasks":[],"total_count":0}
    queue=prioritize_research(recommendation,base_ids=list(bases),readiness=readiness,capabilities=capabilities)
    tasks=[]
    for base in bases:
        candidates_tasks=[t for t in queue["tasks"] if t["base_id"]==base]
        route=next((t for t in candidates_tasks if t["evidence_type"] in
                    ("outbound_minimum","source_crosscheck","modality_review","weekend_return","urban_access","last_mile","fare_2027")),None)
        house=next((t for t in candidates_tasks if t["evidence_type"]=="housing_quote"),None)
        remote=next((t for t in candidates_tasks if t["evidence_type"]=="housing_internet"),None)
        tasks.extend(t for t in (route,house,remote) if t is not None)
    # Directed, scoped advantages are not dominance or a global recommendation.
    for base,row in rows.items():
        advantages=[]
        for pair in pairs:
            a,b=pair["base_ids"]
            if base not in (a,b):
                continue
            peer=b if base==a else a
            route=pair["logistics"]
            if route and route["outcome"]==("win" if base==a else "loss"):
                advantages.append({"dimension":"logistics","peer_id":peer,
                    "difference_min":abs(route["difference_min"]),
                    "destination_ids":list(route["destination_ids"]),
                    "must_visit_omitted":list(route["must_visit_omitted"])})
            for dimension in ("documented","hypothetical"):
                if pair[dimension+"_relation"]==("lower" if base==a else "higher"):
                    advantages.append({"dimension":dimension,"peer_id":peer})
        row["dimension_advantages"]=advantages
        row["alternative_with_pending_evidence"]=bool(advantages)
    return {"partial_conclusion_available":any(r["dimension_advantages"] for r in rows.values()),
            "base_ids":list(bases),"destination_ids":list(economics["basket"]["destination_ids"]),
            "basket":deepcopy(economics["basket"]),"cities":rows,"pairs":pairs,
            "research_tasks":deepcopy(tasks),"research_task_count":queue["total_count"],
            "decision_state":"inconclusive","recommended_base":None,"global_ranking":False,
            "official_plan_modified":False,"applied_to_official_budget":False}
