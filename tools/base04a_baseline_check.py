"""Compare unchanged production research snapshots and report comparable coverage.

Only public catalog data. No user wishlist/plan, no ranking, no projection
of preliminary BASE04A records into REC06. Historical registry rows and
new GTFS candidates are not interchangeable.
"""
import argparse
from collections import Counter
from datetime import time
import hashlib
import json
from pathlib import Path
SCOPE=Path(__file__).resolve().parents[1]/"docs/audits/base04a_scope_2026_12.json"
WINDOWS={"outbound":(21600,43200),"inbound":(54000,79200)}

DAYS={"2026-12-19","2026-12-20","2026-12-22"}
BASELINE="9f925cf169d14da0d9c8f760c02ce244fbfb5141"


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,
        separators=(",",":")).encode()).hexdigest()


def capture_snapshot(scope):
    from base_research_expanded_model import load_research,load_rail
    from trip01_supplemental_discovery import build_exploration_discovery
    from rec06_base_research_model import load_rec06,source_crosscheck_pending
    from base_scenario_model import base_options
    from destination_identity import canonical_destination_id
    research=load_research(include_candidates=True)
    discovery=build_exploration_discovery()
    overlay=load_rec06()
    options=base_options(include_candidates=True)
    bases=set(scope["existing_base_ids"])
    destinations=set(scope["destination_ids"])
    candidates=set(scope["base_ids"])
    live_bases={canonical_destination_id(r["id"]) for r in research["cities"]}
    live_destinations={canonical_destination_id(r["id"]) for r in discovery["destinations"]}
    leaked=candidates & {canonical_destination_id(r["id"]) for r in options}
    if live_bases!=bases or live_destinations!=destinations or leaked:
        raise ValueError(f"Production scope changed: base missing={bases-live_bases}, extra={live_bases-bases}; destinations missing={destinations-live_destinations}, extra={live_destinations-destinations}; leaked={leaked}")
    routes=[row for _,row in sorted(overlay["by_pair"].items())]
    per_base={b:{"official_reference_rows":Counter(),"dated_same_window":[],
                 "references_without_equivalent_sample":0} for b in sorted(bases)}
    for r in routes:
        direction="inbound" if r.get("direction_scope")=="destination_to_base" else "outbound"
        b,d=(r["destination_id"],r["base_id"]) if direction=="inbound" else (r["base_id"],r["destination_id"])
        b,d=canonical_destination_id(b),canonical_destination_id(d)
        if b not in bases or d not in destinations or b==d:
            continue
        if r["mode"] not in ("rail","multimodal") or source_crosscheck_pending(r):
            per_base[b]["official_reference_rows"]["noncomparable_or_pending"]+=1
            continue
        per_base[b]["official_reference_rows"][direction]+=1
        sample=r.get("service_sample") or {}
        if r.get("service_date") not in DAYS or sample.get("date")!=r["service_date"]:
            per_base[b]["references_without_equivalent_sample"]+=1
            continue
        try:
            t=time.fromisoformat(sample["departure_local"])
            dep=t.hour*3600+t.minute*60+t.second
        except (KeyError,ValueError,TypeError):
            per_base[b]["references_without_equivalent_sample"]+=1
            continue
        if not WINDOWS[direction][0]<=dep<WINDOWS[direction][1]:
            per_base[b]["references_without_equivalent_sample"]+=1
            continue
        # Same date and departure window only. No exact stop-ID or same-day
        # pairing is inferred from REC06's display labels.
        per_base[b]["dated_same_window"].append({"destination_id":d,"direction":direction,
            "service_date":r["service_date"],"duration_min":r["duration_min"],
            "mode":r["mode"],"kind":r["kind"]})
    canonical={"research":research,"rail":load_rail(),"discovery":discovery,
               "base_options":options,"rec06":{"routes":routes,"housing":overlay["housing"],"urban":overlay["urban"]}}
    return {"base_count":len(bases),"destination_count":len(destinations),
            "production_digests":{k:digest(v) for k,v in canonical.items()},
            "existing_base_reference_coverage":per_base,
            "limits":["Reference counts are not the full production routing projection.",
                      "Dated same-window references are not equivalent stop-ID paired outings.",
                      "No comparison ranking between unlike evidence qualities."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--compare",type=Path)
    args=p.parse_args()
    scope=json.loads(SCOPE.read_text(encoding="utf-8"))
    result=capture_snapshot(scope)
    if args.compare:
        before=json.loads(args.compare.read_text(encoding="utf-8"))
        if before!=result:
            raise ValueError("Production snapshot regression")
        result["baseline_identical"]=True
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04A_BASELINE",json.dumps({"base_count":result["base_count"],
        "destination_count":result["destination_count"],"baseline_identical":result.get("baseline_identical"),
        "reference_rows":sum(sum(v["official_reference_rows"].values()) for v in result["existing_base_reference_coverage"].values()),
        "dated_same_window":sum(len(v["dated_same_window"]) for v in result["existing_base_reference_coverage"].values())}),flush=True)


if __name__=="__main__":
    main()
