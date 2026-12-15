"""Freeze derived public comparison and regional summary, not full GTFS feeds."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

REGIONAL_ID=16836807638
REGIONAL_SHA="7996eb1eb93267ee162aa34ceea87eca6fd7bc2aa33e2f82ab9f5e125d034c2e"
BASELINE="da1c903c2120fac6ed05bdd513ad420801261d38"


def build(public,regional_zip,baseline,head):
    if len(public["rows"])!=39 or len(public["pair_comparisons"])!=170 or public["destination_count"]!=68:
        raise ValueError("Incomplete public comparison")
    if hashlib.sha256(regional_zip.read_bytes()).hexdigest()!=REGIONAL_SHA:
        raise ValueError("Regional evidence hash mismatch")
    with zipfile.ZipFile(regional_zip) as z:
        if z.namelist()!=["base04b-regional-replay.json"]:
            raise ValueError("Unexpected regional archive")
        r=json.loads(z.read(z.namelist()[0]))
    if len(r["results"])!=10 or len(r["destination_ids"])!=68 or r["qualified_count"]!=0:
        raise ValueError("Invalid regional scope")
    regional={}
    for b,days in r["results"].items():
        regional[b]={}
        for day,v in days.items():
            regional[b][day]={"directions":{role:{**{k:x[k] for k in
                ("denominator","local_count","sampled","unknown","bands","mode_counts")},
                "paris_sample":x["destination_samples"].get("paris")}
                for role,x in v["directions"].items()},
                "paired_four_hours":v["paired_four_hours"],"paired_bands":v["paired_bands"],
                "paired_destination_ids":[p["destination_id"] for p in v["paired_samples"]]}
    public={k:v for k,v in public.items() if k!="elapsed_seconds"}
    result={"schema_version":1,"source_head":head,"baseline_commit":BASELINE,
            "independent_baseline_snapshot":baseline,"public_audit":public,
            "regional_replay":{"artifact_id":REGIONAL_ID,"zip_sha256":REGIONAL_SHA,
                "source_artifacts":r["source_artifacts"],"service_dates":r["service_dates"],
                "destination_ids":r["destination_ids"],"windows":r["windows"],"max_legs":r["max_legs"],
                "limitations":r["limitations"],"results":regional},
            "official_admission_count":0,"valid_for_2027":False,"return_verified":False}
    result["payload_sha256"]=hashlib.sha256(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--public",type=Path,required=True)
    p.add_argument("--regional",type=Path,required=True)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--head",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    report=build(json.loads(a.public.read_text()),a.regional,json.loads(a.baseline.read_text()),a.head)
    a.output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("BASE04B_AUDIT_DIGEST",report["payload_sha256"],flush=True)
