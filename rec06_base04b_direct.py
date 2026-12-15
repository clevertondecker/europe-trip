"""Explicit, isolated BASE04B registry for exact dated direct trains.

Derived from the two hash-pinned BASE04A reviewed artifacts. A representative
service per physical direction is selected for REC06's single-row contract;
all dated observations remain in the registry for sample diagnostics.
Never imported by default production REC06.
"""
from collections import defaultdict
from copy import deepcopy
from datetime import date
from functools import lru_cache
from pathlib import Path
import json

from base04b_candidate_evidence_model import SCOPE, DATES, WINDOWS, canonical_digest
from rec06_data52_crossfeed import validate_capture
from rec06_data62_direct import exact_equal
from tools.base04a_direct_review import station, service_number, clock

DATA=Path(__file__).resolve().parent/"data/base04b_reviewed_direct_2026_12.json"
REPORTS={
  16828649218:"03cd8a9260e744332fbbeb6157eaabf7d6d1538c61cbb8bd37baad0e68b56921",
  16830513559:"071ae2ca8cbe8291b273c393e086517eed7804295a25c003eb46188c9d0c174b",
}
# Pin exact archive versions and capture IDs, not arbitrary supplied manifests.
SNCF="https://transport.data.gouv.fr/datasets/horaires-sncf"
FLUO="https://transport.data.gouv.fr/resources/83634"
FEEDS={
  16825972002:("sncf",SNCF,"b2ce4a5c0622f0147e9a5e82e0d6a1e59d560c07e2ad946ffa1e88c86ca447f1",49425820228),
  16826712079:("fluo_integrated",FLUO,"154d4c10217313a013d5e5103d57a7b8770fdfe9c04a68eaf47e9f938007d6cc",49425820228),
  16826833965:("sncf",SNCF,"f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350",49427759024),
  16827935799:("fluo_integrated",FLUO,"154d4c10217313a013d5e5103d57a7b8770fdfe9c04a68eaf47e9f938007d6cc",49427759024),
}


def require(ok):
    if not ok:
        raise ValueError("Invalid BASE04B reviewed direct service")


def seconds(value):
    h,m=map(int,value.split(":"))
    require(0<=h<24 and 0<=m<60 and value==f"{h:02}:{m:02}")
    return h*3600+m*60


def physical(r):
    b,d=r["base_id"],r["destination_id"]
    return (b,d) if r["direction"]=="outbound" else (d,b)


def service_key(r):
    return (r["base_id"],r["destination_id"],r["direction"],r["service_date"],
            r["commercial_number"],r["departure_seconds"],r["arrival_seconds"])


def validate_entry(r,scope):
    require(r["base_id"] in scope["base_ids"] and r["destination_id"] in scope["destination_ids"]
            and r["direction"] in WINDOWS and r["service_date"] in DATES
            and r["agreement_kind"]=="exact_dated_service"
            and r["concordance"]=="same_duration_shared_operator_feed"
            and r["independent_corroboration"] is False and r["qualified"] is False
            and r["return_verified"] is False and r["valid_for_2027"] is False
            and len(r["observations"])==2 and r["source_report_id"] in REPORTS
            and type(r["source_observation_index"]) is int and r["source_observation_index"]>=0)
    start,end=r["departure_seconds"],r["arrival_seconds"]
    require(type(start) is int and type(end) is int and WINDOWS[r["direction"]][0]<=start<WINDOWS[r["direction"]][1]
            and start<end<86400 and end-start==r["duration_seconds"])
    day=date.fromisoformat(r["service_date"])
    origin,dest=physical(r)
    labels=[]
    captures=[]
    for expected,o in zip(("sncf","fluo_integrated"),r["observations"]):
        c=o["capture"]; f=c["feed"]
        fs=FEEDS[c["artifact_id"]]
        require(f==expected==fs[0] and c["route_type"]=="2"
                and o["feed_relation"]==("operator" if f=="sncf" else "same_operator_feed")
                and c["service"]==r["commercial_number"]==service_number(f,o["raw_trip"]))
        t=o["raw_trip"]; route=o["raw_route"]; a,b=o["raw_stop_times"]; sa,sb=o["raw_stops"]
        require(c["trip_id"]==t["trip_id"]==a["trip_id"]==b["trip_id"]
                and c["route_id"]==t["route_id"]==route["route_id"]
                and c["agency_id"]==route["agency_id"] and route["route_type"]=="2"
                and t["service_id"]==c["calendar"][0])
        station(f,origin,sa);station(f,dest,sb)
        require(c["origin"]==[sa["stop_id"],int(a["stop_sequence"]),clock(a["departure_time"]),a["pickup_type"],a["drop_off_type"]]
                and c["destination"]==[sb["stop_id"],int(b["stop_sequence"]),clock(b["arrival_time"]),b["pickup_type"],b["drop_off_type"]]
                and a["stop_id"]==sa["stop_id"] and b["stop_id"]==sb["stop_id"]
                and seconds(c["origin"][2])==start and seconds(c["destination"][2])==end)
        sid,first,last,weekdays,exceptions=c["calendar"]
        rawcal=o["raw_calendar"]
        if rawcal:
            cal=rawcal[0]
            require(len(rawcal)==1 and cal["service_id"]==sid and first==cal["start_date"] and last==cal["end_date"]
                 and weekdays=="".join(cal[k] for k in ("monday","tuesday","wednesday","thursday","friday","saturday","sunday")))
        else:
            require(first is None and last is None and weekdays is None)
        require(all(x["service_id"]==sid for x in o["raw_calendar_dates"])
                and exceptions==[[x["date"],x["exception_type"]] for x in o["raw_calendar_dates"]])
        validate_capture(c,day,feeds={f:(*fs[1:],c["artifact_id"])},stops={
            (f,sa["stop_id"]):(sa["stop_name"],sa["parent_station"],origin),
            (f,sb["stop_id"]):(sb["stop_name"],sb["parent_station"],dest)})
        labels.append((sa["stop_name"],sb["stop_name"]))
        captures.append(c)
    require(labels[0]==labels[1] and captures[0]["route_id"].removeprefix("FR:Line::")==captures[1]["route_id"].removeprefix("SNCF::"))
    return labels[0]


def build_registry(reports,scope):
    records={}
    for report_id,data in reports:
        require(report_id in REPORTS and data["qualified_count"]==0 and data["promotion_count"]==0)
        for i,raw in enumerate(data["observations"]):
            r={**deepcopy(raw),"source_report_id":report_id,"source_observation_index":i}
            validate_entry(r,scope)
            records.setdefault(service_key(r),r)
    require(len(records)==221 and len({k[:3] for k in records})==21)
    data={"schema_version":1,"scope":"base04b_candidate_direct_only","report_hashes":{str(k):v for k,v in REPORTS.items()},
          "scope_sha256":canonical_digest(scope),"records":[records[k] for k in sorted(records)],
          "official_plan_supported":False,"valid_for_2027":False,"return_verified":False}
    data["payload_sha256"]=canonical_digest(data)
    return data


def validate_registry(data,scope):
    require(data["schema_version"]==1 and data["scope"]=="base04b_candidate_direct_only"
            and data["report_hashes"]=={str(k):v for k,v in REPORTS.items()}
            and data["scope_sha256"]==canonical_digest(scope)
            and data["payload_sha256"]=="0d2ef89762bf6b2a8ec7596968a08bc8cb9249d35f0829d6cb6b646280e7e298"
            and data["payload_sha256"]==canonical_digest({k:v for k,v in data.items() if k!="payload_sha256"})
            and data["official_plan_supported"] is False and data["valid_for_2027"] is False
            and data["return_verified"] is False)
    keys=[]
    for r in data["records"]:
        validate_entry(r,scope);keys.append(service_key(r))
    require(len(keys)==len(set(keys))==221 and keys==sorted(keys) and len({k[:3] for k in keys})==21)
    return deepcopy(data)


def _observation(r,o,idx):
    c=o["capture"]; a,b=c["origin"],c["destination"]
    f=c["feed"]; sa,sb=o["raw_stops"]
    return dict(base04b_capture_id=f'{r["source_report_id"]}:{r["source_observation_index"]}:{idx}',
        mode="rail",origin_station=sa["stop_name"],destination_station=sb["stop_name"],
        endpoint_status="named_endpoints",duration_min=r["duration_seconds"]//60,
        duration_kind="dated_service",service_date=r["service_date"],departure_local=a[2],arrival_local=b[2],
        transfers=0,service_id=r["commercial_number"],average_min=None,checked_at=o["retrieved_at"][:10],
        source_url=c["source_url"],provider="SNCF GTFS" if f=="sncf" else "Fluo Grand Est GTFS",
        capture_origin="current_gtfs",feed_relation=o["feed_relation"],
        gtfs_capture=dict(feed=f,archive_sha256=c["feed_sha256"],retrieved_at=o["retrieved_at"],
           run_id=c["run_id"],artifact_id=c["artifact_id"],trip_id=c["trip_id"],calendar_service_id=c["calendar"][0],
           origin_stop_id=a[0],destination_stop_id=b[0],origin_stop_sequence=a[1],destination_stop_sequence=b[1],
           departure_seconds=r["departure_seconds"],arrival_seconds=r["arrival_seconds"],
           route_type=c["route_type"],service_date=r["service_date"]))


def build_row(r):
    a,b=physical(r)
    obs=[_observation(r,o,i) for i,o in enumerate(r["observations"])]
    s=obs[0]
    return dict(base_id=a,destination_id=b,direction_scope="base_to_destination" if r["direction"]=="outbound" else "destination_to_base",
        mode="rail",kind="official_dated_rail_service",duration_kind="service_duration",duration_min=s["duration_min"],
        average_min=None,price_range_eur=None,price_scope=None,source_url=s["source_url"],origin_station=s["origin_station"],
        destination_station=s["destination_station"],service_date=s["service_date"],checked_at=s["checked_at"],
        valid_for_2027=False,return_verified=False,
        base04b_direct_review_id=f'{r["source_report_id"]}:{r["source_observation_index"]}',
        service_sample=dict(date=s["service_date"],departure_local=s["departure_local"],arrival_local=s["arrival_local"],
                            duration_min=s["duration_min"],transfers=0),
        source_crosscheck=dict(status="corroborated",concordance="same_duration_shared_operator_feed",
                              agreement_kind="exact_dated_service",observations=obs,checked_at=s["checked_at"]),
        notes="BASE04B: serviço direto datado, duas publicações SNCF/Fluo do mesmo operador. Não é mínimo, frequência ou operação garantida em 2027.")


@lru_cache(maxsize=1)
def _registry():
    return validate_registry(json.loads(DATA.read_text(encoding="utf-8")),json.loads(SCOPE.read_text(encoding="utf-8")))


@lru_cache(maxsize=1)
def _indexes():
    rows={}; observations={}; groups=defaultdict(list)
    for r in _registry()["records"]:
        row=build_row(r); rows[row["base04b_direct_review_id"]]=row
        for o in row["source_crosscheck"]["observations"]:
            observations[o["base04b_capture_id"]]=o
        groups[service_key(r)[:3]].append(r)
    return rows,observations,groups


def validate_observation(item):
    require(exact_equal(item,_indexes()[1].get(item.get("base04b_capture_id"))))


def validate_review(row):
    require(exact_equal(row,_indexes()[0].get(row.get("base04b_direct_review_id"))))


def candidate_research():
    """Explicit opt-in only: normal load_rec06 and production scope unchanged."""
    from rec06_base_research_model import validate_research
    groups=_indexes()[2]
    rows=[build_row(min(records,key=lambda r:(r["duration_seconds"],r["service_date"],
            r["departure_seconds"],r["commercial_number"]))) for _,records in sorted(groups.items())]
    return validate_research({"schema_version":1,"scope":"rec06_directional_base_research",
        "checked_at":"2026-12-15","routes":rows,"housing":[],"urban":[]},base04b_candidate_scope=True)
