"""Research-only paired dated outing metrics, never verified returns.

Exact terminal IDs only; a different provider's station ID or a different
terminal is not automatically equivalent. The retained sample set is not
an exhaustive itinerary search. Four hours is an editorial screening rule.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

BAD={"last_mile_unresolved","published_mode_conflict","rail_interchange_mode_conflict",
     "interior_station_revisit"}
MIN_VISIT=4*3600
SHORT=90*60


def usable(row,day):
    return [o for o in row["source_observations"]
            if o["service_date"]==day and not BAD.intersection(o["flags"])]


def pair_samples(outbound,inbound):
    pairs=[]
    for a in outbound:
        for b in inbound:
            stay=b["departure_seconds"]-a["arrival_seconds"]
            if (stay>=MIN_VISIT and b["arrival_seconds"]<86400
                and a.get("destination_feed") is not None
                and a.get("origin_feed") is not None
                and (a["destination_feed"],a["destination_stop_id"])==(b.get("origin_feed"),b["origin_stop_id"])
                and (a["origin_feed"],a["origin_stop_id"])==(b.get("destination_feed"),b["destination_stop_id"])):
                pairs.append((a,b,stay))
    return pairs


def summarize(ledger):
    scope=ledger["scope"]
    rows={(r["base_id"],r["destination_id"],r["direction"]):r for r in ledger["rows"]}
    expected={(b,d,r) for b in scope["base_ids"] for d in scope["destination_ids"] for r in scope["directions"]}
    if len(rows)!=len(ledger["rows"]) or set(rows)!=expected or ledger["qualified_count"]!=0:
        raise ValueError("Ledger scope or qualification mismatch")
    days=next(iter(rows.values()))["composition_attempted_dates"]
    result={}
    for base in scope["base_ids"]:
        by_day={}
        for day in days:
            both=[]; paired=[]; short=[]
            for dest in scope["destination_ids"]:
                a=usable(rows[base,dest,"outbound"],day)
                b=usable(rows[base,dest,"inbound"],day)
                if a and b:
                    both.append(dest)
                pairs=pair_samples(a,b)
                if pairs:
                    paired.append(dest)
                if any(max(x["duration_seconds"],y["duration_seconds"])<=SHORT for x,y,_ in pairs):
                    short.append(dest)
            by_day[day]={"both_directions":both,"paired_four_hours_same_terminal":paired,
                         "paired_four_hours_both_legs_le_90_min":short}
        result[base]=by_day
    return {"schema_version":1,"composition_artifact_id":ledger["composition_artifact_id"],
            "minimum_visit_seconds":MIN_VISIT,"max_short_leg_seconds":SHORT,
            "status":"preliminary_paired_samples_only","return_verified":False,
            "valid_for_2027":False,"promotion_count":0,"by_base":result,
            "limitations":["Same service date, exact feed-scoped stop IDs at destination and base, return arrives before midnight.",
                "No actual operation, guaranteed return or exhaustive route search.",
                "A missing pairing can reflect selected fastest samples, differing feed IDs or a different terminal.",
                "Four hours and 90 minutes are screening assumptions, not official ranking."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ledger",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    result=summarize(json.loads(args.ledger.read_text(encoding="utf-8")))
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04A_PAIRED",json.dumps({b:{d:{k:len(v) for k,v in stats.items()}
                 for d,stats in days.items()} for b,days in result["by_base"].items()}),flush=True)


if __name__=="__main__":
    main()
