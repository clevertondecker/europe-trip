"""FIN15B B1: read-only diagnostic of the frozen public planning fixtures.

Characterization checks intentionally describe current behavior, not future
acceptance rules. Run only with --characterize on the frozen baseline.
No new evidence, private records, writes to catalogs, or market claims.
"""
import argparse
import json
from collections import Counter
from copy import deepcopy
from datetime import date
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import patch

from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from housing_finance_model import (
    housing_finance_options, listing_key, monthly_reference_terms,
    planning_housing_groups, planning_housing_reference, planning_housing_band, planning_central_samples,
    paid_month_housing_reference, seasonal_housing_context, _replacement_housing_context,
)
from rec06_base_research_model import load_rec06
from rec08_economic_comparison_model import housing_window
from stay_financial_projection import housing_planning_summary, _housing, _preliminary_housing
from italy_housing_model import load_italy_housing
from italy_financial_projection import lodging_candidates, select_honeymoon_lodging, _planning_lodging
from tests.test_fin08_reserve_replay import fixture, BASES

FX = dict(eur_fx=6.3, chf_fx=7.1)
DAYS = (45, 50, 55, 60, 65)


def monthly_diagnostic(record, window, rows, group_ids, central_ids):
    terms = monthly_reference_terms(record, window)
    key = listing_key(record["source_url"])
    matching = [r for r in rows if listing_key(r["source_url"]) == key
                and r["kind"] in ("historical_rec06", "monthly_data47b")]
    ids = {r["id"] for r in matching}
    blockers = list(record.get("evidence_issues", []))
    if record["evidence_state"] != "qualified":
        blockers.append("not_documentarily_qualified")
    if not terms["applicable"]:
        blockers.append("stay_terms_not_applicable")
    if record["bedrooms"] < 1:
        blockers.append("no_separate_bedroom")
    if record["source_status"] != "individual_rechecked":
        blockers.append("not_individually_rechecked")
    if record.get("price_terms") or record.get("seasonal_surcharges") or record.get("other_fee") is not None:
        blockers.append("commercial_terms_not_interpreted")
    if record["currency"] != "EUR":
        blockers.append("group_currency_restriction")
    if None in record["utilities"].values():
        blockers.append("unknown_utilities")
    if record["utilities"]["internet"] is not True:
        blockers.append("internet_not_included")
    if not any(r["applicable"] for r in matching):
        blockers.append("no_applicable_fin02_row")
    state = ("central" if ids & central_ids else "group_not_central" if ids & group_ids
             else "fin02_context" if any(r["applicable"] for r in matching) else "context_only")
    return {"identity": record["platform"] + ":" + record["listing_id"],
            "source": record["source_url"], "state": state, "blockers": blockers,
            "terms": terms, "bedrooms": record["bedrooms"], "utilities": record["utilities"],
            "fin02_rows": [{"id": r["id"], "kind": r["kind"], "applicable": r["applicable"],
                            "amount": r["amount"], "unit": r["unit"]} for r in matching]}


def group_stability(group, window):
    """Conditional leave-one-listing-out within the same selected group.

    The canonical producer prices each remaining subset. This is a diagnostic
    of the existing provisioned model, not proof of physical independence,
    contract validity or market coverage. We deliberately do not reselect
    another commercial group when the last listing is removed.
    """
    samples=group["samples"]
    central=planning_housing_band({"kind":"monthly","group":group},window)["scenarios"]["likely"]["expense_eur"]
    rows=[]
    for removed in samples:
        remaining=[s for s in samples if s["id"]!=removed["id"]]
        if not remaining:
            rows.append({"removed":removed["id"],"expense_eur":None,"relative_change_pct":None})
            continue
        ordered,middle=planning_central_samples(remaining,"rent_eur")
        subset={**group,"samples":ordered,"central_samples":middle,"count":len(ordered),
                "central_eur":sum((s["rent_eur"] for s in middle),D(0))/len(middle),
                "min_eur":ordered[0]["rent_eur"],"max_eur":ordered[-1]["rent_eur"],
                "cleaning_documented_count":sum(s["cleaning_eur"] is not None for s in ordered),
                "deposit_documented_count":sum(s["deposit_eur"] is not None for s in ordered)}
        value=planning_housing_band({"kind":"monthly","group":subset},window)["scenarios"]["likely"]["expense_eur"]
        pct=abs(value-central)*100/central if central else None
        rows.append({"removed":removed["id"],"expense_eur":value,"relative_change_pct":pct})
    changes=[r["relative_change_pct"] for r in rows if r["relative_change_pct"] is not None]
    return {"count":len(samples),"central_expense_eur":central,"leave_one_out":rows,
            "max_change_pct":max(changes) if changes else None,
            "all_removals_estimable":len(changes)==len(samples) and bool(samples),
            "conditional_only":True,"market_sufficiency":False,
            "provider_count":1}


def french_inventory():
    research = load_research(include_candidates=True)
    evidence = project_housing_evidence(research=research)
    rec06 = load_rec06()
    result = {}
    plan = fixture()
    for days in DAYS:
        w = housing_window({**plan, "total_days": days})
        rows = housing_finance_options(w, research, evidence, rec06)
        for base in BASES:
            groups = planning_housing_groups([base], w, rows, evidence)
            selected = planning_housing_reference(base, w, rows, evidence, **FX)
            context = {}
            rent, fees, utilities, deposit = _housing({"base_city": base}, w, **FX, rows=rows,
                                                       evidence=evidence, planning_context=context)
            actual = context.get("selected")
            central = ({s["id"] for s in actual["group"]["central_samples"]}
                       if actual and actual["kind"] == "monthly" else set())
            group_ids = {s["id"] for g in groups for s in g["samples"]}
            records = evidence["monthly_offers"]["records_by_base"].get(base, [])
            candidates = evidence["candidates"]["by_base"].get(base, [])
            display = []
            for c in candidates:
                for o in c.get("planning_observations", []):
                    exact = (o["checkin"], o["checkout"]) == (w["checkin"], w["checkout"])
                    display.append({"id": c["id"], "exact_window": exact, "observation": o,
                                    "can_be_partial_only": exact and w["nights"] <= 30})
            result[f"{base}:{w['nights']}"] = {
                "window": w, "monthly": [monthly_diagnostic(x, w, rows, group_ids, central)
                                         for x in records],
                "candidate_ids": [c["id"] for c in candidates],
                "display_observations": display,
                "ordinary_groups": groups, "ordinary_selection": selected,
                "canonical_selection": actual,
                "conditional_stability": group_stability(actual["group"],w) if actual and actual["kind"]=="monthly" else None,
                "seasonal": seasonal_housing_context([base], w, **FX),
                "replacement": _replacement_housing_context(base, w),
                "paid_month": paid_month_housing_reference(base, w, rows, evidence, **FX),
                "components": {"rent": rent, "fees": fees, "utilities": utilities, "deposit": deposit},
                "summary": housing_planning_summary(base, w, rows, evidence, **FX),
            }
    return result


def italian_inventory():
    h = load_italy_housing()
    result = {}
    for city, start, nights in (("rome", date(2027,9,8),5),("maiori",date(2027,9,13),8),
                                ("minori",date(2027,9,13),8),("amalfi",date(2027,9,13),8),
                                ("naples",date(2027,9,21),1)):
        candidates = lodging_candidates(h, city, start, nights)
        choice, segments, reason = _planning_lodging(h,city,start,nights,"balanced")
        result[city] = {"start": start.isoformat(), "nights": nights,
                        "property_ids": [p["id"] for p in h["properties"] if p["city"] == city],
                        "candidates": [{"property": p["id"],"offer": o["id"],"ref": ref,
                                        "comfort": o.get("honeymoon_fit")} for p,o,ref in candidates],
                        "central": choice[0]["id"] if choice else None,
                        "segments": [{"property": p["id"],"offer": o["id"],"nights": n,
                                      "breakfast": o["breakfast"],"tax": o["tax"],
                                      "mandatory_fees": o["mandatory_fees"],
                                      "nominal_upper_eur": o["nightly_eur_max"]}
                                     for p,o,n in segments],
                        "reason": reason}
    return result


def characterization():
    """Synthetic counterexamples only; no mutations of real evidence."""
    w = housing_window(fixture())
    # Same suitability, distinct commercial groups; the tie is enough to lose a selection.
    g = {"base_id":"colmar","platform":"a","bedrooms":1,"count":1,
         "utilities_included":("water","electricity","heating","internet")}
    with patch("housing_finance_model.seasonal_housing_context",return_value=[]):
        with patch("housing_finance_model.planning_housing_groups",return_value=[g]):
            one = planning_housing_reference("colmar",w,[],{},**FX)
        with patch("housing_finance_model.planning_housing_groups",return_value=[g,{**g,"platform":"b"}]):
            two = planning_housing_reference("colmar",w,[],{},**FX)
    # Real baseline display groups: Sélestat EUR-only subset versus mixed currencies.
    e = project_housing_evidence(research=load_research(include_candidates=True))
    short = housing_window({**fixture(),"total_days":45})
    candidates = e["candidates"]["by_base"]["selestat"]
    eur_only = [c for c in candidates if any(o["currency"]=="EUR" for o in c.get("planning_observations",[]))]
    sub = {"candidates":{"by_base":{"selestat":eur_only}}}
    partial_one_currency = _preliminary_housing("selestat",short,sub,**FX)
    partial_mixed = _preliminary_housing("selestat",short,e,**FX)
    # Synthetic clone distinct identity; not new market evidence.
    h = load_italy_housing()
    def cloned(p):
        q=deepcopy(p)
        q["id"] += "_synthetic"
        for o in q["offers"]:
            o["id"] += "_synthetic"
        return q
    rome = next(p for p in h["properties"] if p["id"]=="quodlibet_rome")
    other = cloned(rome)
    first = _planning_lodging({"properties":[rome,other]},"rome",date(2027,9,8),5,"balanced")[0]
    reverse = _planning_lodging({"properties":[other,rome]},"rome",date(2027,9,8),5,"balanced")[0]
    mai = next(p for p in h["properties"] if p["id"]=="pensione_reale")
    mai_one = _planning_lodging({"properties":[mai]},"maiori",date(2027,9,13),8,"balanced")[0]
    mai_two = _planning_lodging({"properties":[mai,cloned(mai)]},"maiori",date(2027,9,13),8,"balanced")[0]
    # Two distinct rentals with the median rent from the cheaper property,
    # yet group-level fee and deposit arithmetic includes other properties.
    samples = [{"id":str(i),"rent_eur":D(v),"cleaning_eur":c,"deposit_eur":d}
               for i,(v,c,d) in enumerate(((1000,10,100),(2000,20,200),(3000,300,3000)))]
    # Central rent belongs to sample 1; cleaning/deposit medians can be from another sample.
    samples[0]["cleaning_eur"]=100
    samples[0]["deposit_eur"]=1000
    plan={"kind":"monthly","group":{"base_id":"colmar","samples":samples,
          "central_eur":D(2000),"platform":"morningcroissant","billing_months":2,
          "utilities_included":["water","electricity","heating","internet"]}}
    with patch("housing_finance_model._replacement_housing_context",return_value=[]):
        likely=planning_housing_band(plan,w)["scenarios"]["likely"]
    findings={
        "equal_group_single_present":one is not None,
        "equal_group_pair_loses_selection":two is None,
        "partial_one_currency_present":partial_one_currency is not None,
        "partial_mixed_currency_loses_selection":partial_mixed is None,
        "italy_segmented_order_changes_property":bool(first and reverse and first[0]["id"]!=reverse[0]["id"]),
        "italy_historical_single_present":mai_one is not None,
        "italy_historical_pair_loses_selection":mai_two is None,
        "fee_deposit_not_from_central":likely["cleaning_eur"]!=D(20) and likely["deposit_eur"]!=D(200),
        "central_fee_values":{"cleaning":likely["cleaning_eur"],"deposit":likely["deposit_eur"],
                              "central_property_cleaning":20,"central_property_deposit":200}
    }
    assert all(v is True for k,v in findings.items() if k!="central_fee_values"), findings
    return findings


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--characterize",action="store_true")
    args=p.parse_args()
    raw=json.loads(Path("data/housing_quote_observations_2027.json").read_text())
    result={"scope":"public fixture; no private plan or new market evidence",
            "counts":{k:len(raw[k]) for k in ("candidates","monthly_offers","quotes")},
            "all_catalog_monthly_by_base":dict(Counter(x["base_id"] for x in raw["monthly_offers"])),
            "all_catalog_candidates_by_base":dict(Counter(x["base_id"] for x in raw["candidates"])),
            "france":french_inventory(),"italy":italian_inventory()}
    if args.characterize:
        result["characterization"]=characterization()
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,default=str))
    print("FIN15B_B1",json.dumps({"counts":result["counts"],"french_cases":len(result["france"]),
                                    "italian_cases":len(result["italy"]),
                                    "characterization":result.get("characterization")},default=str))


if __name__ == "__main__":
    main()
