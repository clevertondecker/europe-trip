"""Read-only BASE04C financial readiness inventory using canonical FIN02 adapters.

Historical FIN14 triage is not a quote, contract, or market distribution.
Run only against public repository data; no private plan, network or write
to production data, budget, REC04 or TripPlan.
"""
from collections import Counter
from copy import deepcopy
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import argparse
import hashlib
import json
import re

from base04b_research_comparison_model import CANDIDATES, research_catalog
from base_research_expanded_model import load_research
from data26a_housing_evidence_model import PATH as HOUSING_PATH, project_housing_evidence
from housing_finance_model import housing_finance_options, planning_housing_groups, planning_housing_reference
from stay_financial_projection import housing_planning_summary
from rec08_economic_comparison_model import project_economics, load_economic_sources
from fin08_base_tradeoff_model import compare_rent_transport
from rec04_candidate_capabilities import candidate_capabilities
from rec06_base_research_model import load_rec06
from official_budget_model import REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
from trip_plan_model import BASES
from attractions_model import VALID_BASES
from base_scenario_impact import SUPPORTED_ROUTE_BASES
from base04b_candidate_evidence_model import canonical_digest

ROOT=Path(__file__).resolve().parents[1]
TRIAGE=ROOT/"docs/audits/base04c_fin14_housing_triage_2026_12.json"
AUDIT=ROOT/"docs/audits/base04b_public_comparison_2026_12.json"
SOURCE_BLOB="57a0136244e47152b39e0f01c727c1447a368999"
NIGHTS=(29,34,39,44,49)
COMPARATORS=("colmar","selestat","strasbourg","mulhouse","saverne")
CHECKIN=date(2027,9,23)


def window(nights):
    if type(nights) is not int or nights not in NIGHTS:
        raise ValueError("Window not in historical FIN14 scope")
    return {"checkin":CHECKIN.isoformat(),"checkout":(CHECKIN+timedelta(days=nights)).isoformat(),
            "nights":nights,"travelers":2}


def require(ok,message):
    if not ok:
        raise ValueError(message)


def load_triage(path=TRIAGE):
    data=json.loads(path.read_text(encoding="utf-8"))
    require(data["schema_version"]==1 and data["research_only"] is True
            and data["official_plan_supported"] is False and data["qualified_total_count"]==0
            and data["source_git_blob_sha"]==SOURCE_BLOB
            and data["source_path"]=="docs/audits/FIN14_HOUSING_PERIPHERY_RESEARCH.md"
            and data["checkin"]==CHECKIN.isoformat() and data["travelers"]==2
            and data["currency"]=="EUR" and data["unit"]=="displayed_monthly"
            and data["nights"]==list(NIGHTS),"Unexpected triage scope")
    source=(ROOT/data["source_path"]).read_bytes()
    require(hashlib.sha1(b"blob "+str(len(source)).encode()+b"\0"+source).hexdigest()==SOURCE_BLOB,
            "Historical FIN14 source changed; review provenance")
    lines=source.decode("utf-8").splitlines()
    # Exact listing identities are pinned to the source's consolidated table.
    ids={}; expected=set()
    for i,line in enumerate(lines,1):
        if 1105<=i<=1120:
            fields=[x.strip() for x in line.split("|")[1:-1]]
            if not fields:
                continue
            b=next((b for b,name in CANDIDATES.items() if fields[0]==name),None)
            if b:
                for ident,price in re.findall(r"(\d+)=(\d+(?:\.\d+)?)",fields[4]):
                    expected.add((b,ident,Decimal(price),i))
    for r in data["listing_rows"]:
        ident=r["listing_id"]
        require(ident not in ids and ident.isdigit()
                and r["source_url"]=="https://www.airbnb.fr/rooms/"+ident
                and (r["base_id"],ident,Decimal(str(r["amount"])),r["evidence_line"]) in expected,
                "Unmatched or duplicate listing")
        ids[ident]=r
    require(len(ids)==len(expected)==26,"Incomplete listing inventory")
    seen=set()
    for s in data["window_series"]:
        b,ident=s["base_id"],s["listing_id"]
        require(b not in seen and ids[ident]["base_id"]==b and set(s["values"])=={str(n) for n in NIGHTS},
                "Invalid duration series")
        source_fields=[x.strip() for x in lines[s["evidence_line"]-1].split("|")[1:-1]]
        expected_values=[None if v=="—" else Decimal(v) for v in source_fields[1:6]]
        actual=[None if s["values"][str(n)] is None else Decimal(str(s["values"][str(n)])) for n in NIGHTS]
        require(source_fields[0]==CANDIDATES[b] and actual==expected_values
                and s["values"]["29"]==ids[ident]["amount"],"Duration price mismatch")
        seen.add(b)
    require(seen==set(CANDIDATES) and sum(v is not None for s in data["window_series"] for v in s["values"].values())==21,
            "Incomplete duration coverage")
    require(len(data["reconciled_components"])==1,"Unexpected component inventory")
    c=data["reconciled_components"][0]
    require(c=={"listing_id":"50968714","base_id":"chatenois","nights":29,"amount":1339.3,
                "components":{"base":2378,"long_discount":-1070.1,"platform_discount":-40.54,"tax":71.94},
                "evidence_line":40} and "50968714" in lines[39]
            and sum(Decimal(str(v)) for v in c["components"].values())==Decimal(str(c["amount"])),
            "Unreconciled displayed price")
    return data


def scoped_payload(original,triage):
    """Use existing DATA26A contract explicitly; never append to the live file.

    Most historical displays lack the required four components. Retain those
    in the audit, not as fabricated planning_observations.
    """
    # Validate the live catalog first. FIN15B adds research-only candidates to it;
    # this historical FIN14 replay must isolate its frozen triage population.
    project_housing_evidence(original,research=load_research(include_candidates=True))
    result=deepcopy(original)
    current=[r for r in result["candidates"] if r["base_id"] in CANDIDATES]
    require(all(r["quote_total"] is None and r["deposit"] is None and r["availability"] is None
                and all(o["unit"]=="displayed_monthly" for o in r.get("planning_observations",[]))
                for r in current),"Unexpected qualified or incompatible candidate evidence")
    result["candidates"]=[r for r in result["candidates"] if r["base_id"] not in CANDIDATES]
    for r in triage["listing_rows"]:
        ident,b=r["listing_id"],r["base_id"]
        record={"id":b+":airbnb-"+ident,"base_id":b,"name":"Airbnb "+ident,
                "source_url":r["source_url"],"checked_at":triage["source_checked_at"],"status":"preliminary",
                "amenities":"Triagem histórica FIN14: unidade com quarto separado, cozinha/banheiro; atributos anunciados, adequação e identidade física a confirmar. Não é cotação.",
                "advertised_internet":"Internet anunciada no relatório; capacidade para dois postos e qualidade não verificadas.",
                "availability":None,"verified_internet":None,"quote_total":None,"contract_terms":None,
                "cancellation_terms":None,"deposit":None}
        # The only recovered display with a reconciled four-part price.
        if ident=="50968714":
            c=triage["reconciled_components"][0];w=window(c["nights"])
            record["planning_observations"]=[{"checkin":w["checkin"],"checkout":w["checkout"],
                "travelers":2,"currency":"EUR","unit":"displayed_monthly","amount":c["amount"],
                "source_url":r["source_url"]+"?adults=2&check_in="+w["checkin"]+"&check_out="+w["checkout"],
                "components":deepcopy(c["components"]),"private_unit":True,"separate_bedroom":True,
                "private_bathroom":True,"kitchen":True,"internet_advertised":True,"workspace":"unknown"}]
        result["candidates"].append(record)
    return result


def research_reference_coverage():
    """Count published research references only; never estimate expenses.

    Directions and local stores are not interchangeable. A source that lists
    a product without a usable fare cannot create a fare observation.
    """
    from urllib.parse import urlsplit
    paths=("base04c_public_rechecks_round2_2026_12.json",
           "base04c_daily_access_round3_2026_12.json",
           "base04c_meal_airport_round4_2026_12.json",
           "base04c_rail_pass_round6_2026_12.json")
    second,third,fourth,sixth=[json.loads((TRIAGE.parent/p).read_text(encoding="utf-8")) for p in paths]
    for data in (second,third,fourth,sixth):
        require(data["schema_version"]==1 and data["research_only"] is True
                and data["official_plan_modified"] is False,
                "Unexpected research reference admission")
    def source(row):
        u=urlsplit(row["source_url"])
        require(u.scheme=="https" and bool(u.netloc),"Invalid public reference URL")
    def positive(value):
        require(type(value) in (int,float) and Decimal(str(value)).is_finite()
                and value>0,"Invalid published reference amount")
    fares=(second["tariff_reference_rows"]+third["airport_access"]["rail_references"]
           +sixth["tariff_reference_rows"])
    keys=set()
    for row in fares:
        source(row);positive(row["amount_per_person_per_direction"])
        key=row["origin_id"],row["destination_id"],row["product"]
        require(key not in keys and key[0]!=key[1] and row["currency"]=="EUR"
                and row["valid_for_2027"] is False and row["return_verified"] is False
                and row["service_date"] is None,"Duplicate or promoted reference fare")
        keys.add(key)
    baskets=third["groceries"]["observations"]
    stores=set()
    for row in baskets:
        source(row);positive(row["couple_basket_eur"])
        require(row["store_id"] not in stores and row["method"]=="que_choisir_weighted_couple_basket"
                and row["reference_monthly_expenditure_eur"]==355 and row["currency"]=="EUR"
                and row["actual_consumption_confirmed"] is False and row["price_valid_for_2027"] is False,
                "Invalid basket scope")
        stores.add(row["store_id"])
    local=third["groceries"]["local_store_inventory"]
    require({r["base_id"] for r in local}==set(CANDIDATES)
            and len(local)==len(CANDIDATES),"Local store inventory incomplete")
    for r in local:
        source(r);require(r["walking_distance_from_lodging_m"] is None,"Unknown lodging access must stay unknown")
    menus=fourth["menu_observations"]
    menu_keys=set()
    for r in menus:
        source(r);positive(r["min_eur"]);positive(r["max_eur"])
        key=r["base_id"],r["establishment"],r["item"],r["source_kind"]
        require(key not in menu_keys and r["min_eur"]<=r["max_eur"]
                and r["unit"]=="per_person_item" and r["currency"]=="EUR"
                and r["valid_for_2027"] is False,"Invalid or promoted menu reference")
        menu_keys.add(key)
    urban=third["urban_access"]
    require(urban["fluo67"]["carte_fluo_applicable"] is False
            and urban["elsa_line_a"]["sunday_regular_service"] is False
            and "P811" not in urban["elsa_fluo_subscription"]["named_lines"],
            "Unsupported access coverage")
    shuttle=fourth["airport_shuttle_update"];source(shuttle)
    positive(shuttle["single_eur"])
    require(shuttle["valid_for_2027"] is False and shuttle["bag_conditions_verified"] is False,
            "Unexpected airport transfer qualification")
    products={p["id"]:p for p in sixth["products"]}
    require(len(products)==len(sixth["products"])==5,"Duplicate or missing pass reference")
    for p in products.values():
        source(p);require(p["currency"]=="EUR" and p["valid_for_2027"] is False,
                          "Pass reference not qualified for 2027")
    group=products["fluo_group_weekend"];positive(group["group_day_eur"])
    require(group["min_travelers"]==2 and group["max_travelers"]==5
            and set(group["eligible_days"])=={"saturday","sunday","public_holiday"}
            and group["tgv_included"] is False and group["paris_ter_reservation_required"] is True
            and group["paris_free_reservation_limited"] is True,"Unsupported pass coverage")
    scope=sixth["synthetic_scope"]
    require(set(scope["base_ids"])==set(CANDIDATES)|{"colmar","selestat"}
            and scope["travelers"]==2 and scope["route_dates_verified"] is False
            and scope["local_access_included"] is False and scope["official_plan_supported"] is False
            and scope["complete_basket_cost_eur"] is None and scope["net_savings_eur"] is None
            and scope["rail_pass_reference_per_group_day_eur"]==group["group_day_eur"],
            "Conditional rail reference promoted to complete basket")
    bases={}
    for b in CANDIDATES:
        out={d for a,d,_ in keys if a==b}
        back={a for a,d,_ in keys if d==b}
        bases[b]={"local_store_confirmed":True,"grocery_reference_count":sum(r["base_id"]==b for r in baskets),
                  "menu_reference_count":sum(r["base_id"]==b for r in menus),
                  "published_rail_outbound_count":len(out),"published_rail_inbound_count":len(back),
                  "published_rail_bilateral_destinations":sorted(out&back),
                  "full_housing_quote_count":0,"complete_transfer_quote_count":0,
                  "household_consumption_verified":False,"walking_access_verified":False}
    return {"sources":list(paths),"candidates":bases,"directional_rail_reference_count":len(fares),
            "couple_basket_reference_count":len(baskets),"menu_reference_count":len(menus),
            "local_store_count":len(local),"airport_shuttle_reference_available":True,
            "additional_pass_reference_count":len(products),
            "conditional_group_day_reference_eur":group["group_day_eur"],
            "complete_outing_basket_cost_eur":None,
            "official_plan_supported":False,"net_savings_eur":None}


def transfer_reference_coverage(data=None):
    """Validate the public transfer inventory without treating it as quotes."""
    from urllib.parse import urlsplit
    if data is None:
        data=json.loads((TRIAGE.parent/"base04c_transfer_round7_2026_12.json").read_text(encoding="utf-8"))
    require(data["schema_version"]==1 and data["research_only"] is True
            and data["official_plan_modified"] is False and data["travelers"]==2
            and data["complete_transfer_quote_count"]==0 and data["net_savings_eur"] is None
            and data["synthetic_baggage_profile"]["confirmed_user_preference"] is False,
            "Invalid transfer research scope")
    require(data["windows"]["checkin"]==CHECKIN.isoformat()
            and data["windows"]["checkout_dates"]==[window(n)["checkout"] for n in NIGHTS],
            "Transfer windows differ from benchmark")
    def source(row):
        u=urlsplit(row["source_url"])
        require(u.scheme=="https" and bool(u.netloc),"Missing transfer source")
    def positive(value):
        require(type(value) in (int,float) and Decimal(str(value)).is_finite()
                and value>0,"Invalid transfer reference price")
    routes={}
    for row in data["route_options"]:
        source(row)
        require(row["id"] not in routes and row["price"] is None
                and row["target_date_verified"] is False and row["baggage_verified"] is False,
                "Unqualified transfer option")
        routes[row["id"]]=row
    require(len(routes)==7,"Incomplete route reference inventory")
    seen=set()
    dated_count=0
    shuttle_count=0
    for row in data["price_references"]:
        source(row);positive(row["amount"])
        key=row["route_id"],row["service_date"],row["unit"]
        require(key not in seen and row["currency"]=="EUR"
                and row["complete_transfer"] is False and row["target_date_verified"] is False,
                "Duplicate or promoted transfer reference")
        seen.add(key)
        if row["route_id"]=="eap_saint_louis_shuttle":
            require(row["already_counted_round4"] is True and row["service_date"] is None,
                    "Shuttle must remain a recheck")
            shuttle_count+=1
        else:
            require(row["route_id"] in routes and row["unit"]=="per_person_one_way_from"
                    and date.fromisoformat(row["service_date"])<CHECKIN,
                    "Invalid dated transfer reference")
            dated_count+=1
    require(dated_count==5 and shuttle_count==1,"Incomplete or duplicated transfer price coverage")
    taxis=set()
    for row in data["taxi_references"]:
        source(row)
        key=row["from"],row["to"]
        require(key not in taxis and row["currency"]=="EUR"
                and row["kind"]=="airport_published_approximation"
                and row["target_date_verified"] is False and row["complete_transfer"] is False
                and row["vehicle_capacity_verified"] is False,"Invalid taxi reference")
        taxis.add(key)
        for period in ("day_eur","night_eur"):
            low,high=row[period]
            positive(low);positive(high)
            require(low<=high,"Invalid taxi interval")
    require(len(taxis)==2,"Incomplete taxi reference inventory")
    operators=set()
    for row in data["baggage_references"]:
        source(row)
        require(row["operator"] not in operators and row["route_specific_price"] is None,
                "General baggage policy is not a route-specific fare")
        operators.add(row["operator"])
    require(len(operators)==3,"Incomplete baggage reference inventory")
    bases=set()
    for row in data["base_access"]:
        require(row["base_id"] not in bases
                and row["kind"]=="candidate_access_chain_not_qualified"
                and row["lodging_to_hub_cost"] is None and row["terminal_to_lodging_cost"] is None
                and row["full_transfer_cost"] is None and row["connection_margin_verified"] is False
                and row["flight_time_verified"] is False,"Unknown access cost must remain unknown")
        bases.add(row["base_id"])
    require(bases==set(CANDIDATES)|{"colmar","selestat"},"Incomplete transfer base scope")
    return {"route_reference_count":len(routes),"dated_price_reference_count":dated_count,
            "shuttle_recheck_count":shuttle_count,"taxi_reference_count":len(taxis),
            "baggage_policy_reference_count":len(operators),"base_access_reference_count":len(bases),
            "complete_transfer_quote_count":0,"net_savings_eur":None,"official_plan_supported":False}


def housing_lead_manifest(data=None):
    """Audit selected documentary leads, not a new housing catalogue."""
    from urllib.parse import urlsplit
    if data is None:
        data=json.loads((TRIAGE.parent/"base04c_housing_leads_manifest_2026_12.json").read_text(encoding="utf-8"))
    require(data["schema_version"]==1 and data["research_only"] is True,"Invalid lead manifest")
    docs={}
    keys=set()
    urls=set()
    counts=Counter()
    allowed={"BASE04C_HOUSING_CONTRACT_ROUND5.md","BASE04C_HOUSING_RECHECK_ROUND9.md",
             "BASE04C_DECISION_MATRIX_ROUND10.md"}
    for row in data["rows"]:
        name=row["document"]
        require(name in allowed,"Unknown lead provenance")
        if name not in docs:
            raw=(TRIAGE.parent/name).read_bytes()
            docs[name]=(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),
                        raw.decode("utf-8").splitlines())
        digest,lines=docs[name]
        line_number=row["evidence_line"]
        require(type(line_number) is int and 1<=line_number<=len(lines)
                and digest==row["document_blob_sha"],"Lead source changed")
        line=lines[line_number-1]
        b=row["base_id"]
        key=(b,row["identity"])
        require(b in CANDIDATES and CANDIDATES[b].casefold() in line.casefold()
                and key not in keys and row["source_url"] not in urls
                and urlsplit(row["source_url"]).scheme=="https"
                and "("+row["source_url"]+")" in line,"Duplicate or mismatched lead identity")
        require(row["eligible"] is False and row["target_window_verified"] is False
                and row["alias_status"] in {"probable_alias","historical_identity","unresolved"}
                and bool(row["pending"]),"Unqualified lead promoted")
        unit,value=row["unit"],row["amount"]
        require(unit in {"no_price","residential_month","night_from","week","week_range"}
                and (value is None)==(unit=="no_price")
                and row["currency"]==(None if value is None else "EUR"),"Invalid lead unit")
        if value is not None:
            values=value if isinstance(value,list) else [value]
            require((unit=="week_range")==isinstance(value,list)
                    and (not isinstance(value,list) or len(value)==2 and value[0]<=value[1]),
                    "Invalid lead range")
            for v in values:
                require(type(v) in (int,float) and v>0 and Decimal(str(v)).is_finite()
                        and (str(v) in line or str(v).replace(".",",") in line),
                        "Price not supported by source line")
            token={"residential_month":"/mês","night_from":"/noite","week":"/semana","week_range":"/semana"}[unit]
            require(token in line,"Lead price unit differs from source")
        keys.add(key);urls.add(row["source_url"]);counts[b]+=1
    require(set(counts)==set(CANDIDATES),"Missing candidate lead coverage")
    return {"selected_leads_by_base":dict(counts),"selected_lead_count":len(keys),
            "eligible_count":0,"physical_independence_certified":False,
            "classification_basis":"manual; selected leads pinned to source lines",
            "source_documents":{name:digest for name,(digest,_) in docs.items()}}


def public_component_comparison(nights, expanded, sources, rows, evidence):
    """Existing REC08/FIN08 producers, identical public hypothetical visits.

    No private plan, no fabricated fares, no route-date or pass assumption.
    REC08 permits at most five bases per request, so compare each candidate
    group with the same two reference bases, retaining only candidate pairs.
    """
    destinations=["strasbourg","mulhouse","basel","nancy","paris"]
    plan={"departure_date":"2027-09-08","italy_days":15,"total_days":nights+16,"assignments":{}}
    reports={}
    pairs=[]
    ids=list(CANDIDATES)
    for group in (ids[:3],ids[3:]):
        projection=project_economics([*group,"colmar","selestat"],destinations,
                                     research=expanded,plan=plan,sources=sources)
        basket=projection["basket"]
        require(all(basket[k]==v for k,v in window(nights).items()),"Comparison window mismatch")
        tradeoff=compare_rent_transport(projection,rows,evidence,
                                      eur_fx=REFERENCE_EUR_BRL,chf_fx=REFERENCE_CHF_BRL)
        for b,city in projection["cities"].items():
            report={"documented_ranges_brl":city["documented_ranges_brl"],
                    "missing_components":city["missing_components"],
                    "complete_cost_range_brl":city["complete_cost_range_brl"],
                    "paired_fare_destinations":tradeoff["cities"][b]["paired_destinations"],
                    "pending_fare_destinations":tradeoff["cities"][b]["pending_destinations"]}
            require(b not in reports or reports[b]==report,"Comparator coverage differs between batches")
            reports[b]=report
        documented={tuple(p["base_ids"]):p for p in projection["pairs"]}
        for p in tradeoff["pairs"]:
            a,b=p["base_ids"]
            if a not in CANDIDATES or b not in ("colmar","selestat"):
                continue
            d=documented[(a,b)]
            require(p["net_savings_brl"] is None and p["winner"] is None
                    and d["overall_winner"] is None,"Unexpected recommendation")
            pairs.append({"base_ids":[a,b],"housing_comparison_issue":p["housing_comparison_issue"],
                          "housing_difference_brl":p["housing_difference_brl"],
                          "shared_destination_ids":p["shared_destination_ids"],
                          "omitted_destination_ids":p["omitted_destination_ids"],
                          "common_transport_difference_brl":p["common_transport_difference_brl"],
                          "shared_documented_components":d["shared_components"],
                          "documented_component_differences_brl":d["component_differences_brl"],
                          "complete_transfer_comparison":None,"net_savings_brl":None,"winner":None})
    require(len(pairs)==10,"Incomplete common pair matrix")
    return {"basket":basket,"cities":reports,"pairs":pairs,
            "scope":"public synthetic undated visits; no active selection",
            "official_plan_supported":False}


def produce_inventory():
    triage=load_triage()
    original=json.loads(HOUSING_PATH.read_text(encoding="utf-8"))
    research=load_research(include_candidates=True)
    expanded=research_catalog(research)
    evidence=project_housing_evidence(original,research=research)
    scoped=project_housing_evidence(scoped_payload(original,triage),research=expanded)
    rec06=load_rec06()
    candidates=set(CANDIDATES)
    require(not candidates & (set(BASES)|set(VALID_BASES)|set(SUPPORTED_ROUTE_BASES)),
            "Unexpected official support")
    caps=candidate_capabilities(include_base04b_research=True)
    for b in candidates:
        require(caps[b]["comparable"] and all(caps[b][k] is False for k in
                ("recommendable","scenario_selectable","detailed_budget_supported","official_plan_supported")),
                "Candidate promoted before authorization")
    # No exact date price is required from the live private itinerary. These
    # are the public FIN14 benchmark windows, using the same FX for everyone.
    audit=json.loads(AUDIT.read_text(encoding="utf-8"))
    require(audit["payload_sha256"]==canonical_digest({k:v for k,v in audit.items() if k!="payload_sha256"}),
            "BASE04B handoff integrity failure")
    summaries={}
    sources=load_economic_sources(expanded)
    sources.update(housing=scoped["quotes"], housing_candidates=scoped["candidates"], monthly_housing=scoped["monthly_offers"])
    for n in NIGHTS:
        w=window(n)
        before=housing_finance_options(w,research,evidence,rec06)
        after=housing_finance_options(w,expanded,scoped,rec06)
        require(before==[r for r in after if r["base_id"] not in candidates],
                "Existing housing finance rows changed")
        groups=planning_housing_groups([*COMPARATORS,*CANDIDATES],w,after,scoped)
        summaries[str(n)]={"window":w,"existing_rows_identical":True,"bases":{},
                           "public_component_comparison":public_component_comparison(n,expanded,sources,after,scoped)}
        for b in (*COMPARATORS,*CANDIDATES):
            rows=[r for r in after if r["base_id"]==b]
            ref=planning_housing_reference(b,w,after,scoped,eur_fx=REFERENCE_EUR_BRL,chf_fx=REFERENCE_CHF_BRL)
            canonical=housing_planning_summary(b,w,after,scoped,REFERENCE_EUR_BRL,REFERENCE_CHF_BRL)
            if b not in candidates:
                require(canonical==housing_planning_summary(b,w,before,evidence,REFERENCE_EUR_BRL,REFERENCE_CHF_BRL),
                        "Existing canonical housing summary changed")
            elif b=="chatenois" and n==29:
                require(canonical is not None and canonical["comparison_scope"]=="partial"
                        and canonical["deposit_brl"] is None and canonical["band_brl"] is None,
                        "Expected partial FIN11C reference, not an integral quote")
            else:
                require(canonical is None,"Unexpected candidate housing reference or extrapolation")
            by_kind=dict(Counter(r["kind"] for r in rows))
            if b in candidates:
                require(ref is None and not any(r["applicable"] or r["complete_expense"] for r in rows),
                        "Unqualified display reached financial reference")
            summaries[str(n)]["bases"][b]={"finance_rows_by_kind":by_kind,
                "same_scope_groups":[{"platform":g["platform"],"bedrooms":g["bedrooms"],"unit":g["unit"],
                    "count":g["count"],"utilities_included":list(g["utilities_included"]),"confidence":g["confidence"]}
                    for g in groups if g["base_id"]==b],
                "planning_reference_kind":ref["kind"] if ref else None,
                "canonical_housing_summary":canonical,
                "complete_applicable_stay_count":sum(r["kind"]=="structured" and r["applicable"] and r["complete_expense"] for r in rows)}
    by_base={}
    for b,name in CANDIDATES.items():
        prices=[r for r in triage["listing_rows"] if r["base_id"]==b]
        series=next(s for s in triage["window_series"] if s["base_id"]==b)
        by_base[b]={"name":name,"triage_listing_ids":len(prices),"duration_cells_with_display":sum(v is not None for v in series["values"].values()),
                    "paris_sample":audit["public_audit"]["rows"][b]["paris_preliminary"],
                    "research_priority":"first" if b=="benfeld" else "additional",
                    "promotion_gate_basis":"manual review; not a computed eligibility or ranking",
                    "promotion_gate":{"housing_total_and_terms":"pending","two_workstations_and_access":"pending",
                        "habitual_paris_and_last_mile":"pending","comparable_daily_and_outing_costs":"pending",
                        "italy_and_airport_transfers":"pending","explicit_maintainer_authorization":False},
                    "official_plan_supported":False,"net_savings_eur":None}
    return {"schema_version":1,"source":"FIN14 historical triage and BASE04B public audit",
            "baseline_commit":"71a0f86943cbeee93697d677ebbc9ed1721e9e78",
            "reference_fx":{"EUR_BRL":REFERENCE_EUR_BRL,"CHF_BRL":REFERENCE_CHF_BRL},
            "candidates":by_base,"windows":summaries,"research_reference_coverage":research_reference_coverage(),
            "transfer_reference_coverage":transfer_reference_coverage(),
            "housing_lead_manifest":housing_lead_manifest(),
            "official_admission_count":0,
            "complete_candidate_quotes":0,"valid_for_2027":False,
            "limits":["Not a budget or savings estimate. No private data used.",
                      "Historical labels not added to financial groups; only one reconciled preliminary display in explicit candidate scope.",
                      "FIN08/FIN13 parity recorded by the separate CI job for its exact HEAD; candidate full ledger/transfer evidence remains incomplete."]}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    data=produce_inventory()
    a.output.write_text(json.dumps(data,ensure_ascii=False,indent=2,default=str)+"\n",encoding="utf-8")
    print("BASE04C_INVENTORY",json.dumps({"candidates":len(data["candidates"]),"windows":len(data["windows"]),
        "existing_rows_identical":all(w["existing_rows_identical"] for w in data["windows"].values()),
        "complete_candidate_quotes":data["complete_candidate_quotes"],"official_admission_count":data["official_admission_count"]}),flush=True)
