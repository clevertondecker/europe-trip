"""Pinned P811 bus and bus/rail documentary rows for candidate evaluation only."""
import base64
from copy import deepcopy
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import zipfile
from rec06_data62_direct import exact_equal
from rec06_data52_multimodal import KIND, DURATION
from tools.base04e_chatenois_registry import validate_registry, validate_direction, SOURCE
from tools.base04e_chatenois_feeder import require

DATA=Path(__file__).resolve().parent/"data/base04e_chatenois_registry_2027_01.zip.b64"
ZIP_SHA="bed83c31bf8537bf825d55005c17598ff1faf68ff62726912d0f263d4cb3e980"
PAYLOAD_SHA="177409042ff514f89bf25a4465dde7eda6b81b7b4c8063a3588a7c1b8081ed02"
MARKER="base04e_chatenois_review_id"
CHECKED="2026-12-16"


@lru_cache(maxsize=1)
def _registry():
    raw=base64.b64decode("".join(DATA.read_text(encoding="ascii").split()),validate=True)
    require(hashlib.sha256(raw).hexdigest()==ZIP_SHA)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(z.namelist()==["registry.json"])
        data=json.loads(z.read("registry.json"))
    require(data["payload_sha256"]==PAYLOAD_SHA)
    return validate_registry(data)


def clock(s):
    require(type(s) is int and 0<=s<86400)
    return f"{s//3600:02}:{s%3600//60:02}:{s%60:02}"


def review_id(r):
    return f'base04e-chatenois-{r["destination_id"]}-{r["direction"]}-{r["service_date"]}'


def detail(r):
    raw=validate_direction(r)
    legs=[]
    for i,(l,c) in enumerate(zip(raw,r["captures"])):
        a,b=c["stops"]
        legs.append(dict(capture_id=f'{review_id(r)}:{i}',mode="bus" if l["route_type"]=="3" else "rail",
                         service="P811" if l["route_type"]=="3" else str(l.get("trip_short_name") or c["trip"]["trip_headsign"]),
                         origin_station=a["stop_name"],destination_station=b["stop_name"],
                         origin_binding=l["origin_id"],destination_binding=l["destination_id"],
                         departure=clock(l["departure_seconds"]),arrival=clock(l["arrival_seconds"]),
                         source_url=SOURCE,origin_stop_id=a["stop_id"],destination_stop_id=b["stop_id"]))
    links=[]
    for c in r["connections"]:
        k=c["connection"]
        links.append(dict(station_id=k["hub"],wait_seconds=k["wait_seconds"],
                          editorial_minimum_seconds=k["minimum_seconds"],
                          basis=k["status"],published_minimum_seconds=None,operation_verified=False,
                          directed_rules=deepcopy(c["directed_rules"])))
    return dict(legs=legs,connections=links,duration_seconds=r["duration_seconds"],
                operation_verified=False,independent_crosscheck=False)


def build_row(r):
    d=detail(r); a,b=d["legs"][0],d["legs"][-1]; direct=len(d["legs"])==1
    elapsed=d["duration_seconds"]; minutes=(elapsed+59)//60
    if direct:
        require(elapsed%60==0)
    row=dict(base_id=a["origin_binding"],destination_id=b["destination_binding"],
             direction_scope="base_to_destination" if r["direction"]=="outbound" else "destination_to_base",
             mode="multimodal",kind="official_bus_timetable" if direct else KIND,
             duration_kind="service_duration" if direct else DURATION,duration_min=minutes,
             average_min=None,price_range_eur=None,price_scope=None,
             source_url=SOURCE,checked_at=CHECKED,service_date=r["service_date"],
             origin_station=a["origin_station"],destination_station=b["destination_station"],
             service_sample=dict(date=r["service_date"],departure_local=a["departure"],arrival_local=b["arrival"],
                                 duration_min=minutes,transfers=len(d["legs"])-1),
             valid_for_2027=False,return_verified=False,
             notes=("BASE04E: ônibus P811 datado, referência de duração, não mínimo. " if direct else
                    "BASE04E: composição ônibus P811 e trem em Sélestat; regra direcional na ida e hipótese de intercâmbio físico na volta, sem inverter regra publicada. ")+
                   "Amostra Fluo de janeiro de 2027, não confirma operação, frequência, preço, conexão ou período da viagem.")
    row[MARKER]=review_id(r)
    if not direct:
        row.update(composition_id=review_id(r),duration_seconds=elapsed)
    return row


@lru_cache(maxsize=1)
def _indexes():
    records={review_id(p[role]):p[role] for p in _registry()["pairs"] for role in ("outbound","inbound")}
    rows={k:build_row(v) for k,v in records.items()}
    require(len(rows)==10 and sum(r["kind"]==KIND for r in rows.values())==8)
    return records,rows


def candidate_rows():
    return deepcopy(list(_indexes()[1].values()))


def validate_review(row):
    require(exact_equal(row,_indexes()[1].get(row.get(MARKER))))


def validate_multimodal(row):
    validate_review(row)
    require(row["kind"]==KIND and row["composition_id"]==row[MARKER])
    return detail(_indexes()[0][row[MARKER]])
