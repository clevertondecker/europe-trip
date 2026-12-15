"""BASE04B diagnostic over the existing UX503/REC06 projection.

This is not a new recommendation engine. The production projection decides
which references are eligible. Preliminary candidates are shown in a distinct
sampled-data lane; unlike evidence never enters the same arithmetic or rank.
"""
from __future__ import annotations

from collections import Counter
from base04b_candidate_evidence_model import (
    BANDS, DATES, candidate_pair_index, indicative_bands, paris_screen,
)
from destination_identity import canonical_destination_id
from recommendation_metrics import comparison_time_eligible
from rec10_recommendation_policy import usable_time, select_integral_option, time_evidence_disputed


def counts(minutes):
    return {str(limit):sum(m<=limit for m in minutes) for limit in BANDS}


REFERENCE_BUCKETS=("minimum_reference","indicative_reference","dated_or_option","integral_nonrail","local","disputed","pending")
MINIMUM_KINDS={"published_route_minimum","published_day_minimum","official_route_minimum",
               "official_operator_minimum","historical_minimum","minimum"}
DATED_KINDS={"service_duration","dated_service","official_timetable_sample","published_option_duration",
             "composed_schedule_duration","composed_service_duration","composed_schedule_not_minimum"}


def reference_bucket(cell):
    """Presentation only: a minimum needs positive provenance and named endpoints.

    Named stations do not establish door-to-door access or identical stations
    across references. REC10's existing eligibility/score remains untouched.
    """
    if cell["category"]=="local":
        return "local",None
    if usable_time(cell):
        selected=cell.get("selected_duration") or {}
        kind=selected.get("duration_kind")
        value=cell.get("display_min")
        if type(value) is not int or value<=0:
            raise ValueError("Invalid selected reference duration")
        if kind in DATED_KINDS:
            return "dated_or_option",value
        if (comparison_time_eligible(cell) and kind in MINIMUM_KINDS
            and selected.get("mode")=="rail"
            and selected.get("scope") in ("historical_station_to_station","station_named_in_route_page",
                                          "reviewed_named_station_chain","station_to_station")
            and all(isinstance(selected.get(k),str) and selected[k].strip()
                    for k in ("origin_station","destination_station"))
            and selected.get("comparability") not in (None,"unknown","indicative_only_not_station_comparable",
                                                      "not_comparable_as_rail_minimum")):
            return "minimum_reference",value
        return "indicative_reference",value
    if time_evidence_disputed(cell) or (cell.get("rec06_reference") or {}).get("mode")=="noncomparable":
        return "disputed",None
    option=select_integral_option(cell)
    if option:
        return "integral_nonrail",option[1]["duration_min"]
    return "pending",None


def diagnostic_projection(comparison, evidence, snapshot, destination_ids):
    """All rows share the same destination universe, with explicit local/unknown.

    Accept a subset only through the existing comparison scope; the caller
    must project the wishlist/plan first. Never create or persist priorities.
    """
    ids=list(destination_ids)
    wanted=set(ids)
    if not ids or len(wanted)!=len(ids) or not wanted<=set(snapshot["destination_ids"]):
        raise ValueError("Invalid common public or selected scope")
    bases=comparison["base_ids"]
    if len(set(bases))!=len(bases) or set(bases)&set(snapshot["base_ids"]):
        raise ValueError("Candidate leakage into historical comparison")
    canonical_cells={}
    for (b,d),cell in evidence["cells"].items():
        k=canonical_destination_id(b),canonical_destination_id(d)
        if k in canonical_cells:
            raise ValueError("Duplicate canonical comparison cell")
        canonical_cells[k]=cell
    base_ids=[canonical_destination_id(b) for b in bases]
    if len(set(base_ids))!=len(base_ids) or set(canonical_cells)!={(b,d) for b in base_ids for d in wanted}:
        raise ValueError("Existing projection scope differs from candidate scope")
    existing={}
    for b in base_ids:
        buckets={k:[] for k in REFERENCE_BUCKETS}
        status={}
        for dest in ids:
            kind,value=reference_bucket(canonical_cells[b,dest])
            buckets[kind].append((dest,value))
            status[dest]=kind
        existing[b]={"denominator":len(ids),"local_ids":[d for d,_ in buckets["local"]],
            "pending_ids":[d for d,_ in buckets["pending"]],
            "disputed_ids":[d for d,_ in buckets["disputed"]],
            "status_by_destination":status,
            **{label:{"count":len(buckets[kind]),"at_most_minutes":counts([m for _,m in buckets[kind] if m is not None])}
               for kind,label in (("minimum_reference","minimum_reference"),("indicative_reference","indicative_reference"),
                                  ("dated_or_option","dated_or_option_reference"),("integral_nonrail","integral_nonrail_reference"))},
            "evidence_lane":"existing_production_projection"}
    index=candidate_pair_index(snapshot)
    candidates={}
    for b in snapshot["base_ids"]:
        pairs={d:index[b,d] for d in ids}
        by_day={}
        for day in DATES:
            outs=indicative_bands(pairs,ids,day=day,direction="outbound")
            ins=indicative_bands(pairs,ids,day=day,direction="inbound")
            paired=[p["paired_days"][day] for p in pairs.values() if p["paired_days"][day] is not None]
            modes=Counter()
            for p in pairs.values():
                a=p["directions"]["outbound"]["days"][day]
                if a:
                    modes["rail_only" if a["modes"]==["rail"] else "road_or_multimodal"]+=1
            by_day[day]={"outbound":outs,"inbound":ins,
                "best_outbound_mode_counts":dict(modes),"paired_four_hours":len(paired),
                "paired_both_legs_at_most_minutes":counts([max(p["outbound"]["duration_seconds"],
                    p["inbound"]["duration_seconds"])/60 for p in paired])}
        candidates[b]={"denominator":len(ids),"by_date":by_day,
            "paris":paris_screen(index[b,"paris"]),"evidence_lane":"candidate_preliminary_dated_samples",
            "official_plan_supported":False,"ranking_eligible":False}
    return {"destination_ids":ids,"existing":existing,"candidates":candidates,
        "comparison_policy":"existing_projection_and_separate_preliminary_samples",
        "mixed_evidence_ranking":False,"official_plan_modified":False,
        "notes":["Same destination denominator; local access is separate, not zero-minute train.",
                 "Historical minima, dated options and preliminary samples are distinct.",
                 "A missing sample is not a demonstrated absence; no frequency or 2027 guarantee."]}


def public_diagnostic():
    """Public frozen scope only; no access to private wishlist or saved plans."""
    from base04b_candidate_evidence_model import load_candidate_evidence
    from base_research_expanded_model import load_research
    from trip01_supplemental_discovery import build_exploration_discovery
    from ux503_destination_base_comparison_model import build_destination_matrix
    from rail_reference_projection_model import decorate_comparison
    from rec06_base_research_model import current_projection_options
    snapshot=load_candidate_evidence()
    discovery=build_exploration_discovery()
    raw_ids={canonical_destination_id(r["id"]):r["id"] for r in discovery["destinations"]}
    if len(raw_ids)!=len(discovery["destinations"]) or set(raw_ids)!=set(snapshot["destination_ids"]):
        raise ValueError("Public destination catalog changed; reconcile BASE04A scope")
    research=load_research(include_candidates=True)
    bases=[r["id"] for r in research["cities"]]
    raw=build_destination_matrix(bases,[raw_ids[d] for d in snapshot["destination_ids"]],
        discovery=discovery,research=research)
    evidence=decorate_comparison(raw,**current_projection_options())
    return diagnostic_projection(raw,evidence,snapshot,snapshot["destination_ids"])
