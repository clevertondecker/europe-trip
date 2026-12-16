"""Prepare expanded-week railway rows using the same strict REC06 captures.
The previous registry remains immutable. No automatic admission."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04e_week_registry import (
    FEEDS as FIRST_FEEDS, build_entry, validate_entry, index, choose, digest, direction_key, old_keys, require,
    DATE_SET, WINDOWS,
)
from tools.base04e_expanded_service_review import PINS, STATION_SET, TARGETS, read
from tools.base04e_normal_week import BASES
from rec06_base04e_weekly import _registry as first_registry

REVIEW_SHA = "9a3abdc2a0c73b413fbf0b1be69a8b50585ec4b75b48c64e7e66b718bda48319"
RUN = 49844464293
ARTIFACTS = {"sncf":17021364436,"fluo_integrated":17021127811}
FEEDS = {f:(v[0],v[1],RUN,ARTIFACTS[f]) for f,v in FIRST_FEEDS.items()}
SCOPE="base04e_expanded_weekly_candidate_registry_pending_admission"
SOURCE_HASH={f:v[1] for f,v in FEEDS.items()}


def prior_keys():
    return old_keys() | {direction_key(r) for r in first_registry()["records"]}


def load_review(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==REVIEW_SHA)
    with zipfile.ZipFile(path) as z:
        require(z.namelist()==["reviewed.json"])
        data=json.loads(z.read("reviewed.json"))
    require(data["source_hashes"]==SOURCE_HASH and data["artifact_hashes"]==PINS
            and data["admitted_count"]==0 and data["return_verified"] is False
            and data["independent_corroboration"] is False)
    keys=[(r["base_id"],r["destination_id"],r["service_date"]) for r in data["rows"]]
    require(len(keys)==len(set(keys)) and set(keys)=={(b,d,t) for b in BASES for d in TARGETS for t in DATE_SET})
    return data


def validate_registry(data):
    require(data["schema_version"]==1 and data["scope"]==SCOPE
            and data["review_zip_sha256"]==REVIEW_SHA and data["artifact_hashes"]==PINS
            and data["source_hashes"]==SOURCE_HASH and data["admitted_count"]==0
            and data["return_verified"] is False and data["valid_for_autumn_2027"] is False
            and data["independent_corroboration"] is False)
    require(data["payload_sha256"]==digest({k:v for k,v in data.items() if k!="payload_sha256"}))
    keys=[]
    for row in data["records"]:
        validate_entry(row,feeds=FEEDS,stations=STATION_SET,targets=TARGETS)
        keys.append(direction_key(row))
    require(keys==sorted(set(keys)) and not set(keys)&prior_keys())
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("sncf","fluo","review","output"):
        p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    reports={"sncf":read(a.sncf,"sncf"),"fluo_integrated":read(a.fluo,"fluo_integrated")}
    indexes={(f,d):index(r,d) for f,r in reports.items() for d in DATE_SET}
    review=load_review(a.review)
    records=[build_entry(row,reports,indexes,feeds=FEEDS,stations=STATION_SET,targets=TARGETS)
             for row in choose(review,prior_keys())]
    data={"schema_version":1,"scope":SCOPE,"review_zip_sha256":REVIEW_SHA,
        "artifact_hashes":PINS,"source_hashes":SOURCE_HASH,"records":records,"admitted_count":0,
        "valid_for_autumn_2027":False,"independent_corroboration":False,"return_verified":False}
    data["payload_sha256"]=digest(data)
    validate_registry(data)
    a.output.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_EXPANDED_REGISTRY",json.dumps({"records":len(records),
        "direct":sum(len(r["legs"])==1 for r in records),
        "composed":sum(len(r["legs"])>1 for r in records),"payload_sha256":data["payload_sha256"],
        "by_base":{b:{role:sorted(r["destination_id"] for r in records if r["base_id"]==b and r["direction"]==role)
                     for role in WINDOWS} for b in BASES}}),flush=True)


if __name__=="__main__":
    main()
