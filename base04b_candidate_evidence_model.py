"""BASE04B read-only candidate evidence adapter.

A dated hypothesis is never a published minimum, qualified REC06 row or
officially selectable base. Keep the standard window separate from long
and documentary supplements. No network or user data at runtime.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data/base04b_candidate_evidence_2026_12.json"
SCOPE = ROOT / "docs/audits/base04a_scope_2026_12.json"
LEDGER_ARTIFACT = 16830848130
LEDGER_SHA256 = "2b8573b6393ba0711ef0fdf437b49bec8096ee38d5682f07119073012cd9f850"
DATES = ("2026-12-19", "2026-12-20", "2026-12-22")
WINDOWS = {"outbound": (21600,43200), "inbound": (54000,79200)}
BANDS = (30,60,90,120,180)
BLOCKERS = {"published_mode_conflict","rail_interchange_mode_conflict","interior_station_revisit","last_mile_unresolved"}


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),
        ensure_ascii=False).encode("utf-8")).hexdigest()


def relation_key(row):
    return row["base_id"],row["destination_id"],row["direction"]


def clean_standard_samples(row):
    """Do not admit terminal-only, documentary, daytime or long-chain samples."""
    role=row["direction"]
    return [o for o in row["source_observations"]
            if o["service_date"] in DATES
            and o["departure_window_seconds"]==list(WINDOWS[role])
            and WINDOWS[role][0]<=o["departure_seconds"]<WINDOWS[role][1]
            and o["arrival_seconds"]-o["departure_seconds"]==o["duration_seconds"]>0
            and not BLOCKERS.intersection(o["flags"])]


def sample_ref(o):
    fields=("artifact_id","candidate_index","service_date","departure_seconds","arrival_seconds",
            "duration_seconds","origin_feed","origin_stop_id","destination_feed","destination_stop_id",
            "transfers","modes","flags")
    return {k:deepcopy(o[k]) for k in fields}


def best_sample(observations):
    return sample_ref(min(observations,key=lambda o:(o["duration_seconds"],o["transfers"],
        o["departure_seconds"],o["artifact_id"],o["candidate_index"]))) if observations else None


def same_terminal(a,b):
    return (a.get("origin_feed") is not None and a.get("destination_feed") is not None
        and (a["origin_feed"],a["origin_stop_id"])==(b.get("destination_feed"),b["destination_stop_id"])
        and (a["destination_feed"],a["destination_stop_id"])==(b.get("origin_feed"),b["origin_stop_id"]))


def paired_sample(outbound,inbound):
    """Same-day terminal-matched samples, not verified return or operation."""
    pairs=[(a,b) for a in outbound for b in inbound
           if a["service_date"]==b["service_date"] and same_terminal(a,b)
           and b["departure_seconds"]-a["arrival_seconds"]>=14400 and b["arrival_seconds"]<86400]
    if not pairs:
        return None
    a,b=min(pairs,key=lambda p:(max(p[0]["duration_seconds"],p[1]["duration_seconds"]),
         p[0]["duration_seconds"]+p[1]["duration_seconds"],p[0]["departure_seconds"],
         p[1]["departure_seconds"],p[0]["artifact_id"],p[1]["artifact_id"],
         p[0]["candidate_index"],p[1]["candidate_index"]))
    return {"outbound":sample_ref(a),"inbound":sample_ref(b),
            "stay_seconds":b["departure_seconds"]-a["arrival_seconds"]}


def compact_ledger(ledger,scope):
    expected={(b,d,r) for b in scope["base_ids"] for d in scope["destination_ids"] for r in WINDOWS}
    rows={relation_key(r):r for r in ledger["rows"]}
    if (ledger["scope"]!=scope or set(rows)!=expected or len(rows)!=len(ledger["rows"])
        or ledger["qualified_count"]!=0 or ledger["promotion_count"]!=0
        or ledger["valid_for_2027"] is not False):
        raise ValueError("Invalid BASE04A scope or admission")
    result=[]
    for b in scope["base_ids"]:
        for d in scope["destination_ids"]:
            a,z=rows[b,d,"outbound"],rows[b,d,"inbound"]
            directions={}
            for role,r in (("outbound",a),("inbound",z)):
                if any(r.get(k) is not False for k in ("qualified","return_verified","valid_for_2027")):
                    raise ValueError("Unexpected official admission")
                clean=clean_standard_samples(r)
                directions[role]={"status":r["status"],"days":{
                    day:best_sample([o for o in clean if o["service_date"]==day]) for day in DATES},
                    "daytime_return_status":r.get("daytime_return_status"),
                    "swiss_long_chain_status":r.get("swiss_long_chain_status"),
                    "documentary_supplement_status":r.get("documentary_supplement_status"),
                    "reviewed_direct_services":deepcopy(r.get("reviewed_direct_services",[]))}
            aa,zz=clean_standard_samples(a),clean_standard_samples(z)
            pairs={day:paired_sample([o for o in aa if o["service_date"]==day],
                                      [o for o in zz if o["service_date"]==day]) for day in DATES}
            result.append({"base_id":b,"destination_id":d,"directions":directions,"paired_days":pairs})
    payload={"schema_version":1,"source_artifact_id":LEDGER_ARTIFACT,"source_zip_sha256":LEDGER_SHA256,
        "scope_sha256":canonical_digest(scope),"base_ids":scope["base_ids"],
        "destination_ids":scope["destination_ids"],"service_dates":list(DATES),
        "source_coverage":deepcopy(ledger["supplemental_coverage"]),
        "official_admission_count":0,"valid_for_2027":False,"return_verified":False,"pairs":result}
    payload["payload_sha256"]=canonical_digest(payload)
    return payload


def validate_snapshot(data,scope):
    """Validate persisted derived snapshot, including clocks, scope and flags."""
    if not isinstance(data,dict):
        raise ValueError("Invalid BASE04B evidence")
    content={k:v for k,v in data.items() if k!="payload_sha256"}
    if (data.get("payload_sha256")!="8c11a645dc85e49d94187e3c8080b98436556fbffee0d75781f4de3faaf6c20c"
        or data.get("payload_sha256")!=canonical_digest(content)
        or data.get("schema_version")!=1 or data.get("source_artifact_id")!=LEDGER_ARTIFACT
        or data.get("source_zip_sha256")!=LEDGER_SHA256
        or data.get("scope_sha256")!=canonical_digest(scope)
        or data.get("base_ids")!=scope["base_ids"] or data.get("destination_ids")!=scope["destination_ids"]
        or data.get("service_dates")!=list(DATES)
        or type(data.get("official_admission_count")) is not int or data["official_admission_count"]!=0
        or data.get("valid_for_2027") is not False or data.get("return_verified") is not False):
        raise ValueError("Invalid BASE04B manifest")
    expected={(b,d) for b in scope["base_ids"] for d in scope["destination_ids"]}
    seen=set()
    def check_sample(o,role,day):
        if o is None:
            return
        if (o["service_date"]!=day or not WINDOWS[role][0]<=o["departure_seconds"]<WINDOWS[role][1]
            or o["duration_seconds"]!=o["arrival_seconds"]-o["departure_seconds"]
            or o["duration_seconds"]<=0 or BLOCKERS.intersection(o["flags"])
            or not all(o[k] for k in ("origin_feed","destination_feed","origin_stop_id","destination_stop_id"))
            or type(o["artifact_id"]) is not int or o["artifact_id"]<=0
            or type(o["candidate_index"]) is not int or o["candidate_index"]<0):
            raise ValueError("Invalid candidate sample")
    for r in data["pairs"]:
        key=r["base_id"],r["destination_id"]
        if key not in expected or key in seen or set(r["directions"])!=set(WINDOWS) or set(r["paired_days"])!=set(DATES):
            raise ValueError("Invalid candidate pair scope")
        seen.add(key)
        for role,v in r["directions"].items():
            if set(v["days"])!=set(DATES):
                raise ValueError("Missing sample dates")
            for day,o in v["days"].items():
                check_sample(o,role,day)
            for direct in v["reviewed_direct_services"]:
                if (direct["qualified"] is not False or direct["concordance"]!="same_duration_shared_operator_feed"
                    or direct["service_date"] not in DATES or not direct["source_references"]):
                    raise ValueError("Invalid direct review status")
        for day,p in r["paired_days"].items():
            if p is not None:
                a,z=p["outbound"],p["inbound"]
                check_sample(a,"outbound",day);check_sample(z,"inbound",day)
                if not same_terminal(a,z) or p["stay_seconds"]!=z["departure_seconds"]-a["arrival_seconds"] or p["stay_seconds"]<14400 or z["arrival_seconds"]>=86400:
                    raise ValueError("Invalid same-day paired sample")
    if seen!=expected:
        raise ValueError("Incomplete candidate scope")
    return deepcopy(data)


@lru_cache(maxsize=1)
def _cached():
    return validate_snapshot(json.loads(DATA.read_text(encoding="utf-8")),
                             json.loads(SCOPE.read_text(encoding="utf-8")))


def load_candidate_evidence():
    return deepcopy(_cached())


def candidate_pair_index(snapshot=None):
    data=load_candidate_evidence() if snapshot is None else snapshot
    return {(p["base_id"],p["destination_id"]):deepcopy(p) for p in data["pairs"]}


def sample_mode(sample):
    """The retained snapshot merges nonrail modes; do not invent bus-only detail."""
    modes=set(sample["modes"])
    if modes=={"rail"}:
        return "rail"
    if modes=={"multimodal_or_road","rail"}:
        return "mixed_rail_nonrail"
    if modes=={"multimodal_or_road"}:
        return "nonrail_unspecified"
    return "unknown"


def indicative_bands(pairs, destination_ids, *, day, direction):
    """Fixed scope count, separate from REC10's qualification and score.

    Local and unknown are not a zero-minute journey. No weighting or sorting
    is performed here; this is supplementary sampled time information.
    """
    if day not in DATES or direction not in WINDOWS or len(set(destination_ids))!=len(destination_ids):
        raise ValueError("Invalid indicative comparison scope")
    counts={str(limit):0 for limit in BANDS}
    missing=0
    mode_counts=Counter()
    for d in destination_ids:
        pair=pairs.get(d)
        sample=pair["directions"][direction]["days"][day] if pair else None
        if sample is None:
            missing+=1
            continue
        mode_counts[sample_mode(sample)]+=1
        for limit in BANDS:
            counts[str(limit)]+=int(sample["duration_seconds"]<=limit*60)
    return {"denominator":len(destination_ids),"sampled":len(destination_ids)-missing,
            "missing":missing,"at_most_minutes":counts,"mode_counts":dict(mode_counts),
            "evidence_kind":"preliminary_dated_sample_not_minimum","qualified":False}


def paris_screen(pair):
    """Both directions separately, all sample dates. No gate promotion."""
    if pair["destination_id"]!="paris":
        raise ValueError("Paris screening requires Paris pair")
    days={}
    for day in DATES:
        a=pair["directions"]["outbound"]["days"][day]
        z=pair["directions"]["inbound"]["days"][day]
        days[day]={"outbound_seconds":a["duration_seconds"] if a else None,
                   "inbound_seconds":z["duration_seconds"] if z else None,
                   "status":"within_sampled_limit" if a and z and max(a["duration_seconds"],z["duration_seconds"])<=10800
                   else "sampled_over_limit" if a and z else "insufficient_sample"}
    return {"days":days,"all_dates_within_sampled_limit":all(v["status"]=="within_sampled_limit" for v in days.values()),
            "eligibility_certified":False,"valid_for_2027":False,"return_verified":False}
