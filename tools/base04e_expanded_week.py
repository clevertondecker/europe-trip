"""Screen the remaining common 20 priority destinations in the normal week.

The original ten remain frozen. One official download per selected feed,
no Transitous, no change to the candidate REC06 registry.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from tools.base04e_normal_week import BASES, DAYS, TARGETS as FIRST, HUBS, scan
from tools.base04e_gap_inventory import PRIORITY
from tools.base04a_corridor_compose import compose_day, effective_rail
from tools.base04a_corridor_scan import DESTINATION_PROXIES
from tools.base04e_normal_week import pair_samples

TARGETS = tuple(d for d in PRIORITY if d not in FIRST)
EXPANDED_HUBS = HUBS | {"belfort","nancy","metz","luxembourg","kehl","offenburg",
                       "freiburg","karlsruhe","basel_bad_bf","bern","spiez",
                       "interlaken_ost","zurich","ettelbruck"}
SCOPE = {"base_ids":list(BASES),"destination_ids":list(TARGETS)}
FEEDS = ("sncf","fluo_integrated")
WINDOWS = (("outbound",(6*3600,9*3600)),("outbound",(9*3600,12*3600)),
           ("inbound",(15*3600,18*3600)),("inbound",(18*3600,23*3600)))


def proxy(s):
    return DESTINATION_PROXIES.get(s,s)


def summarize(report):
    feed=report["feed"]
    inventory={r["identity"] for r in report["endpoint_inventory"]}
    mapped={proxy(x) for x in inventory}
    rows=[]
    for sample in report["days"]:
        day=sample["service_date"]
        covered=bool(sample["calendar"]["date_covered"] and sample["calendar"]["active_services"])
        candidates=[]
        if covered and sample["segments"]:
            for role,window in WINDOWS:
                res=compose_day({feed:report},SCOPE,day,max_legs=4,windows={role:window})
                candidates.extend(dict(c,rail_only=all(effective_rail(l) for l in c["legs"]))
                                  for c in res["candidates"])
        for b in BASES:
            for d in TARGETS:
                pool=[c for c in candidates if c["base_id"]==b and c["destination_id"]==d
                      and c["legs"][-1]["arrival_seconds"]<86400]
                a=[c for c in pool if c["direction"]=="outbound"]
                z=[c for c in pool if c["direction"]=="inbound"]
                # Keep the 90-minute regional metric; a second 180-minute
                # exploratory indicator is not a new REC10 gate.
                p90=pair_samples(a,z,90*60)
                p180=pair_samples(a,z,180*60)
                status=("calendar_not_covered" if not covered else "terminal_unmapped" if b not in inventory or d not in mapped
                        else "bounded_samples" if pool else "no_sample")
                rows.append({"base_id":b,"destination_id":d,"service_date":day,
                    "status":status,"base_mapped":b in inventory,"destination_mapped":d in mapped,
                    "calendar_covered":covered,
                    "directions":{"outbound":a,"inbound":z},
                    "paired_90_stay_seconds":p90[0] if p90 else None,
                    "paired_180_stay_seconds":p180[0] if p180 else None})
        print("BASE04E_EXPANDED_DAY",json.dumps({"feed":feed,"date":day,"calendar_covered":covered,
            "segments":len(sample["segments"]),"candidates":len(candidates)}),flush=True)
    if len(rows)!=len(BASES)*len(TARGETS)*len(DAYS):
        raise ValueError("Unexpected scope")
    return {"schema_version":1,"feed":feed,"source_sha256":report["sha256"],
            "scope":SCOPE,"rows":rows,"admitted_count":0,"valid_for_2027":False,
            "return_verified":False,"independent_corroboration":False,
            "limitations":["Bounded best sample per window, up to four legs.",
                           "No cross-feed joins, no automatic identity equivalence.",
                           "Calendar coverage is not evidence that every service operates.",
                           "Last mile and mixed-mode hypotheses require review."]}


def counts(result):
    rows=result["rows"]
    return {"feed":result["feed"],"sha256":result["source_sha256"],
        "destinations":len(TARGETS),"status":dict(Counter(r["status"] for r in rows)),
        "by_base":{b:{"outbound":sorted({r["destination_id"] for r in rows if r["base_id"]==b and r["directions"]["outbound"]}),
            "inbound":sorted({r["destination_id"] for r in rows if r["base_id"]==b and r["directions"]["inbound"]}),
            "paired_90":sorted({r["destination_id"] for r in rows if r["base_id"]==b and r["paired_90_stay_seconds"] is not None}),
            "paired_180":sorted({r["destination_id"] for r in rows if r["base_id"]==b and r["paired_180_stay_seconds"] is not None}),
            "unmapped":sorted({r["destination_id"] for r in rows if r["base_id"]==b and not r["destination_mapped"]})}
            for b in BASES}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=FEEDS,required=True)
    p.add_argument("--output-dir",type=Path,required=True)
    a=p.parse_args()
    a.output_dir.mkdir(parents=True,exist_ok=True)
    raw=scan(a.feed,targets=TARGETS,hubs=EXPANDED_HUBS)
    (a.output_dir/"raw.json").write_text(json.dumps(raw,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    result=summarize(raw)
    (a.output_dir/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04E_EXPANDED",json.dumps(counts(result),ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
