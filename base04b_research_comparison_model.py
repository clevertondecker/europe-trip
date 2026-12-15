"""BASE04B opt-in research comparison using the existing UX503/REC06 matrix.

Only this research view sees the additional candidates. No global scenario
option, official plan, financial quote, recommendation or ranking mutation.
"""
from copy import deepcopy
from collections import defaultdict
from functools import lru_cache

from base04b_candidate_evidence_model import DATES, BANDS, WINDOWS, candidate_pair_index, indicative_bands, paris_screen
from base04b_comparison_diagnostics import counts, reference_bucket, REFERENCE_BUCKETS
from base_research_expanded_model import load_research
from destination_identity import canonical_destination_id
from rec06_base_research_model import load_rec06, source_crosscheck_pending
from rec06_base04b_direct import candidate_research, _registry
from ux503_destination_base_comparison_model import compare_wishlist_bases
from rail_reference_projection_model import decorate_comparison
from rail_evidence_unified_model import canonical_place
from rec11_evidence_model import _official_direct_sample

CANDIDATES = {
    "barr": "Barr", "benfeld": "Benfeld", "brumath": "Brumath",
    "rouffach": "Rouffach", "chatenois": "Châtenois",
}


def research_catalog(research=None):
    original=load_research(include_candidates=True) if research is None else research
    result=deepcopy(original)
    if set(CANDIDATES)&{r["id"] for r in result["cities"]}:
        raise ValueError("Candidate already registered in production research")
    result["cities"].extend({"id":b,"name":name,"country":"França","corridor":"Alsácia",
        "shortlist":False,"original_base":False,"ranking_status":"not_decision_ready",
        "eligible_2027_quotes":0,"housing_offers":[],"base04b_research_only":True,
        "summary":"Candidata em avaliação logística; moradia e adoção oficial pendentes."}
        for b,name in CANDIDATES.items())
    return result


@lru_cache(maxsize=1)
def _qualified_candidate_overlay():
    return candidate_research()


def scoped_overlay():
    result=load_rec06()
    additions=_qualified_candidate_overlay()
    if set(result["by_pair"])&set(additions["by_pair"]):
        raise ValueError("Candidate research overlay conflicts with production")
    result["by_pair"].update(deepcopy(additions["by_pair"]))
    return result


def _clock(value):
    parts=value.split(":")
    if len(parts)!=2:
        raise ValueError("Expected exact minute clock")
    h,m=map(int,parts)
    if not 0<=h<24 or not 0<=m<60:
        raise ValueError("Invalid clock")
    return h*3600+m*60


def _direct_minutes(row,role,day):
    if (not row or row.get("kind")!="official_dated_rail_service"
        or row.get("mode")!="rail" or row.get("duration_kind")!="service_duration"
        or row.get("service_date")!=day or source_crosscheck_pending(row)):
        return None
    review=row.get("source_crosscheck") or {}
    s=row.get("service_sample") or {}
    if (review.get("status")!="corroborated" or review.get("agreement_kind")!="exact_dated_service"
        or s.get("transfers")!=0 or s.get("date")!=day or
        row.get("direction_scope","base_to_destination")!=("base_to_destination" if role=="outbound" else "destination_to_base")):
        return None
    start,end=_clock(s["departure_local"]),_clock(s["arrival_local"])
    if not WINDOWS[role][0]<=start<WINDOWS[role][1] or end-start!=row["duration_min"]*60:
        return None
    return row["duration_min"]


@lru_cache(maxsize=1)
def _candidate_direct_index():
    result=defaultdict(list)
    for r in _registry()["records"]:
        key=(r["base_id"],r["destination_id"],r["direction"],r["service_date"])
        result[key].append(r["duration_seconds"]//60)
    return dict(result)


def direct_sample_groups(base,dest,role,day,overlay):
    """A and B are separate evidence lanes; retained counts are not frequency."""
    groups={"shared_operator_feed":[],"independent":[]}
    if base in CANDIDATES:
        groups["shared_operator_feed"]=list(_candidate_direct_index().get((base,dest,role,day),()))
        return groups
    physical=(base,dest) if role=="outbound" else (dest,base)
    row=overlay["by_pair"].get(physical) or overlay["by_pair"].get(tuple(canonical_place(x) for x in physical))
    minutes=_direct_minutes(row,role,day)
    if minutes is not None:
        sample,error=_official_direct_sample(row)
        relation={"same_duration_shared_operator_feed":"shared_operator_feed",
                  "same_duration_independent_source":"independent"}.get(row["source_crosscheck"].get("concordance"))
        if sample is not None and error is None and relation:
            groups[relation].append(minutes)
    return groups


def direct_samples(base,dest,role,day,overlay):
    """Strict matched audit: compare only shared-operator corroboration (B)."""
    return direct_sample_groups(base,dest,role,day,overlay)["shared_operator_feed"]


# One presentation classifier for the manual view and public audits.
_reference=reference_bucket


def project_research_comparison(interests,scope,selected,*,discovery,research=None):
    """Reuse the exact active wishlist/plan projection and manual 2–5 contract."""
    if not isinstance(selected,list) or not 2<=len(selected)<=5 or len(set(selected))!=len(selected):
        raise ValueError("Selecione de duas a cinco cidades distintas")
    if not set(selected)&set(CANDIDATES):
        raise ValueError("Selecione ao menos uma candidata em pesquisa")
    from recommendation_scope_model import reconcile_scope
    checked=reconcile_scope(interests,scope,discovery)
    if checked["state"]!="ready":
        raise ValueError("Confirme os destinos da comparação")
    catalog=research_catalog(research)
    raw=compare_wishlist_bases(interests,selected,discovery=discovery,research=catalog,
        visible_destination_ids=checked["scope"]["destination_ids"])
    overlay=scoped_overlay()
    evidence=decorate_comparison(raw,rec06_overlay=overlay)
    ids=[r["id"] for r in raw["destinations"]]
    canonical=[canonical_destination_id(d) for d in ids]
    if len(set(canonical))!=len(ids):
        raise ValueError("Duplicate canonical destination")
    index=candidate_pair_index()
    result={}
    for base in selected:
        b=canonical_destination_id(base)
        refs={k:[] for k in REFERENCE_BUCKETS}
        cells={}
        for d,ident in zip(ids,canonical):
            cell=evidence["cells"][base,d]
            kind,value=_reference(cell)
            refs[kind].append((ident,value))
            cells[ident]={"category":kind,"minutes":value,"label":cell["label"],
                          "selected_duration":cell.get("selected_duration")}
        by_date={}
        pairs={d:index.get((b,d)) for d in canonical}
        pairs={d:p for d,p in pairs.items() if p is not None}
        if b in CANDIDATES:
            for ident,pair in pairs.items():
                cells[ident]["candidate_samples"]={"directions":deepcopy(pair["directions"]),
                    "paired_days":deepcopy(pair["paired_days"])}
        for day in DATES:
            direct={}
            for role in WINDOWS:
                samples=[direct_sample_groups(b,d,role,day,overlay) for d in canonical]
                direct[role]={}
                for relation in ("shared_operator_feed","independent"):
                    values=[s[relation] for s in samples]
                    times=[min(v) for v in values if v]
                    direct[role][relation]={"destinations":len(times),"observed_services":sum(map(len,values)),
                        "at_most_minutes":counts(times),"denominator":len(ids)}
            row={"direct":direct}
            if b in CANDIDATES:
                pair_samples=[p["paired_days"][day] for p in pairs.values() if p["paired_days"][day]]
                row["preliminary"]={role:indicative_bands(pairs,canonical,day=day,direction=role) for role in WINDOWS}
                row["paired_four_hours"]=len(pair_samples)
                row["paired_both_legs_at_most_minutes"]=counts([max(p["outbound"]["duration_seconds"],
                    p["inbound"]["duration_seconds"])/60 for p in pair_samples])
            by_date[day]=row
        result[base]={"candidate":b in CANDIDATES,"denominator":len(ids),"references":{
            k:{"count":len(v),"at_most_minutes":counts([m for _,m in v if m is not None])} for k,v in refs.items()},
            "cells":cells,"by_date":by_date,
            "paris":paris_screen(index[b,"paris"]) if b in CANDIDATES else None,
            "official_plan_modified":False}
    return {"base_ids":selected,"names":{r["id"]:r["name"] for r in catalog["cities"]},
        "destinations":raw["destinations"],"bases":result,"official_plan_modified":False,
        "ranking_available":False}
