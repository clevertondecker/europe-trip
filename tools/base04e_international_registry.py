"""Deduplicate six immutable documentary reviews without combining their legs."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
from collections import defaultdict

from tools.base04e_week_registry import digest
from tools.base04e_normal_week import pair_samples
from tools.base04a_corridor_compose import effective_rail

PINS={
 "german_week_sncf":(17038295888,"4555427d9e5af3fa9939c29c2ae37d0d3e70577792d49f97f6e6e5f0afb636ff","67f6a2a1bb2830ae4586a2175652953ef5491ccddcd9f35e87791168b5b8157a"),
 "german_week_fluo":(17036898100,"6664ad128c5ada4f6611bd451a6cd8e6ca1d2f756a7d4a14e4e21f53ed6cbf03","cbcf94a6b58062523514088dd2b112f54ce324a536ad7f1c67239232032f0a98"),
 "german_weekend_sncf":(17038535291,"97ea1be08b0e2d5d773c8687e8c05bc652e86c4ec2bff2ef3e69e668846ec6d6","c8352b6e247fc4c91a8cf1eda70b7b18d000f9debe021b3f62c6ed129248d729"),
 "german_weekend_fluo":(17037556882,"f14856f9bb1432f7d32ba0722942edee0a1e7f969a25ccf1d769b40f416adc76","d3a902edf37436e8107b98821da638db57e220d99f0f5ccc0ee306422fbb2204"),
 "swiss_sncf":(17038650060,"f836e9c55568bdf169661338315186c1889534a972d3a2392c3298c46d00dfbf","fed40b5628b70809c736c25b44c009fd4bdcbfaf5cf5439444d0876aeb8364fb"),
 "swiss_fluo":(17037642862,"eedf2109c4b6c5402f11be285d3225e9e6f1433ef9a49d03db9dd25ea5d2e69d","578b66cfcb1b0faa7bb2b2fe98430c2a49ef1a22bdae45a4d46db2b590e64c2e"),
}
EXPECTED={
 "barr":{"baden_baden","freiburg","heidelberg","karlsruhe"},
 "benfeld":{"baden_baden","freiburg","heidelberg","karlsruhe","titisee","thun"},
 "brumath":{"baden_baden","freiburg","heidelberg","karlsruhe","titisee"},
 "chatenois":{"baden_baden","freiburg","karlsruhe","thun"},
 "rouffach":{"baden_baden","freiburg","karlsruhe","titisee","thun","interlaken"},
}


def require(ok):
    if not ok:
        raise ValueError("Invalid consolidated BASE04E international registry")


def read(path,key):
    _,sha,payload=PINS[key]
    require(hashlib.sha256(path.read_bytes()).hexdigest()==sha)
    with zipfile.ZipFile(path) as z:
        require(z.namelist()==["registry.json"])
        data=json.loads(z.read("registry.json"))
    require(data["payload_sha256"]==payload==digest({k:v for k,v in data.items() if k!="payload_sha256"})
            and data["replay_key"]==key and data["admitted_count"]==0 and not data["rejections"]
            and data["return_verified"] is False and data["valid_for_2027"] is False
            and data["independent_corroboration"] is False)
    return data


def validate_pair(p):
    b,d,t=(p[k] for k in ("base_id","destination_id","service_date"))
    require(d in EXPECTED[b] and p["limit_minutes"] in (180,240))
    a,z=(p[r]["candidate"] for r in ("outbound","inbound"))
    for role,c in (("outbound",a),("inbound",z)):
        require((c["base_id"],c["destination_id"],c["service_date"],c["direction"])==(b,d,t,role)
                and c["promoted"] is False and c["return_verified"] is False and c["valid_for_2027"] is False)
        record=p[role]
        legs=c["legs"]
        require(2<=len(legs)<=4 and len(record["captures"])==len(legs)
                and len(record["connections"])==len(c["connections"])==len(legs)-1)
        require(all(all(l[k]==v for k,v in cap["leg"].items()) for l,cap in zip(legs,record["captures"])))
        require(all(x["connection"]==y and y["wait_seconds"]>=y["minimum_seconds"]>=1200
                    for x,y in zip(record["connections"],c["connections"])))
        require(c["duration_seconds"]==legs[-1]["arrival_seconds"]-legs[0]["departure_seconds"]
                and c["duration_seconds"]%60==0
                and all(effective_rail(l) for l in legs)==(b!="chatenois"))
    pair=pair_samples([a],[z],p["limit_minutes"]*60)
    require(pair is not None and pair[0]==p["stay_seconds"]>=14400)
    return p


def select(documents):
    require(set(documents)==set(PINS))
    options=defaultdict(list)
    for k,data in documents.items():
        for p in data["pairs"]:
            validate_pair(p)
            options[p["base_id"],p["destination_id"]].append((k,p))
    require(set(options)=={(b,d) for b,ds in EXPECTED.items() for d in ds})
    selected=[]
    for _,variants in sorted(options.items()):
        # Keep a complete same-day pair from one reviewed variant. Prefer
        # bounded duration then lower total elapsed, longer stay and stable ID.
        key,p=min(variants,key=lambda item:(
            max(item[1][r]["candidate"]["duration_seconds"] for r in ("outbound","inbound")),
            sum(item[1][r]["candidate"]["duration_seconds"] for r in ("outbound","inbound")),
            -item[1]["stay_seconds"],item[1]["service_date"],item[0]))
        selected.append({**p,"review_key":key,"review_artifact":PINS[key][0],
                         "source_hashes":documents[key]["source_hashes"],
                         "available_review_keys":sorted({k for k,_ in variants})})
    data={"schema_version":1,"scope":"international_documentary_registry_pending_admission",
          "review_pins":{k:list(v) for k,v in PINS.items()},"pairs":selected,
          "admitted_count":0,"return_verified":False,"valid_for_2027":False,
          "independent_corroboration":False}
    data["payload_sha256"]=digest(data)
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    d=select({k:read(a.inputs/(k+".zip"),k) for k in PINS})
    a.output.write_text(json.dumps(d,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_INTERNATIONAL_REGISTRY",json.dumps({"pairs":len(d["pairs"]),
          "rail_directions":sum(2 for p in d["pairs"] if p["base_id"]!="chatenois"),
          "multimodal_directions":sum(2 for p in d["pairs"] if p["base_id"]=="chatenois"),
          "payload_sha256":d["payload_sha256"]}),flush=True)


if __name__=="__main__":
    main()
