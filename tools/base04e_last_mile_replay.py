"""Compose coherent Fluo village and Luxembourg/Vianden research journeys."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04e_normal_week import BASES, DAYS
from tools.base04e_last_mile_week import VILLAGES
from tools.base04e_german_replay import WINDOWS, covered, pair_record
from tools.base04a_corridor_compose import compose_day, effective_rail

LU_ID = 17030506154
LU_ZIP_SHA = "4245a2f760dcc6403c7a7d74ed10c48a75a07cebc89ec5100060d7524785b139"
LU_SHA = "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1"
DATES = [d.isoformat() for d in DAYS]
TARGETS = sorted(VILLAGES | {"luxembourg", "vianden"})


def validate(report, feed):
    if (report["feed"] != feed or report["promotion_count"] != 0
        or report["valid_for_2027"] is not False or report["return_verified"] is not False
        or [d["service_date"] for d in report["days"]] != DATES
        or len(report["sha256"]) != 64):
        raise ValueError("Invalid dated research artifact")


def read_lu(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != LU_ZIP_SHA:
        raise ValueError("Unexpected Luxembourg artifact")
    with zipfile.ZipFile(path) as z:
        if z.namelist() != ["raw.json"]:
            raise ValueError("Unexpected ZIP entries")
        data = json.loads(z.read("raw.json"))
    validate(data, "lu")
    if data["sha256"] != LU_SHA:
        raise ValueError("Unexpected Luxembourg edition")
    return data


def permitted(feed, segment):
    leg = segment["legs"][0]
    a, b = segment["base_id"], segment["destination_id"]
    endpoints = {a, b}
    if effective_rail(leg):
        return True
    route = leg.get("route_short_name")
    if feed == "lu":
        return endpoints == {"ettelbruck", "vianden"} and route in ("180", "181") and leg["route_type"] == "3"
    if endpoints == {"chatenois", "selestat"}:
        return route == "P811" and leg["route_type"] == "3"
    village_routes = {"eguisheim": "830", "kaysersberg": "813", "riquewihr": "816"}
    return any(endpoints == {"colmar", village} and route == line
               and leg["route_type"] in ("3", "204") for village, line in village_routes.items())


def filtered(report):
    # Keep original endpoint/transfer rows; remove unreviewed nonrail legs
    # before routing so a faster unreviewed coach cannot suppress rail.
    return dict(report, days=[dict(d,segments=[s for s in d["segments"]
                        if permitted(report["feed"],s)]) for d in report["days"]])


def replay(fluo, lu):
    validate(fluo, "fluo_integrated")
    validate(lu, "lu")
    if not set(BASES) <= {s["identity"] for s in fluo["endpoint_inventory"]}:
        raise ValueError("Incomplete base inventory in full-chain capture")
    fluo, lu = filtered(fluo), filtered(lu)
    records = []
    for day in DATES:
        for dest in TARGETS:
            reports = {"fluo_integrated":fluo}
            if dest == "vianden":
                reports["lu"] = lu
            validity = {f:covered(r,day) for f,r in reports.items()}
            pool, extrema = [], {5400:[],10800:[],14400:[]}
            if all(validity.values()):
                for role,window in WINDOWS:
                    data = compose_day(reports, {"base_ids":list(BASES),"destination_ids":[dest]},
                        day, focus=dest, max_legs=6 if dest == "vianden" else 4,
                        windows={role:window}, pair_limits=tuple(extrema))
                    pool.extend(c for c in data["candidates"] if c["legs"][-1]["arrival_seconds"] < 86400)
                    for item in data["paired_extremes"]:
                        extrema[item["limit_seconds"]].append(item["candidate"])
            for base in BASES:
                def select(items,role):
                    return [c for c in items if c["base_id"]==base and c["direction"]==role]
                a,b = select(pool,"outbound"),select(pool,"inbound")
                pairs = {str(n//60):pair_record(a+select(xs,"outbound"),b+select(xs,"inbound"),n)
                         for n,xs in extrema.items()}
                records.append({"base_id":base,"destination_id":dest,"service_date":day,
                    "calendar_by_feed":validity,"directions":{"outbound":a,"inbound":b},
                    "paired":pairs,"status":"calendar_not_covered" if not all(validity.values())
                        else "bounded_samples" if a or b else "no_sample"})
    return {"schema_version":1,"source_hashes":{"fluo_integrated":fluo["sha256"],"lu":lu["sha256"]},
        "lu_artifact":LU_ID,"rows":records,"admitted_count":0,"return_verified":False,
        "valid_for_2027":False,"limitations":["Bounded search, physical interchange hypotheses.",
        "Unreviewed coach/seasonal services omitted; absence of sample is not absence of service.",
        "Exact reversed terminals, four-hour stay; no independent corroboration."]}


def summary(result):
    return {b:{d:{
        **{role+"_min":min((c["duration_seconds"]//60 for r in result["rows"]
              if r["base_id"]==b and r["destination_id"]==d
              for c in r["directions"][role]),default=None) for role in ("outbound","inbound")},
        **{f"paired_{limit}_days":sum(r["paired"][str(limit)] is not None for r in result["rows"]
            if r["base_id"]==b and r["destination_id"]==d) for limit in (90,180,240)}
        } for d in TARGETS} for b in BASES}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("fluo","lu","output"):
        p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    result=replay(json.loads(a.fluo.read_text(encoding="utf-8")),read_lu(a.lu))
    a.output.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_LAST_MILE_REPLAY",json.dumps(summary(result),ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
