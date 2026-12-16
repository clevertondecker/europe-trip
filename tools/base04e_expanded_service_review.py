"""Recheck expanded weekly railway samples on the two frozen publications.

Only exact UIC/parent bindings observed in both archives enter this replay.
No changes to the original ten-destination registry or to REC10.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
from tools.base04e_week_service_review import STATIONS, SOURCE_HASH, search
from tools.base04e_normal_week import BASES, DAYS, HUBS

PINS={
    "sncf":"cd8b3d1627c337e6a7e2ea20e2d04271e2c4703d43f40aff634709bf0712576a",
    "fluo_integrated":"b9ab6f908495315d64f0aa19c2e3d7fad23f448ac71966d04f5ed2dcf9cd8ae3",
}
ADDITIONS={
    "belfort":("87184002","ST:151804","Belfort-Ville","47.633278","6.854053"),
    "nancy":("87141002","ST:6374","Nancy","48.689857","6.174579"),
    "metz":("87192039","ST:7334","Metz","49.109466","6.177052"),
    "luxembourg":("82001000","ST:171902","Luxembourg","49.599722","6.134722"),
    "freiburg":("80143503","ST:155791","Freiburg (Breisgau) Hbf","47.9979","7.8416"),
}
TARGETS=("belfort","nancy","metz","luxembourg","freiburg")
STATION_SET={**STATIONS,**ADDITIONS}
TERMINALS={d:d for d in TARGETS}
TRANSFER_HUBS=HUBS|{"belfort","nancy","metz","luxembourg","offenburg","freiburg"}


def read(path,feed):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PINS[feed]:
        raise ValueError("Unexpected expanded artifact digest")
    with zipfile.ZipFile(path) as z:
        data=json.loads(z.read("raw.json"))
    if (data["feed"]!=feed or data["sha256"]!=SOURCE_HASH[feed]
        or data["promotion_count"]!=0 or data["valid_for_2027"] is not False
        or [d["service_date"] for d in data["days"]]!=[d.isoformat() for d in DAYS]):
        raise ValueError("Invalid expanded source")
    return data


def replay(s,f):
    records=[]; diagnostics=[]
    for a,b in zip(s["days"],f["days"]):
        if a["service_date"]!=b["service_date"] or not all(
            x["calendar"]["date_covered"] and x["calendar"]["active_services"] and x["utc_offset_seconds"]==3600
            for x in (a,b)):
            raise ValueError("Missing aligned calendar")
        rows,diag=search(a,b,stations=STATION_SET,targets=TARGETS,terminals=TERMINALS,
                        hubs=TRANSFER_HUBS,max_legs=3,regional_limit=180)
        records.extend(rows)
        diagnostics.append({"date":a["service_date"],**diag})
    return {"schema_version":1,"source_hashes":SOURCE_HASH,"artifact_hashes":PINS,
            "rows":records,"diagnostics":diagnostics,"admitted_count":0,
            "independent_corroboration":False,"return_verified":False,"valid_for_autumn_2027":False}


def summary(result):
    rows=result["rows"]
    return {b:{d:{
        "out_min":min((r["directions"]["outbound"]["duration_seconds"]//60 for r in rows
                    if r["base_id"]==b and r["destination_id"]==d and r["directions"]["outbound"]),default=None),
        "in_min":min((r["directions"]["inbound"]["duration_seconds"]//60 for r in rows
                    if r["base_id"]==b and r["destination_id"]==d and r["directions"]["inbound"]),default=None),
        "paired_days_180":sum(r["base_id"]==b and r["destination_id"]==d and r["paired_sample"] is not None for r in rows)
        } for d in TARGETS} for b in BASES}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("sncf","fluo","output"):
        p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    data=replay(read(a.sncf,"sncf"),read(a.fluo,"fluo_integrated"))
    a.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04E_EXPANDED_REVIEW",json.dumps(summary(data),ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
