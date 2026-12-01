"""DATA41A: read-only research queue using the live catalog projection."""
import argparse
import datetime as dt
import json
from pathlib import Path
from tools.audit_data40a_catalog import measure
from tools.data40c_low_coverage_scan import scan, scope

def plan(report, goal=30, limit=4):
    if not 1 <= goal <= report["destination_count"] or limit < 1:
        raise ValueError("invalid research target")
    ranked = sorted((b for b in report["bases"] if b["usable"] < goal),
                    key=lambda b: (b["usable"], b["id"]))
    selected = ranked[:limit]
    targets = {b["id"] for b in selected}
    priority = {d["id"] for d in report["destinations"] if d["priority"]}
    pairs = scope(report, targets)
    queue = sorted(pairs, key=lambda p: (p[1] not in priority, p[0], p[1]))
    return {"goal": goal, "selected": selected, "all_below_goal": ranked,
            "remaining_to_goal": sum(goal-b["usable"] for b in selected),
            "candidate_queue": queue, "priority_queue": [p for p in queue if p[1] in priority],
            "promotion_count": 0}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed", choices=["sncf", "swiss", "flix", "luxembourg",
                                           "germany_long", "germany_regional"])
    parser.add_argument("--day", type=dt.date.fromisoformat)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    baseline = measure()
    result = plan(baseline)
    print("DATA41A_BASELINE", json.dumps({k:v for k,v in baseline.items() if k not in ("pairs","destinations")}, ensure_ascii=False))
    print("DATA41A_PLAN", json.dumps(result, ensure_ascii=False))
    if args.feed:
        if args.day is None:
            parser.error("--day required with --feed")
        result["scan"] = scan(args.feed, args.day, baseline=baseline,
                              target_bases={b["id"] for b in result["selected"]})
        print("DATA41A_SCAN", json.dumps({k:v for k,v in result["scan"].items() if k not in ("candidates","station_inventory","scope")}, ensure_ascii=False))
        for c in result["scan"]["candidates"]:
            print("DATA41A_CANDIDATE", json.dumps(c, ensure_ascii=False))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    main()
