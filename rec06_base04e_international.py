"""Immutable international documentary chains, isolated to BASE04E evaluation."""
import base64
from copy import deepcopy
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import zipfile

from rec06_data62_direct import exact_equal
from rec06_data52_multimodal import KIND as MULTI_KIND, DURATION
from rec06_composed_rail import COMPOSED_KIND
from tools.base04e_international_registry import PINS, EXPECTED, validate_pair, require
from tools.base04e_week_registry import digest
from tools.base04a_corridor_compose import effective_rail

DATA=Path(__file__).resolve().parent/"data/base04e_international_registry_2027_01.zip.b64"
ZIP_SHA="7605ea3c65ec454d96a5c8b131b18d0d9dbe97d5dc3cf96982ee30969d985fad"
PAYLOAD_SHA="93de57cc1f89d754290d7ed7becc14bc71eb4e60b074896719b3a8de085bac80"
MARKER="base04e_international_review_id"
CHECKED="2026-12-16"
SOURCES={
    "sncf":"https://transport.data.gouv.fr/datasets/horaires-sncf",
    "fluo_integrated":"https://transport.data.gouv.fr/resources/83634",
    "germany_long":"https://gtfs.de/de/feeds/de_fv/",
    "germany_regional":"https://gtfs.de/de/feeds/de_rv/",
    "swiss":"https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020",
}


def clock(n):
    require(type(n) is int and 0<=n<86400 and n%60==0)
    return f"{n//3600:02}:{n%3600//60:02}"


def validate_registry(data):
    require(data["schema_version"]==1 and data["scope"]=="international_documentary_registry_pending_admission"
            and data["review_pins"]=={k:list(v) for k,v in PINS.items()}
            and data["admitted_count"]==0 and data["return_verified"] is False
            and data["valid_for_2027"] is False and data["independent_corroboration"] is False)
    require(data["payload_sha256"]==PAYLOAD_SHA==digest({k:v for k,v in data.items() if k!="payload_sha256"}))
    pairs=data["pairs"]
    require(len(pairs)==25 and {(p["base_id"],p["destination_id"]) for p in pairs}==
            {(b,d) for b,ds in EXPECTED.items() for d in ds})
    for p in pairs:
        validate_pair(p)
        k=p["review_key"]
        require(k in PINS and p["review_artifact"]==PINS[k][0]
                and k in p["available_review_keys"]
                and set(p["available_review_keys"])<=set(PINS))
        require(set(p["source_hashes"])<=set(SOURCES))
        for r in ("outbound","inbound"):
            require(all(l["feed"] in p["source_hashes"] for l in p[r]["candidate"]["legs"]))
    return data


@lru_cache(maxsize=1)
def _registry():
    raw=base64.b64decode("".join(DATA.read_text(encoding="ascii").split()),validate=True)
    require(hashlib.sha256(raw).hexdigest()==ZIP_SHA)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(z.namelist()==["registry.json"])
        data=json.loads(z.read("registry.json"))
    return validate_registry(data)


def review_id(r):
    c=r["candidate"]
    return f'base04e-international-{c["base_id"]}-{c["destination_id"]}-{c["direction"]}-{c["service_date"]}'


def detail(r):
    c=r["candidate"]; legs=[]; links=[]
    for i,cap in enumerate(r["captures"]):
        l=cap["leg"]; a,b=cap["stops"]; f=l["feed"]
        service=str(l.get("trip_short_name") or cap["trip"].get("trip_short_name") or l.get("route_short_name") or l["trip_id"])
        legs.append(dict(capture_id=f"{review_id(r)}:{i}",service=service,
            mode="rail" if effective_rail(l) else "bus",feed=f,
            **{"from":a["stop_name"],"to":b["stop_name"]},
            origin_station=a["stop_name"],destination_station=b["stop_name"],
            from_station_id=l["origin_id"],to_station_id=l["destination_id"],
            origin_binding=l["origin_id"],destination_binding=l["destination_id"],
            departure=clock(l["departure_seconds"]),arrival=clock(l["arrival_seconds"]),
            source_url=SOURCES[f],origin_stop_id=a["stop_id"],destination_stop_id=b["stop_id"],
            access_method="reviewed_gtfs_rows",opened_table_date=None))
    for a,b,x in zip(legs,legs[1:],r["connections"]):
        k=x["connection"]
        links.append(dict(station=a["to"],station_id=k["hub"],
            wait_min=k["wait_seconds"]//60,wait_seconds=k["wait_seconds"],
            minimum_reviewed_min=k["minimum_seconds"]//60,editorial_minimum_seconds=k["minimum_seconds"],
            relation=k["status"],rule="editorial_threshold_not_official_minimum",basis=k["status"],
            published_minimum_min=None,published_minimum_seconds=None,
            operation_verified=False,directed_rules=deepcopy(x["directed_rules"])))
    b,d=c["base_id"],c["destination_id"]
    origin,target=(b,d) if c["direction"]=="outbound" else (d,b)
    return dict(id=review_id(r),base_id=origin,destination_id=target,
        service_date=c["service_date"],review_status="reviewed_crossfeed_gtfs_rows",
        legs=legs,connections=links,duration_seconds=c["duration_seconds"],
        operation_verified=False,independent_crosscheck=False)


def build_row(r):
    c=r["candidate"]; d=detail(r); a,b=d["legs"][0],d["legs"][-1]
    rail=all(l["mode"]=="rail" for l in d["legs"])
    elapsed=d["duration_seconds"]; minutes=elapsed//60
    row=dict(base_id=d["base_id"],destination_id=d["destination_id"],
        direction_scope="base_to_destination" if c["direction"]=="outbound" else "destination_to_base",
        mode="rail" if rail else "multimodal",kind=COMPOSED_KIND if rail else MULTI_KIND,
        duration_kind="composed_schedule_elapsed" if rail else DURATION,
        duration_min=minutes,average_min=None,price_range_eur=None,price_scope=None,
        source_url=a["source_url"],checked_at=CHECKED,service_date=c["service_date"],
        origin_station=a["origin_station"],destination_station=b["destination_station"],
        service_sample=dict(date=c["service_date"],departure_local=a["departure"],arrival_local=b["arrival"],
                            duration_min=minutes,transfers=len(d["legs"])-1),
        valid_for_2027=False,return_verified=False,composition_id=review_id(r),
        base04e_international_review_id=review_id(r),
        notes="BASE04E: cadeia internacional datada de publicações GTFS, terminais e horários preservados; margens de transferência editoriais. Amostra de janeiro de 2027, não mínimo, frequência, preço, garantia de conexão ou operação no período da viagem.")
    if not rail:
        row["duration_seconds"]=elapsed
    return row


@lru_cache(maxsize=1)
def _indexes():
    records={review_id(p[r]):p[r] for p in _registry()["pairs"] for r in ("outbound","inbound")}
    rows={k:build_row(v) for k,v in records.items()}
    require(len(rows)==50 and len({(r["base_id"],r["destination_id"]) for r in rows.values()})==50
            and sum(r["mode"]=="rail" for r in rows.values())==42)
    return records,rows


def candidate_rows():
    return deepcopy(list(_indexes()[1].values()))


def validate_review(row):
    require(exact_equal(row,_indexes()[1].get(row.get(MARKER))))


def validate_composition(row):
    validate_review(row)
    require(row["kind"]==COMPOSED_KIND and row["mode"]=="rail" and row["composition_id"]==row[MARKER])
    return detail(_indexes()[0][row[MARKER]])


def validate_multimodal(row):
    validate_review(row)
    require(row["kind"]==MULTI_KIND and row["mode"]=="multimodal" and row["composition_id"]==row[MARKER])
    return detail(_indexes()[0][row[MARKER]])
