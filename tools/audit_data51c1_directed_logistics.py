"""DATA51C1: bounded, offline bilateral research baseline and next-round plan.

Consume DATA51A/REC12D1, do not select a different rail source or admit data.
python -m tools.audit_data51c1_directed_logistics --format summary
"""
import argparse
from collections import defaultdict, Counter
import json
from pathlib import Path
import subprocess

from destination_identity import canonical_destination_id
from evidence_validation import is_https_url
from tools.audit_data51a_decision_readiness import run_audit, encode

MAX_ROUNDS = 3
MAX_PER_ROUND = 40
MAX_PAIRS = 120
MAX_STRATEGIES = 2
MANDATORY = frozenset(("paris", "interlaken", "obernai", "strasbourg"))
EXTRA_BASES = frozenset(("angers", "freiburg", "lorrach", "luxembourg_city", "nancy"))
QUALIFIED = frozenset(("indicative", "recovered_reference"))
BLOCKED = frozenset(("unknown", "unusable_reference", "corridor_context"))
OUTCOMES = frozenset(("candidate", "admitted", "context_only", "rejected", "no_evidence", "source_unavailable", "contract_blocked"))


def pair(a, b):
    return canonical_destination_id(a), canonical_destination_id(b)


def qualified(ref):
    # A sparse recovered reference passes the projection gate, not REC11.
    return (ref["status"] in QUALIFIED and type(ref.get("minutes")) is int
            and ref["minutes"] > 0 and is_https_url(ref.get("source_url"))
            and (ref["status"] != "recovered_reference" or ref.get("projection_qualified") is True))


def describe(ref):
    return {**ref, "qualified_for_documentary_coverage": qualified(ref)}


def semantic_blockers(outbound, inbound):
    """Conservative screening only; not a duration sum or itinerary claim."""
    if not (qualified(outbound) and qualified(inbound)):
        return ["direction_unqualified"]
    reasons = []
    for left, right in (("origin_station","destination_station"),("destination_station","origin_station")):
        a,b = outbound.get(left),inbound.get(right)
        if not a or not b or a.strip().casefold() != b.strip().casefold():
            reasons.append("station_identity_unresolved")
    for field in ("duration_kind","mode","scope","comparability"):
        a,b=outbound.get(field),inbound.get(field)
        if not a or a=="unknown" or a!=b:
            reasons.append("different_or_unknown_"+field)
    # Matching fields are not proof of identical service calendars.
    if not outbound.get("service_date") or outbound.get("service_date") != inbound.get("service_date"):
        reasons.append("service_dates_not_aligned")
    return sorted(set(reasons))


def base_group(row):
    category=row["rec10_category"]
    if category=="recommended":
        return "A"
    if category=="promising":
        return "B"
    if row["base_id"] in EXTRA_BASES and (row["sensitivity"]["could_change_recommended_proximity_or_coverage"]
            or row["minimum_screening"]["ready_for_deeper_comparison"]):
        return "C"
    return "uniform"


def bilateral_report(report):
    priorities=report["scope"]["priorities"]
    if not MANDATORY <= priorities.keys() or len(priorities)!=13:
        raise ValueError("Unexpected public destination scope")
    rows=report["screening"]["bases"]
    refs={}
    for ref in report["directed"]["references"]:
        if ref["internal_context_allowed"]:
            continue  # internal-only context cannot qualify an independent outing
        key=pair(ref["origin_id"],ref["destination_id"])
        if key in refs:
            raise ValueError("Duplicate directed reference")
        refs[key]=ref
    if len({canonical_destination_id(r["base_id"]) for r in rows})!=len(rows):
        raise ValueError("Ambiguous base identity")
    core=set(report["baseline"]["core_destination_ids"])
    result=[]
    for row in rows:
        base=row["base_id"]
        group=base_group(row)
        destinations=[]
        for d in sorted(priorities):
            go,back=pair(base,d),pair(d,base)
            if go not in refs or back not in refs:
                raise ValueError("REC12D1 individual direction missing")
            outbound,inbound=refs[go],refs[back]
            local=go[0]==go[1]
            if (outbound["status"]=="local") != local or (inbound["status"]=="local") != local:
                raise ValueError("Inconsistent local identity")
            both=not local and qualified(outbound) and qualified(inbound)
            blockers=[] if local else semantic_blockers(outbound,inbound)
            destinations.append({"destination_id":d,"mandatory":d in MANDATORY,
                "core":d in core,"local":local,"outbound":describe(outbound),"inbound":describe(inbound),
                "bilateral":both,"semantic_blockers":blockers,
                "semantic_review_candidate":both and not blockers})
        nonlocal_rows=[d for d in destinations if not d["local"]]
        required=[d for d in nonlocal_rows if d["mandatory"]]
        count=len(nonlocal_rows)
        target=(85*count+99)//100 if group=="A" else (75*count+99)//100 if group=="B" else None
        covered=sum(d["bilateral"] for d in nonlocal_rows)
        mandatory_covered=sum(d["bilateral"] for d in required)
        # Exact optimistic per-city number of missing directions needed to
        # reach the target AND all mandatory destinations, ignoring source limits.
        costs=lambda d: 2-int(qualified(d["outbound"]))-int(qualified(d["inbound"]))
        mandatory_cost=sum(costs(d) for d in required)
        extra_needed=max(0,(target or 0)-covered-sum(not d["bilateral"] for d in required))
        optional_costs=sorted(costs(d) for d in nonlocal_rows if not d["mandatory"] and not d["bilateral"])
        min_directions=mandatory_cost+sum(optional_costs[:extra_needed]) if target is not None else None
        result.append({"base_id":base,"group":group,"category":row["rec10_category"],
            "destinations":destinations,"nonlocal":count,"local":len(destinations)-count,
            "outbound_qualified":sum(qualified(d["outbound"]) for d in nonlocal_rows),
            "inbound_qualified":sum(qualified(d["inbound"]) for d in nonlocal_rows),
            "bilateral_qualified":covered,"target":target,"mandatory_nonlocal":len(required),
            "mandatory_bilateral":mandatory_covered,"optimistic_missing_directions":min_directions,
            "target_met":target is not None and covered>=target and mandatory_covered==len(required),
            "semantic_review_candidates":sum(d["semantic_review_candidate"] for d in nonlocal_rows),
            "core_outbound_pending":[d["destination_id"] for d in nonlocal_rows if d["core"] and not qualified(d["outbound"])]})
    return result


def research_candidates(rows):
    """Deduplicate exact ordered pairs and retain every affected base/direction."""
    tasks={}
    for row in rows:
        base,group=row["base_id"],row["group"]
        for d in row["destinations"]:
            if d["local"]:
                continue
            for role,ref,other,key in (
                ("outbound",d["outbound"],d["inbound"],pair(base,d["destination_id"])),
                ("return",d["inbound"],d["outbound"],pair(d["destination_id"],base))):
                if qualified(ref):
                    continue
                # Uniform triage is outbound core; C only mandatory or a
                # bilateral complement. Other destinations are not researched.
                core=role=="outbound" and d["core"]
                mandatory=d["mandatory"] and (group in ("A","B") or core)
                if not core and group not in ("A","B") and not (
                        group=="C" and (d["mandatory"] or qualified(other))):
                    continue
                priority=("P1" if mandatory or (group=="A" and role=="return") else
                          "P2" if core or group in ("A","B") else "P3")
                entry=tasks.setdefault(key,{"origin_id":key[0],"destination_id":key[1],
                    "priority":priority,"mandatory":False,"uniform_core":False,"occurrences":[],
                    "documentary_sources":set()})
                entry["priority"]=min(entry["priority"],priority)
                entry["mandatory"] |= mandatory
                entry["uniform_core"] |= core
                entry["occurrences"].append({"base_id":base,"destination_id":d["destination_id"],
                    "group":group,"role":role,"completes_bilateral":qualified(other),
                    "status":ref["status"]})
                entry["documentary_sources"].update(url for url in (
                    ref.get("source_url"), (ref.get("corridor_context") or {}).get("source_url"),
                    *ref.get("documentary_sources",[])) if is_https_url(url))
    for task in tasks.values():
        task["documentary_sources"]=sorted(task["documentary_sources"])
        task["occurrences"].sort(key=lambda o:(o["base_id"],o["destination_id"],o["role"]))
    # Reserve the uniform baseline ahead of non-mandatory deepening. Within
    # each tier prefer a complementary direction and a shared pair.
    return sorted(tasks.values(), key=lambda t:(not t["mandatory"],not t["uniform_core"],t["priority"],
        not any(o["completes_bilateral"] for o in t["occurrences"]),-len(t["occurrences"]),
        t["destination_id"],t["origin_id"]))


def ledger_state(ledger):
    """Count attempts, including failures, before planning more external work."""
    by_round=defaultdict(set)
    by_pair=defaultdict(set)
    for entry in ledger:
        round_no=entry["round"]
        if type(round_no) is not int or not 1<=round_no<=MAX_ROUNDS:
            raise ValueError("Invalid research round")
        key=pair(entry["origin_id"],entry["destination_id"])
        strategy=entry["strategy"]
        if key[0]==key[1] or not isinstance(strategy,str) or not strategy.strip():
            raise ValueError("Invalid research attempt")
        strategy=strategy.strip().casefold()
        if strategy in by_pair[key] or entry["outcome"] not in OUTCOMES or not entry.get("notes"):
            raise ValueError("Duplicate strategy or undocumented outcome")
        if not entry.get("sources") or not all(is_https_url(url) for url in entry["sources"]):
            raise ValueError("Missing research provenance")
        by_round[round_no].add(key)
        by_pair[key].add(strategy)
    if (len(by_pair)>MAX_PAIRS or any(len(v)>MAX_PER_ROUND for v in by_round.values())
            or any(len(v)>MAX_STRATEGIES for v in by_pair.values())):
        raise ValueError("Research budget exceeded")
    if by_round and set(by_round)!=set(range(1,max(by_round)+1)):
        raise ValueError("Research rounds must be consecutive")
    return by_round,by_pair


def next_round(tasks, ledger=()):
    by_round,by_pair=ledger_state(ledger)
    round_no=max(by_round,default=0)+1
    remaining=MAX_PAIRS-len(by_pair)
    # Default plan only never-attempted pairs. A second source strategy must
    # be explicitly documented, not automatically repeated.
    untried=[t for t in tasks if pair(t["origin_id"],t["destination_id"]) not in by_pair]
    plan=untried[:min(MAX_PER_ROUND,remaining)] if round_no<=MAX_ROUNDS else []
    return {"round":round_no if round_no<=MAX_ROUNDS else None,
        "attempted_unique_pairs":len(by_pair),"remaining_unique_budget":remaining,
        "pending_untried_pairs":len(untried),"planned_pairs":plan,
        "retry_candidates":[t for t in tasks if 0<len(by_pair.get(pair(t["origin_id"],t["destination_id"]),()))<MAX_STRATEGIES],
        "stop_reason":"round_limit" if round_no>MAX_ROUNDS else "pair_limit" if not remaining else
                      "no_untried_pairs" if not untried else None}


def common_scopes(rows):
    focused=[r for r in rows if r["group"] in ("A","B","C")]
    coverage={r["base_id"]:{d["destination_id"] for d in r["destinations"] if d["bilateral"]} for r in focused}
    # Documentary common scope only. No comparison of minutes or relative ranking.
    return [{"left":a,"right":b,"bilateral_common_ids":sorted(coverage[a]&coverage[b])}
            for i,a in enumerate(sorted(coverage)) for b in sorted(coverage)[i+1:]]


def audit(report, ledger=()):
    rows=bilateral_report(report)
    tasks=research_candidates(rows)
    plan=next_round(tasks,ledger)
    targets_met=all(r["target_met"] for r in rows if r["target"] is not None)
    uniform_complete=all(not r["core_outbound_pending"] for r in rows)
    if targets_met and uniform_complete:
        plan={**plan,"planned_pairs":[],"retry_candidates":[],"stop_reason":"targets_met"}
    focused=[r for r in rows if r["target"] is not None]
    # Every ordered pair can affect at most two city/destination combinations.
    # The lower bound is deliberately optimistic, never a promise of admission.
    need=[r["optimistic_missing_directions"] for r in focused]
    mandatory_pairs={pair(t["origin_id"],t["destination_id"]) for t in tasks if t["mandatory"] or t["uniform_core"]}
    lower=max([len(mandatory_pairs),(sum(need)+1)//2,*need],default=0)
    return {"revision":report["revision"],"scope":report["scope"],"rows":rows,
        "coverage":{g:{"cities":len(items),"nonlocal":sum(r["nonlocal"] for r in items),
            "outbound":sum(r["outbound_qualified"] for r in items),
            "inbound":sum(r["inbound_qualified"] for r in items),
            "bilateral":sum(r["bilateral_qualified"] for r in items),
            "mandatory_nonlocal":sum(r["mandatory_nonlocal"] for r in items),
            "mandatory_bilateral":sum(r["mandatory_bilateral"] for r in items)}
            for g in ("A","B","C","uniform") for items in [[r for r in rows if r["group"]==g]]},
        "common_scopes":common_scopes(rows),"research_candidates":tasks,"next_round":plan,
        "targets_met":targets_met,"uniform_core_complete":uniform_complete,
        "budget":{"max_rounds":MAX_ROUNDS,"max_pairs":MAX_PAIRS,"max_pairs_per_round":MAX_PER_ROUND,
            "max_strategies_per_pair":MAX_STRATEGIES,"optimistic_missing_direction_lower_bound":lower,
            "lower_bound_includes_uniform_core":True,
            "cannot_meet_all_targets_with_remaining_new_pairs": lower>plan["remaining_unique_budget"]+len(plan["retry_candidates"])},
        "rec12d2_gate":report["rec12d2_gate"],
        "limitations":["Coverage is documentary; recovered is projection-qualified, not REC11-assessed.",
            "Station/date/type matching only identifies semantic review candidates; no duration sum.",
            "Group C is selective; all cities retain uniform outbound core triage.",
            "Research plan is not evidence or admission. No 2027 operation confirmed.",
            "No source calls from this audit. No policy, ranking or private plan changes."]}


def summary(report):
    return {"revision":report["revision"],"coverage":report["coverage"],"budget":report["budget"],
        "cities":[{k:v for k,v in row.items() if k!="destinations"} for row in report["rows"]],
        "candidate_pairs":len(report["research_candidates"]),
        "targets_met":report["targets_met"],"uniform_core_complete":report["uniform_core_complete"],
        "candidate_priorities":dict(Counter(t["priority"] for t in report["research_candidates"])),
        "next_round":{**report["next_round"],"retry_candidates":len(report["next_round"]["retry_candidates"])},
        "rec12d2_gate":{k:v for k,v in report["rec12d2_gate"].items() if k!="hypothesis_diagnostics"}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format",choices=("json","summary"),default="summary")
    parser.add_argument("--ledger",type=Path,help="Optional JSON list of documented external attempts")
    args=parser.parse_args()
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=Path(__file__).resolve().parents[1],text=True).strip()
    report=audit(run_audit(revision=revision,paris_mandatory=True),
                 json.loads(args.ledger.read_text()) if args.ledger else ())
    print(encode(summary(report) if args.format=="summary" else report))


if __name__=="__main__":
    main()
