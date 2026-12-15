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
    result=deepcopy(original)
    require(not set(CANDIDATES)&{r["base_id"] for r in result["candidates"]},"Production candidate overlap")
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
    for n in NIGHTS:
        w=window(n)
        before=housing_finance_options(w,research,evidence,rec06)
        after=housing_finance_options(w,expanded,scoped,rec06)
        require(before==[r for r in after if r["base_id"] not in candidates],
                "Existing housing finance rows changed")
        groups=planning_housing_groups([*COMPARATORS,*CANDIDATES],w,after,scoped)
        summaries[str(n)]={"window":w,"existing_rows_identical":True,"bases":{}}
        for b in (*COMPARATORS,*CANDIDATES):
            rows=[r for r in after if r["base_id"]==b]
            ref=planning_housing_reference(b,w,after,scoped,eur_fx=REFERENCE_EUR_BRL,chf_fx=REFERENCE_CHF_BRL)
            by_kind=dict(Counter(r["kind"] for r in rows))
            if b in candidates:
                require(ref is None and not any(r["applicable"] or r["complete_expense"] for r in rows),
                        "Unqualified display reached financial reference")
            summaries[str(n)]["bases"][b]={"finance_rows_by_kind":by_kind,
                "same_scope_groups":[{"platform":g["platform"],"bedrooms":g["bedrooms"],"unit":g["unit"],
                    "count":g["count"],"utilities_included":list(g["utilities_included"]),"confidence":g["confidence"]}
                    for g in groups if g["base_id"]==b],
                "planning_reference_kind":ref["kind"] if ref else None,
                "complete_applicable_stay_count":sum(r["kind"]=="structured" and r["applicable"] and r["complete_expense"] for r in rows)}
    by_base={}
    for b,name in CANDIDATES.items():
        prices=[r for r in triage["listing_rows"] if r["base_id"]==b]
        series=next(s for s in triage["window_series"] if s["base_id"]==b)
        by_base[b]={"name":name,"triage_listing_ids":len(prices),"duration_cells_with_display":sum(v is not None for v in series["values"].values()),
                    "paris_sample":audit["public_audit"]["rows"][b]["paris_preliminary"],
                    "research_priority":"first" if b=="benfeld" else "additional",
                    "promotion_gate":{"housing_total_and_terms":"pending","two_workstations_and_access":"pending",
                        "habitual_paris_and_last_mile":"pending","comparable_daily_and_outing_costs":"pending",
                        "italy_and_airport_transfers":"pending","explicit_maintainer_authorization":False},
                    "official_plan_supported":False,"net_savings_eur":None}
    return {"schema_version":1,"source":"FIN14 historical triage and BASE04B public audit",
            "baseline_commit":"71a0f86943cbeee93697d677ebbc9ed1721e9e78",
            "reference_fx":{"EUR_BRL":REFERENCE_EUR_BRL,"CHF_BRL":REFERENCE_CHF_BRL},
            "candidates":by_base,"windows":summaries,"official_admission_count":0,
            "complete_candidate_quotes":0,"valid_for_2027":False,
            "limits":["Not a budget or savings estimate. No private data used.",
                      "Historical labels not added to financial groups; only one reconciled preliminary display in explicit candidate scope.",
                      "FIN14/FIN08/FIN13 full budget replay and new data research still required."]}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    data=produce_inventory()
    a.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04C_INVENTORY",json.dumps({"candidates":len(data["candidates"]),"windows":len(data["windows"]),
        "existing_rows_identical":all(w["existing_rows_identical"] for w in data["windows"].values()),
        "complete_candidate_quotes":data["complete_candidate_quotes"],"official_admission_count":data["official_admission_count"]}),flush=True)
