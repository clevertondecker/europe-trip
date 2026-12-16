"""Compare the frozen weekly outing outputs without equating two itineraries.
Research coverage only; common days are not independent corroboration."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

from tools.base04e_normal_week import BASES, DAYS, TARGETS

PINS = {
    "sncf": "cac68f9316ea8dce01c40696bf94e314d59f1fd4abea328724f497521d67812c",
    "fluo_integrated": "4c7426154c62ed56f597df67330712be9a76edf1c2451b3aff622d9196c9c12b",
}


def read(path, feed):
    if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[feed]:
        raise ValueError("Artifact digest mismatch")
    with zipfile.ZipFile(path) as z:
        if z.namelist() != ["pairs.json"]:
            raise ValueError("Unexpected archive entries")
        data = json.loads(z.read("pairs.json"))
    if data["feed"] != feed or data["admitted_count"] != 0:
        raise ValueError("Unexpected evidence")
    result = {}
    for row in data["rows"]:
        k = row["base_id"], row["destination_id"], row["service_date"]
        if k in result or not row["calendar_covered"]:
            raise ValueError("Duplicate row or uncovered calendar")
        result[k] = row
    if set(result) != {(b,d,t.isoformat()) for b in BASES for d in TARGETS for t in DAYS}:
        raise ValueError("Scope mismatch")
    return result


def signature(row):
    result = []
    for role in ("outbound","inbound"):
        legs = []
        for l in row["paired_sample"][role]["legs"]:
            m = re.search(r"OCESN(\d+)F", l["trip_id"])
            no = m[1].lstrip("0") if m else l["trip_id"]
            legs.append((no,l["origin_id"],l["destination_id"],
                         l["departure_seconds"],l["arrival_seconds"]))
        result.append(tuple(legs))
    return tuple(result)


def compare(left, right):
    a = {k for k,r in left.items() if r["paired_sample"]}
    b = {k for k,r in right.items() if r["paired_sample"]}
    both, either = a & b, a | b
    result = {}
    for base in BASES:
        u = {k for k in either if k[0] == base}
        c = {k for k in both if k[0] == base}
        result[base] = {"union":len(u),"distinct_destinations":len({k[1] for k in u}),
                        "intersection":len(c),"common_destinations":len({k[1] for k in c})}
    return {"union":len(either),"intersection":len(both),"by_base":result,
        "both_direct":sum(all(len(r["paired_sample"][role]["legs"])==1
                              for r in (left[k],right[k]) for role in ("outbound","inbound"))
                          for k in both),
        "selected_pair_exact_train_and_clock_signature":sum(signature(left[k])==signature(right[k])
                                                               for k in both)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sncf",type=Path,required=True)
    p.add_argument("--fluo",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    a=p.parse_args()
    l,r=read(a.sncf,"sncf"),read(a.fluo,"fluo_integrated")
    actual=compare(l,r)
    expected=json.loads(a.manifest.read_text(encoding="utf-8"))
    if actual != expected["coverage"]:
        raise ValueError("Manifest coverage mismatch")
    for feed, rows in (("sncf",l),("fluo_integrated",r)):
        for base in BASES:
            for dest in TARGETS:
                count=sum(bool(rows[base,dest,day.isoformat()]["paired_sample"]) for day in DAYS)
                if count != expected["paired_days_by_feed"][feed][base][dest]:
                    raise ValueError("Manifest destination coverage mismatch")
    print("BASE04E_WEEK_COVERAGE",json.dumps(actual),flush=True)


if __name__=="__main__":
    main()
