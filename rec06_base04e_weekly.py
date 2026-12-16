"""Pinned, isolated BASE04E weekly evidence; no global REC06 or plan changes.

The exact CI-reviewed ZIP is retained losslessly as base64 (public GTFS rows).
Its content and archive digests are independently checked before projection.
"""
import base64
from copy import deepcopy
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import zipfile

from rec06_data62_direct import exact_equal
from tools.base04e_week_registry import FEEDS, validate_registry, old_keys, require, clock

DATA = Path(__file__).resolve().parent / "data/base04e_week_registry_2027_01.zip.b64"
ZIP_SHA = "eacb57d443f0258ea06844a1dcb22af02eed0a708487e76adf70fe55891fa892"
PAYLOAD_SHA = "2d73d8e180ac96dbb85133f03f1d25dc018a65c173b170d5a94dbb68f9bcd260"
EXPANDED_DATA = DATA.with_name("base04e_expanded_registry_2027_01.zip.b64")
EXPANDED_ZIP_SHA = "fa4912a35b625046b09c23f1da1304bc60ac1ef37762728ffa35e44d7433a686"
EXPANDED_PAYLOAD_SHA = "06d8930f657f30dea702a02be6f50b49bcf51859915eac4c358fd9cb49fdcbee"
CHECKED = "2026-12-16"
MARKER = "base04e_week_review_id"


@lru_cache(maxsize=1)
def _registry():
    raw = base64.b64decode("".join(DATA.read_text(encoding="ascii").split()), validate=True)
    require(hashlib.sha256(raw).hexdigest() == ZIP_SHA)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(z.namelist() == ["registry.json"])
        data = json.loads(z.read("registry.json"))
    require(data["payload_sha256"] == PAYLOAD_SHA and len(data["records"]) == 57
            and sum(len(r["legs"]) == 1 for r in data["records"]) == 2)
    return validate_registry(data, old_keys())


@lru_cache(maxsize=1)
def _expanded_registry():
    # Lazy import: the expanded validator checks against the original registry.
    from tools.base04e_expanded_registry import validate_registry as validate_expanded
    raw = base64.b64decode("".join(EXPANDED_DATA.read_text(encoding="ascii").split()), validate=True)
    require(hashlib.sha256(raw).hexdigest() == EXPANDED_ZIP_SHA)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(z.namelist() == ["registry.json"])
        data = json.loads(z.read("registry.json"))
    require(data["payload_sha256"] == EXPANDED_PAYLOAD_SHA and len(data["records"]) == 30
            and sum(len(r["legs"]) == 1 for r in data["records"]) == 1)
    return validate_expanded(data)


def review_id(r):
    return f'base04e-week-{r["base_id"]}-{r["destination_id"]}-{r["direction"]}-{r["service_date"]}'


def physical(r):
    b,d = r["base_id"],r["destination_id"]
    return (b,d) if r["direction"]=="outbound" else (d,b)


def _observation(r, feed, *, feeds=FEEDS):
    leg = r["legs"][0]
    o = leg["observations"][feed]
    a,b = o["stops"]
    s = o["segment"]
    source,digest,run,artifact = feeds[feed]
    return dict(base04e_week_capture_id=f'{review_id(r)}:{feed}',mode="rail",
        origin_station=a["stop_name"],destination_station=b["stop_name"],
        endpoint_status="named_endpoints",duration_min=r["duration_seconds"]//60,
        duration_kind="dated_service",service_date=r["service_date"],
        departure_local=clock(s["departure_seconds"]),arrival_local=clock(s["arrival_seconds"]),
        transfers=0,service_id=leg["service"],average_min=None,checked_at=CHECKED,
        source_url=source,provider="SNCF GTFS" if feed=="sncf" else "Fluo Grand Est GTFS",
        capture_origin="current_gtfs",feed_relation="operator" if feed=="sncf" else "same_operator_feed",
        gtfs_capture=dict(feed=feed,archive_sha256=digest,retrieved_at=o["retrieved_at"],
            run_id=run,artifact_id=artifact,trip_id=s["trip_id"],calendar_service_id=s["service_id"],
            origin_stop_id=s["origin_stop_id"],destination_stop_id=s["destination_stop_id"],
            origin_stop_sequence=s["origin_stop_sequence"],destination_stop_sequence=s["destination_stop_sequence"],
            departure_seconds=s["departure_seconds"],arrival_seconds=s["arrival_seconds"],
            route_type=s["route_type"],service_date=r["service_date"]))


def build_row(r, *, feeds=FEEDS):
    origin,target=physical(r)
    legs=r["legs"]
    first,last=legs[0],legs[-1]
    start,end=first["departure_seconds"],last["arrival_seconds"]
    direct=len(legs)==1
    result=dict(base_id=origin,destination_id=target,
        direction_scope="base_to_destination" if r["direction"]=="outbound" else "destination_to_base",
        mode="rail",kind="official_dated_rail_service" if direct else "official_composed_rail_schedule",
        duration_kind="service_duration" if direct else "composed_schedule_elapsed",
        duration_min=r["duration_seconds"]//60,average_min=None,price_range_eur=None,price_scope=None,
        source_url=feeds["sncf"][0],checked_at=CHECKED,service_date=r["service_date"],
        origin_station=first["observations"]["sncf"]["stops"][0]["stop_name"],
        destination_station=last["observations"]["sncf"]["stops"][1]["stop_name"],
        service_sample=dict(date=r["service_date"],departure_local=clock(start),arrival_local=clock(end),
            duration_min=(end-start)//60,transfers=len(legs)-1),
        valid_for_2027=False,return_verified=False,
        notes=("BASE04E: serviço direto datado, concordância exata SNCF/Fluo do mesmo operador. " if direct else
            "BASE04E: cadeia ferroviária datada, SNCF/Fluo do mesmo operador; relógios originais preservados, chegada mais conservadora e margem editorial de transferência. ")+
            "Amostra de janeiro de 2027, não mínimo, frequência, preço, garantia de conexão ou operação no período da viagem.")
    result[MARKER]=review_id(r)
    if direct:
        result["source_crosscheck"]=dict(status="corroborated",concordance="same_duration_shared_operator_feed",
            agreement_kind="exact_dated_service",observations=[_observation(r,f,feeds=feeds) for f in feeds],checked_at=CHECKED)
    else:
        result["composition_id"]=review_id(r)
    return result


@lru_cache(maxsize=1)
def _indexes():
    from tools.base04e_expanded_registry import FEEDS as expanded_feeds
    original={review_id(r):r for r in _registry()["records"]}
    expanded={review_id(r):r for r in _expanded_registry()["records"]}
    require(len(original)==57 and len(expanded)==30 and not set(original)&set(expanded))
    records={**original,**expanded}
    rows={rid:build_row(r) for rid,r in original.items()}
    rows.update({rid:build_row(r,feeds=expanded_feeds) for rid,r in expanded.items()})
    captures={o["base04e_week_capture_id"]:o for r in rows.values()
              for o in r.get("source_crosscheck",{}).get("observations",[])}
    require(len(rows)==87 and len(captures)==6)
    return records,rows,captures


def validate_observation(o):
    require(exact_equal(o,_indexes()[2].get(o.get("base04e_week_capture_id"))))


def validate_review(row):
    require(exact_equal(row,_indexes()[1].get(row.get(MARKER))))


def validate_composition(row):
    validate_review(row)
    r=_indexes()[0][row[MARKER]]
    require(len(r["legs"])>=2 and row["composition_id"]==row[MARKER])
    legs=[]
    for i,l in enumerate(r["legs"]):
        o=l["observations"]["sncf"]
        legs.append(dict(capture_id=f'{row[MARKER]}:{i}',service=l["service"],
            **{"from":o["stops"][0]["stop_name"],"to":o["stops"][1]["stop_name"]},
            from_station_id=l["origin_id"],to_station_id=l["destination_id"],
            departure=clock(l["departure_seconds"]),arrival=clock(l["arrival_seconds"]),
            source_url=FEEDS["sncf"][0],access_method="reviewed_gtfs_rows",opened_table_date=None,
            arrival_agreement=l["arrival_agreement"],
            original_arrivals={f:clock(x["segment"]["arrival_seconds"]) for f,x in l["observations"].items()}))
    connections=[]
    for a,b,c in zip(legs,legs[1:],r["connections"]):
        connections.append(dict(station=a["to"],station_id=c["hub"],wait_min=c["wait_seconds"]//60,
            relation="same_reviewed_station",rule="editorial_threshold_not_official_minimum",
            published_minimum_min=None,minimum_reviewed_min=c["minimum_seconds"]//60,operation_verified=False))
    return dict(id=row["composition_id"],base_id=row["base_id"],destination_id=row["destination_id"],
        service_date=row["service_date"],review_status="reviewed_crossfeed_gtfs_rows",
        independent_crosscheck=False,operation_verified=False,legs=legs,connections=connections)


def candidate_research():
    from rec06_base_research_model import validate_research
    from rec06_base04e_chatenois import candidate_rows
    from rec06_base04e_villages import candidate_rows as village_rows
    from rec06_base04e_international import candidate_rows as international_rows
    return validate_research(dict(schema_version=1,scope="rec06_directional_base_research",
        checked_at=CHECKED,routes=deepcopy(list(_indexes()[1].values())+candidate_rows()+village_rows()+international_rows()),housing=[],urban=[]),
        base04b_candidate_scope=True)
