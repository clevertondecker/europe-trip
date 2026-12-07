"""REC12D1 offline audit: exact directed pair reuse, no strategy score.

Run python -m tools.audit_rec12d_evidence; no private inputs or network.
"""
import json
from collections import Counter, defaultdict
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import current_projection_options
from rec12c_grouped_outings_model import (group_hypotheses, recover_directed_references,
    _index, _directed_reference, directed_strategy_legs, outside_matrix_pairs)
from destination_identity import canonical_destination_id
from tools.audit_rec12_recommendations import example_scope
from trip01_supplemental_discovery import build_exploration_discovery


def comparison_gate(statuses):
    """Describe blockers, never infer semantic compatibility from completeness."""
    if statuses.get("unknown") or statuses.get("unusable_reference"):
        return "missing_or_unusable"
    if statuses.get("corridor_context"):
        return "context_only"
    if statuses.get("local"):
        return "local_access_unknown"
    return "semantic_review_required"


def audit(result, *, lookup=recover_directed_references):
    candidates = _index(result["candidates"],"base_id")
    scope = _index(result["destinations"],"id")
    preview = group_hypotheses(result)
    groups = {g["id"]: [canonical_destination_id(d["id"]) for d in g["destinations"]]
              for g in preview["groups"]}
    requests = []
    for b in candidates:
        requests.extend((b,"individual",None,a,z,role)
                        for a,z,role in directed_strategy_legs(b,scope,strategy="individual"))
        for strategy in ("grouped","reverse"):
            for gid, ids in groups.items():
                requests.extend((b,strategy,gid,a,z,role)
                                for a,z,role in directed_strategy_legs(b,ids,strategy=strategy))
            for d in preview["ungrouped"]:
                dest=canonical_destination_id(d["id"])
                requests.extend(((b,strategy,None,b,dest,"entry"),
                                 (b,strategy,None,dest,b,"return")))
    pairs=outside_matrix_pairs(((a,z) for _,_,_,a,z,_ in requests),candidates,scope)
    recovered=lookup(pairs)
    counts=defaultdict(Counter)
    prior=defaultdict(Counter)
    gaps=defaultdict(set)
    per_group=defaultdict(Counter)
    individual_by_group=defaultdict(Counter)
    group_by_destination=defaultdict(list)
    for gid, ids in groups.items():
        for dest in ids:
            group_by_destination[dest].append(gid)
    references = {}
    for b,strategy,gid,a,z,role in requests:
        old=_directed_reference(a,z,candidates,scope,allow_corridor=role=="internal",
                                include_dated_context=False)
        new=_directed_reference(a,z,candidates,scope,allow_corridor=role=="internal",recovered=recovered)
        references[(a,z,role=="internal")] = new
        counts[b,strategy][new["status"]]+=1
        prior[b,strategy][old["status"]]+=1
        if gid:
            per_group[b,strategy,gid][new["status"]]+=1
        elif strategy == "individual":
            # Reuse the exact individual occurrences for this group only,
            # not the entire wishlist. Do not add requests or alter counts.
            dest = z if role == "entry" else a
            for group_id in group_by_destination.get(dest, ()):
                individual_by_group[b,group_id][new["status"]]+=1
        # Context is useful but does not close a qualification gap.
        if new["status"] in ("unknown","unusable_reference","corridor_context"):
            gaps[a,z].add((b,strategy,gid or "",role))
    rows=[{"base_id":b,"strategy":s,"before":dict(prior[b,s]),"after":dict(c),
           "required_occurrences":sum(c.values()),"qualification":candidates[b]["qualification"]["category"]}
          for (b,s),c in sorted(counts.items())]
    gaps_out=[{"origin_id":a,"destination_id":z,"affected_bases":sorted({x[0] for x in roles}),
               "affected_occurrences":len(roles),
               "occurrences":[{"base_id":b,"strategy":s,"group":g or None,"role":role}
                              for b,s,g,role in sorted(roles)],
               "competitive_bases":sorted({x[0] for x in roles if candidates[x[0]]["qualification"]["category"] in ("recommended","promising")}),
               "includes_imperdível":any(scope.get(d,{}).get("priority")=="must_visit" for d in (a,z))}
              for (a,z),roles in gaps.items()]
    gaps_out.sort(key=lambda x:(-len(x["competitive_bases"]),-int(x["includes_imperdível"]),
                                -len(x["affected_bases"]),-x["affected_occurrences"],x["origin_id"],x["destination_id"]))
    return {"base_count":len(candidates),"destination_count":len(scope),
            "unique_pairs":len({(a,z) for _,_,_,a,z,_ in requests}),
            "outside_matrix_queries":len(pairs),"outside_matrix_statuses":dict(Counter(
                v["status"] for v in recovered.values())),
            "rows":rows,"groups":[{"base_id":b,"strategy":s,"group":g,"statuses":dict(c),
                                     "comparison_gate":comparison_gate(c),
                                     "destination_ids":groups[g],
                                     "individual_statuses":dict(individual_by_group[b,g]),
                                     "individual_comparison_gate":comparison_gate(individual_by_group[b,g]),
                                     "operationally_confirmed":False}
                                  for (b,s,g),c in sorted(per_group.items())],
            "references":[{"origin_id":a,"destination_id":z,"internal_context_allowed":internal,**ref}
                          for (a,z,internal),ref in sorted(references.items())],
            "contextual_directed_pairs":len({(a,z) for (a,z,_),ref in references.items()
                if ref["status"]=="corridor_context" or ref.get("corridor_context")}),
            "groups_without_missing_documentation":sum(
                not c["unknown"] and not c["unusable_reference"] for c in per_group.values()),
            "groups_with_all_selected_or_recovered":sum(
                not c["unknown"] and not c["unusable_reference"] and not c["corridor_context"]
                for c in per_group.values()),
            # Completion above is diagnostic (includes local); no totals gate.
            "comparison_assessment":"not_performed",
            "comparison_gate_counts":dict(Counter(comparison_gate(c) for c in per_group.values())),
            "research_gaps":gaps_out,"ranking_modified":False}


def main():
    discovery=build_exploration_discovery()
    interests,scope=example_scope(discovery)
    result=recommend_bases(interests,scope,discovery=discovery,
        research=load_research(include_candidates=True),projection_options=current_projection_options())
    print(json.dumps(audit(result),ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
