"""DATA51C3 offline public decision report, using the exact C2A matrix."""
import argparse
import json
import subprocess

from practical_trip_comparison_model import common_baskets, read_internal_evidence
from tools.audit_data51a_decision_readiness import run_audit, encode
from tools.audit_data51c1_directed_logistics import ROOT, DEFAULT_LEDGER
from tools.audit_data51c2a_practical_trip_readiness import audit


def public_report(report):
    rows=report["rows"]
    by_id={r["base_id"]:r for r in rows}
    priorities=report["priorities"]
    stable={(x["left"],x["right"]):x for x in report["stability"]}
    profiles=[]
    for row in rows:
        base=row["base_id"]
        advantages, disadvantages=[],[]
        for pair in report["comparisons"]:
            if base not in (pair["left"],pair["right"]):
                continue
            side="left" if base==pair["left"] else "right"
            other="right" if side=="left" else "left"
            stability=stable[pair["left"],pair["right"]]
            for key,target in ((side,advantages),(other,disadvantages)):
                for d in pair[key+"_advantages"]:
                    marker=[key,d["destination_id"],d["role"]]
                    target.append({**d,"peer":pair[other],
                        "mandatory":priorities[d["destination_id"]]=="must_visit",
                        "survives_bilateral_filter":marker not in stability["lost_by_scenario"]["bilateral_only"],
                        "survives_without_samples":marker not in stability["lost_by_scenario"]["without_samples"]})
        def examples(items):
            items=sorted(items,key=lambda x:(not x["mandatory"],not x["survives_without_samples"],
                not x["survives_bilateral_filter"],-abs(x["delta_minutes"]),x["destination_id"],x["peer"],x["role"]))
            distinct={}
            for d in items:
                distinct.setdefault(d["destination_id"],d)
            return list(distinct.values())[:3]
        profiles.append({"base_id":base,"group":row["group"],"coverage":row["coverage"],
            "advantages":examples(advantages),"disadvantages":examples(disadvantages),
            "local":[c["destination_id"] for c in row["destinations"] if c["state"]=="local"],
            "mandatory_missing_return":[c["destination_id"] for c in row["destinations"]
                if c["mandatory"] and c["state"]!="local" and c["inbound"]["state"]!="classified"]})
    # Illustrative comparison set, explicitly not chosen by an automatic ranking.
    demo_ids=[b for b in ("colmar","metz","mulhouse","strasbourg","selestat") if b in by_id]
    baskets=common_baskets([by_id[b] for b in demo_ids]) if len(demo_ids)>=2 else []
    # Keep all A/B and flag outsiders with a documented advantage. No exclusion
    # by missing coverage, and no final shortlist solely on partial pairwise evidence.
    outsiders=sorted({x["base_id"] for x in report["outsider_advantages"]})
    recommended={r["base_id"] for r in rows if r["group"]=="A"}
    mandatory={d for d,p in priorities.items() if p=="must_visit"}
    peer_tradeoffs=[]
    for c in report["comparisons"]:
        if not {c["left"],c["right"]} <= recommended:
            continue
        left,right=c["left"],c["right"]
        observed=set(c["mandatory_quantitative_ids"])
        evidence_stability=stable[left,right]
        def material(side):
            return [{"destination_id":d["destination_id"],"role":d["role"],
                     "delta_minutes":d["delta_minutes"],"semantics":d["semantics"],
                     "survives_bilateral_filter":[side,d["destination_id"],d["role"]] not in evidence_stability["lost_by_scenario"]["bilateral_only"],
                     "survives_without_samples":[side,d["destination_id"],d["role"]] not in evidence_stability["lost_by_scenario"]["without_samples"]}
                    for d in c[side+"_advantages"]]
        peer_tradeoffs.append({"left":left,"right":right,
            "mandatory_quantitative":sorted(observed),
            "mandatory_without_quantitative":sorted(mandatory-observed),
            "left_advantages":material("left"),"right_advantages":material("right"),
            "local_access":c["local_access"]})
    evidence_by_base={}
    for base in sorted(recommended):
        peers=[c for c in peer_tradeoffs if base in (c["left"],c["right"])]
        advantages=[]; disadvantages=[]; gaps=[]
        for c in peers:
            side="left" if c["left"]==base else "right"
            other="right" if side=="left" else "left"
            advantages.extend(x["destination_id"] for x in c[side+"_advantages"])
            disadvantages.extend(x["destination_id"] for x in c[other+"_advantages"])
            gaps.extend(c["mandatory_without_quantitative"])
        evidence_by_base[base]={"advantage_destinations":sorted(set(advantages)),
            "disadvantage_destinations":sorted(set(disadvantages)),
            "mandatory_with_comparison_gaps":sorted(set(gaps)),
            "peers_with_two_mandatory_comparable":sum(len(c["mandatory_quantitative"])>=2 for c in peers)}
    has_tradeoffs=any(c["left_advantages"] or c["right_advantages"] for c in peer_tradeoffs)
    conflicting=sum(bool(c["left_advantages"] and c["right_advantages"]) for c in peer_tradeoffs)
    missing=sum(bool(c["mandatory_without_quantitative"]) for c in peer_tradeoffs)
    decision={"status":"compare_tradeoffs_before_economic_selection" if has_tradeoffs else "inconclusive",
              "shortlist":None,"new_research_authorized":False,
              "recommended_retained":sorted(recommended),
              "peer_pairs":len(peer_tradeoffs),"pairs_with_advantages_both_ways":conflicting,
              "pairs_with_mandatory_gaps":missing,"evidence_by_base":evidence_by_base,
              "reason":(f"{conflicting}/{len(peer_tradeoffs)} recommended pairs have material contrasts both ways; "
                        f"{missing}/{len(peer_tradeoffs)} lack a quantitative reference for at least one mandatory destination. "
                        "Retain candidates; compare documented tradeoffs with housing, rather than force a universal order.")}
    return {"coverage":report["coverage"],"priorities":priorities,
        "profiles":profiles,"demonstration_bases":demo_ids,"demonstration_baskets":baskets,
        "recommended_bases":[r["base_id"] for r in rows if r["group"]=="A"],
        "promising_bases":[r["base_id"] for r in rows if r["group"]=="B"],
        "outsiders_with_advantages":outsiders,
        "peer_tradeoffs":peer_tradeoffs,"decision":decision}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-scope",action="store_true")
    args=parser.parse_args()
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    selected,contexts=read_internal_evidence()
    ledger=json.loads(DEFAULT_LEDGER.read_text(encoding="utf-8"))
    report=audit(run_audit(revision=revision,paris_mandatory=not args.original_scope),
                 selected=selected,contexts=contexts,ledger=ledger)
    print(encode(public_report(report)))


if __name__=="__main__":
    main()
