"""Offline evidence triage for the 150 priority base/destination pairs.

Separate REC10 coverage from additional bounded samples. No route admission,
no changes to ranking, no source download or inferred return.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04e_gap_inventory import PRIORITY, BASELINE
from tools.base04e_normal_week import BASES, pair_samples
from tools.base04e_international_week import GERMAN, SWISS

PINS = {
    "rec10": (17027167926, "b11766fa1dfeacbbbb72f196688589e980446092027c31e4f62321c7363bb322", "rec10-delta.json"),
    "german_week_fluo": (17029995016, "9d28aa44014223347d4ac3685b1636f9c5117486a5644584460cc0645e9494e8", "replay.json"),
    "german_week_sncf": (17028119136, "5d0b99fc3c3ffe163a0e05f34754284a16d1645eda29fd445f630c9d114c8be5", "replay.json"),
    "german_weekend_fluo": (17031757292, "8a5520635a951cb8548bbdaf1d2e699d45312b42aba48ebf1f657dea3e26f8d6", "replay.json"),
    "german_weekend_sncf": (17031227617, "533fc7bbed7edda637ac431bf1da3b8b61bc0dcbaf034ccbb264ee0c7c681c5b", "replay.json"),
    "swiss_sncf": (17030125608, "13d1927ac282eed3d1db3c431c08c6e83ffe83ec5eaee23c26365e8bfdd52118", "replay.json"),
    "swiss_fluo": (17028782340, "1dc5651998da06c49f5a383294550cf025660a8cafb79019c9a7f764f9441611", "replay.json"),
    "last_mile": (17031065888, "51b3d711f6f577fcaa725f6d07eb09179437ecc216c27577064376ce7234059c", "replay.json"),
}
WEEK = tuple("2027-01-%02d" % d for d in range(11,18))
WEEKEND = ("2027-01-09","2027-01-10","2027-01-16","2027-01-17")
LOCAL = ("eguisheim","kaysersberg","riquewihr","haut_koenigsbourg","luxembourg","vianden")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(directory, key):
    artifact, digest, entry = PINS[key]
    path = directory / (key+".zip")
    require(hashlib.sha256(path.read_bytes()).hexdigest()==digest, "Unreviewed archive: "+key)
    with zipfile.ZipFile(path) as z:
        require(entry in z.namelist(), "Missing artifact entry: "+key)
        return json.loads(z.read(entry))


def scope(key):
    if key.startswith("german"):
        return GERMAN, WEEKEND if "weekend" in key else WEEK
    if key.startswith("swiss"):
        return SWISS, WEEK
    return LOCAL, WEEK


def check_pair(row, pair, limit):
    if pair is None:
        return
    a,z=pair["outbound"],pair["inbound"]
    for role,c in (("outbound",a),("inbound",z)):
        require((c["base_id"],c["destination_id"],c["service_date"],c["direction"]) ==
                (row["base_id"],row["destination_id"],row["service_date"],role), "Pair identity mismatch")
        require(c["promoted"] is False and c["return_verified"] is False
                and c["valid_for_2027"] is False, "Unexpected admission")
    p=pair_samples([a],[z],limit*60)
    require(p is not None and p[0]==pair["stay_seconds"], "Invalid dated pair")


def index(key, data):
    require(data["admitted_count"]==0 and data["return_verified"] is False
            and data["valid_for_2027"] is False, "Research only")
    destinations,dates=scope(key)
    expected={(b,d,t) for b in BASES for d in destinations for t in dates}
    seen=set()
    out={}
    for row in data["rows"]:
        b,d,t=(row[k] for k in ("base_id","destination_id","service_date"))
        require((b,d,t) in expected and (b,d,t) not in seen, "Duplicate or foreign research row")
        seen.add((b,d,t))
        complete=all(row["calendar_by_feed"].values())
        roles=row["directions"]
        require(set(roles)=={"outbound","inbound"}, "Unexpected directions")
        for role,candidates in roles.items():
            for c in candidates:
                require((c["base_id"],c["destination_id"],c["service_date"],c["direction"])==(b,d,t,role)
                        and not c["promoted"] and not c["return_verified"] and not c["valid_for_2027"],
                        "Invalid directional candidate")
        pairs=row.get("paired",{"180":row.get("paired_180"),"240":row.get("paired_240")})
        for n,p in pairs.items():
            check_pair(row,p,int(n))
        require(complete or not (any(roles.values()) or any(pairs.values())), "Uncovered calendar has evidence")
        out.setdefault((b,d),[]).append({"artifact_id":PINS[key][0],"source":key,"date":t,
            "calendar_covered":complete,"status":row["status"],
            "directions":{r:bool(v) or any(p is not None for p in pairs.values()) for r,v in roles.items()},
            "paired_minutes":[int(n) for n,p in pairs.items() if p is not None]})
    require(seen==expected,"Incomplete research scope: "+key)
    return out


def classify(assessed, samples):
    if assessed:
        return "already_rec10_assessed"
    if not samples:
        return "outside_new_replay_scope"
    if any(s["paired_minutes"] for s in samples):
        return "paired_sample_requires_source_admission_review"
    if any(all(s["directions"].values()) for s in samples):
        return "bidirectional_samples_no_compatible_pair"
    if any(any(s["directions"].values()) for s in samples):
        return "directional_samples_only"
    if any(s["calendar_covered"] for s in samples):
        return "covered_no_bounded_sample"
    return "calendar_not_covered"


def report(directory):
    delta=read(directory,"rec10")
    require(delta["priority"]["destinations"]==30 and delta["priority"]["existing_subset_parity"] is True,
            "Invalid REC10 baseline")
    indexes={k:index(k,read(directory,k)) for k in PINS if k!="rec10"}
    result={}
    for b in BASES:
        rec=delta["priority"]["rows"][b]
        remaining=set(rec["remaining_unassessed_ids"])
        require(remaining<=set(PRIORITY) and len(remaining)==30-rec["after"]["assessed"]["numerator"]
                and rec["before"]["assessed"]["numerator"]==BASELINE[b], "REC10 scope mismatch")
        rows=[]
        for d in PRIORITY:
            samples=[s for i in indexes.values() for s in i.get((b,d),[])]
            assessed=d not in remaining
            rows.append({"destination_id":d,"rec10_assessed":assessed,
                "classification":classify(assessed,samples),
                "paired_dates_by_limit":{str(n):sorted({s["date"] for s in samples if n in s["paired_minutes"]})
                                          for n in (90,180,240)},
                "samples":samples})
        counts={c:sum(r["classification"]==c for r in rows) for c in sorted({r["classification"] for r in rows})}
        result[b]={"rec10_assessed":30-len(remaining),"counts":counts,"rows":rows}
    return {"schema_version":1,"priority_count":30,"base_count":5,"rows":result,
        "artifacts":{k:{"id":v[0],"sha256":v[1]} for k,v in PINS.items()},
        "new_admissions":0,"valid_for_2027":False,"existing_subset_parity":True,
        "limitations":["Different replay variants are not independent votes.",
        "Outside new replay scope does not mean unresearched; consult earlier BASE04E/BASE04A evidence.",
        "Paired dates are a union of explicit samples, not a confirmed frequency or minimum.",
        "Remaining admission requires original source rows, identity, mode and transfer review."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    data=report(a.inputs)
    a.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04E_ADMISSION_TRIAGE",json.dumps({b:r["counts"] for b,r in data["rows"].items()},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
