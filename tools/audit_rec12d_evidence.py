"""REC12D1 offline audit: exact directed pair reuse, no strategy score.

Run python -m tools.audit_rec12d_evidence; no private inputs or network.
"""
import json
from collections import Counter, defaultdict
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import current_projection_options
from rec12c_grouped_outings_model import (group_hypotheses, recover_directed_references,
    _index, _directed_reference)
from destination_identity import canonical_destination_id
from tools.audit_rec12_recommendations import example_scope
from trip01_supplemental_discovery import build_exploration_discovery


def audit(result, *, lookup=recover_directed_references):
    candidates = _index(result["candidates"],"base_id")
    scope = _index(result["destinations"],"id")
    preview = group_hypotheses(result)
    groups = {g["id"]: [canonical_destination_id(d["id"]) for d in g["destinations"]]
              for g in preview["groups"]}
    requests = []
    for b in candidates:
        for d in scope:
            requests.extend((b,"individual",None,a,z,"entry" if a==b else "return")
                            for a,z in ((b,d),(d,b)))
        for strategy in ("grouped","reverse"):
            for gid, ids in groups.items():
                order = ids if strategy=="grouped" else list(reversed(ids))
                seq = [b,*order,b]
                for i,(a,z) in enumerate(zip(seq,seq[1:])):
                    requests.append((b,strategy,gid,a,z,"entry" if i==0 else
                                     "return" if i==len(seq)-2 else "internal"))
            for d in preview["ungrouped"]:
                dest=canonical_destination_id(d["id"])
                requests.extend(((b,strategy,None,b,dest,"entry"),
                                 (b,strategy,None,dest,b,"return")))
    pairs={(a,z) for _,_,_,a,z,_ in requests if a!=z and
           not (a in candidates and z in scope and scope[z]["id"] in candidates[a]["evidence"])}
    recovered=lookup(pairs)
    counts=defaultdict(Counter)
    prior=defaultdict(Counter)
    gaps=defaultdict(set)
    per_group=defaultdict(Counter)
    for b,strategy,gid,a,z,role in requests:
        old=_directed_reference(a,z,candidates,scope,allow_corridor=role=="internal")
        new=_directed_reference(a,z,candidates,scope,allow_corridor=role=="internal",recovered=recovered)
        counts[b,strategy][new["status"]]+=1
        prior[b,strategy][old["status"]]+=1
        if gid:
            per_group[b,strategy,gid][new["status"]]+=1
        if new["status"] in ("unknown","unusable_reference"):
            gaps[a,z].add((b,strategy,gid or "",role))
    rows=[{"base_id":b,"strategy":s,"before":dict(prior[b,s]),"after":dict(c),
           "required_occurrences":sum(c.values()),"qualification":candidates[b]["qualification"]["category"]}
          for (b,s),c in sorted(counts.items())]
    gaps_out=[{"origin_id":a,"destination_id":z,"affected_bases":sorted({x[0] for x in roles}),
               "affected_occurrences":len(roles),
               "includes_imperdível":any(scope.get(d,{}).get("priority")=="must_visit" for d in (a,z))}
              for (a,z),roles in gaps.items()]
    gaps_out.sort(key=lambda x:(-len(x["affected_bases"]),-x["affected_occurrences"],x["origin_id"],x["destination_id"]))
    return {"base_count":len(candidates),"destination_count":len(scope),
            "unique_pairs":len({(a,z) for _,_,_,a,z,_ in requests}),
            "outside_matrix_queries":len(pairs),"outside_matrix_statuses":dict(Counter(
                v["status"] for v in recovered.values())),
            "rows":rows,"groups":[{"base_id":b,"strategy":s,"group":g,"statuses":dict(c)}
                                  for (b,s,g),c in sorted(per_group.items())],
            "research_gaps":gaps_out,"ranking_modified":False}


def main():
    discovery=build_exploration_discovery()
    interests,scope=example_scope(discovery)
    result=recommend_bases(interests,scope,discovery=discovery,
        research=load_research(include_candidates=True),projection_options=current_projection_options())
    print(json.dumps(audit(result),ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
