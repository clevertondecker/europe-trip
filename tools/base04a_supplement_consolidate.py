"""Reconcile isolated supplements with the frozen directional ledger.

Never change standard-window status, paired outing metrics or official admission.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04a_consolidate import observation
from tools.base04a_gtfs_pilot import SCOPE

AUDITS=SCOPE.parent
BAD={"published_mode_conflict","rail_interchange_mode_conflict","interior_station_revisit"}


def load_original(path,sha,name):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
        raise ValueError("Supplement artifact hash mismatch")
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read(name))


def key(r):
    return r["base_id"],r["destination_id"],r["direction"]


def service_key(r):
    return (*key(r),r["service_date"],r["commercial_number"],
            r["departure_seconds"],r["arrival_seconds"])


def consolidate(inputs):
    meta=json.loads((AUDITS/"base04a_gap_and_direct_supplements_2026_12.json").read_text(encoding="utf-8"))
    path=lambda i:inputs/f"{i}.zip"
    prior=meta["prior_ledger"]
    ledger=load_original(path(prior["artifact_id"]),prior["sha256"],"base04a-ledger.json")
    rows={key(r):r for r in ledger["rows"]}
    scope=json.loads(SCOPE.read_text(encoding="utf-8"))
    expected={(b,d,r) for b in scope["base_ids"] for d in scope["destination_ids"] for r in scope["directions"]}
    if set(rows)!=expected or len(ledger["rows"])!=len(expected) or ledger["qualified_count"]!=0 or ledger["promotion_count"]!=0:
        raise ValueError("Unexpected prior ledger scope or admission")
    missing={k for k,r in rows.items() if r["status"]=="no_evidence_in_bounded_search"
             and not r.get("daytime_return_observations")}
    paris,swiss=meta["paris"],meta["swiss"]
    found={}
    for spec,purpose,name in ((paris,"documentary_urban_transfer_supplement","base04a-paris-interstation.json"),
                              (swiss,"swiss_long_chain_multiday_supplement","base04a-swiss-long.json")):
        data=load_original(path(spec["artifact_id"]),spec["zip_sha256"],name)
        if data["sample_purpose"]!=purpose or data["promotion_count"]!=0 or data["valid_for_2027"] is not False:
            raise ValueError("Invalid supplemental purpose")
        refs=set()
        for sample in data["days"]:
            seen=set()
            for i,c in enumerate(sample["candidates"]):
                k=key(c)
                if k not in missing or k in seen:
                    raise ValueError("Supplement relation is duplicate or already covered")
                seen.add(k);refs.add(k)
                if spec is paris:
                    if c["status"]!="documentary_composition_only" or sum(t["status"]=="documentary_interstation_transfer_estimate" for t in c["connections"])!=1:
                        raise ValueError("Urban estimate must remain documentary")
                    field="documentary_urban_observations"
                    o=observation(dict(c,status="candidate_only"),k[2],sample["service_date"],spec["artifact_id"],None,i)
                    o["flags"]=sorted(set(o["flags"])|{"documentary_interstation_estimate"})
                else:
                    field="swiss_long_chain_observations"
                    window=(21600,43200) if k[2]=="outbound" else (21600,79200)
                    if c["departure_window_seconds"]!=list(window) or not 1<=len(c["legs"])<=6:
                        raise ValueError("Invalid long-chain window")
                    o=observation(c,k[2],sample["service_date"],spec["artifact_id"],None,i,departure_window=window)
                if BAD.intersection(o["flags"]):
                    raise ValueError("Conflicting sample requires separate review")
                rows[k].setdefault(field,[]).append(o)
            unresolved={key(r) for r in sample["unresolved"]}
            if seen & unresolved or seen|unresolved != set(rows):
                raise ValueError("Incomplete supplemental scope")
        if len(refs)!=spec["relations"]:
            raise ValueError("Supplement relation count mismatch")
        found[name]=refs
    urban=found["base04a-paris-interstation.json"]
    long=found["base04a-swiss-long.json"]
    if urban & long:
        raise ValueError("Unexpected overlap in supplemental relations")
    castle=json.loads((AUDITS/"base04a_attraction_access_2026_12.json").read_text(encoding="utf-8"))
    castle_keys={key(o) for o in castle["observations"]}
    if not castle_keys<=missing-urban-long:
        raise ValueError("Unexpected castle reference scope")
    for i,o in enumerate(castle["observations"]):
        rows[key(o)].setdefault("documentary_castle_observations",[]).append({
            "source":"base04a_attraction_access_2026_12.json","observation_index":i,
            "service_date":o["service_date"],"status":"documentary_composition_not_REC06_admitted"})
    clean={k for k in long if any("last_mile_unresolved" not in o["flags"]
                                 for o in rows[k]["swiss_long_chain_observations"])}
    remaining=missing-urban-long-castle_keys
    if remaining!=set(map(tuple,meta["remaining"])) or len(clean)!=swiss["complete_preliminary"]:
        raise ValueError("Residual relation mismatch")
    for k in long:
        rows[k]["swiss_long_chain_status"]="preliminary_multiday_only" if k in clean else "preliminary_terminal_only"
    for k in urban|castle_keys:
        rows[k]["documentary_supplement_status"]="documentary_only_not_qualified"
    ledger["supplemental_coverage"]={"gtfs_candidate_relations":ledger["any_window_candidate_relations"]+len(long),
        "complete_preliminary_relations":ledger["status_counts"]["preliminary"]+ledger["daytime_return_complete_preliminary_relations"]+len(clean),
        "terminal_only_relations":ledger["status_counts"]["preliminary_terminal_only"]+len(long-clean),
        "documentary_only_relations":len(urban|castle_keys),"unresolved_even_documentary":len(remaining)}
    counts=ledger["supplemental_coverage"]
    if sum(counts[k] for k in ("gtfs_candidate_relations","documentary_only_relations","unresolved_even_documentary"))!=680:
        raise ValueError("Supplemental coverage accounting mismatch")
    # Same operator matches are not independent sources. Preserve both references
    # if the exact dated service appears in both feed editions.
    direct_meta=meta["direct_corridor"]
    direct=load_original(path(direct_meta["artifact_id"]),direct_meta["zip_sha256"],"base04a-direct-corridor-review.json")
    original=load_original(path(16828649218),"03cd8a9260e744332fbbeb6157eaabf7d6d1538c61cbb8bd37baad0e68b56921","base04a-direct-review.json")
    services={}
    for artifact,data in ((16828649218,original),(direct_meta["artifact_id"],direct)):
        if data["qualified_count"]!=0 or data["promotion_count"]!=0:
            raise ValueError("Unexpected direct admission")
        for i,r in enumerate(data["observations"]):
            if (key(r) not in rows or r["qualified"] is not False
                or r["independent_corroboration"] is not False
                or r["agreement_kind"]!="exact_dated_service"
                or r["concordance"]!="same_duration_shared_operator_feed"
                or r["duration_seconds"]!=r["arrival_seconds"]-r["departure_seconds"]):
                raise ValueError("Invalid direct sample")
            s=services.setdefault(service_key(r),[])
            s.append({"artifact_id":artifact,"observation_index":i})
    direct_relations=set()
    for k,refs in sorted(services.items()):
        row=rows[k[:3]]
        row.setdefault("reviewed_direct_services",[]).append({
            "service_date":k[3],"commercial_number":k[4],"departure_seconds":k[5],
            "arrival_seconds":k[6],"source_references":refs,
            "concordance":"same_duration_shared_operator_feed","qualified":False})
        direct_relations.add(k[:3])
    if len(services)!=direct_meta["union_exact_dated_matches"] or len(direct_relations)!=direct_meta["union_relations"]:
        raise ValueError("Direct union mismatch")
    ledger["supplemental_direct_service_count"]=len(services)
    ledger["supplemental_direct_relation_count"]=len(direct_relations)
    ledger["supplemental_remaining"]=[dict(base_id=b,destination_id=d,direction=r) for b,d,r in sorted(remaining)]
    return ledger


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    ledger=consolidate(args.inputs)
    args.output.write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04A_SUPPLEMENTS",json.dumps({**ledger["supplemental_coverage"],
        "reviewed_direct_services":ledger["supplemental_direct_service_count"],
        "reviewed_direct_relations":ledger["supplemental_direct_relation_count"],
        "qualified_count":ledger["qualified_count"]}),flush=True)


if __name__=="__main__":
    main()
