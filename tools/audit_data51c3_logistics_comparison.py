"""DATA51C3 offline public decision report, using the exact C2A matrix."""
import argparse
from collections import Counter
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
    return {"coverage":report["coverage"],"priorities":priorities,
        "profiles":profiles,"demonstration_bases":demo_ids,"demonstration_baskets":baskets,
        "recommended_bases":[r["base_id"] for r in rows if r["group"]=="A"],
        "promising_bases":[r["base_id"] for r in rows if r["group"]=="B"],
        "outsiders_with_advantages":outsiders,
        "decision":{"status":"compare_tradeoffs_before_economic_selection",
                    "shortlist":None,"new_research_authorized":False,
                    "reason":"Partial pairwise evidence supports concrete contrasts, not a universal ordering. Keep the candidates and compare same-scope logistics with housing in DATA51D."}}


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
