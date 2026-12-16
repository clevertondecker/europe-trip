"""Pinned BASE04E village documentary evidence, isolated from global REC06.

The reviewed archive is immutable; no claim of operational verification.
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
from rec06_data52_multimodal import KIND, DURATION
from tools.base04e_week_registry import digest
from tools.base04e_village_review import ARTIFACT, ZIP_SHA as SOURCE_ZIP_SHA, SOURCE_SHA, TARGETS, endpoint_ok
from tools.base04e_normal_week import BASES, pair_samples
from tools.base04a_corridor_compose import effective_rail

DATA = Path(__file__).resolve().parent / "data/base04e_village_registry_2027_01.zip.b64"
ZIP_SHA = "e4ac15ff7374f3039d78ee8789e3e8e14e1b018e665ca709a86a0f0e406d4107"
PAYLOAD_SHA = "9ffae107dc65b780455e1ed7512b4202d0b92d34982dd2e324ed778f05c9e242"
SOURCE = "https://transport.data.gouv.fr/resources/83634"
MARKER = "base04e_village_review_id"
CHECKED = "2026-12-16"


def require(ok):
    if not ok:
        raise ValueError("Invalid BASE04E village documentary evidence")


def clock(seconds):
    require(type(seconds) is int and 0 <= seconds < 86400)
    return f"{seconds//3600:02}:{seconds%3600//60:02}:{seconds%60:02}"


def validate_registry(data):
    require(data["schema_version"]==1 and data["scope"]=="village_documentary_review_pending_admission"
            and data["source_artifact"]==ARTIFACT and data["source_zip_sha256"]==SOURCE_ZIP_SHA
            and data["source_sha256"]==SOURCE_SHA and data["admitted_count"]==0
            and data["return_verified"] is False and data["valid_for_2027"] is False
            and data["independent_corroboration"] is False and not data["rejections"])
    require(data["payload_sha256"]==PAYLOAD_SHA==digest({k:v for k,v in data.items() if k!="payload_sha256"}))
    keys=[]
    for p in data["pairs"]:
        b,d,t=p["base_id"],p["destination_id"],p["service_date"]
        keys.append((b,d))
        a,z=(p[r]["candidate"] for r in ("outbound","inbound"))
        for role,c in (("outbound",a),("inbound",z)):
            require((c["base_id"],c["destination_id"],c["service_date"],c["direction"])==(b,d,t,role)
                    and c["promoted"] is False and c["return_verified"] is False and c["valid_for_2027"] is False)
            raw=p[role]
            require(len(raw["captures"])==len(c["legs"])>=2
                    and len(raw["connections"])==len(c["connections"])==len(c["legs"])-1)
            require(any(not effective_rail(l) for l in c["legs"]))
            for leg,cap in zip(c["legs"],raw["captures"]):
                require(leg==cap["leg"] and all(endpoint_ok(leg[s+"_id"],stop,leg)
                       for s,stop in zip(("origin","destination"),cap["stops"])))
            for link,expected in zip(raw["connections"],c["connections"]):
                require(link["connection"]==expected and expected["wait_seconds"]>=expected["minimum_seconds"]>=1200)
        pair=pair_samples([a],[z],p["limit_minutes"]*60)
        require(pair is not None and pair[0]==p["stay_seconds"])
    require(len(keys)==15 and set(keys)=={(b,d) for b in BASES for d in TARGETS})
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
    return f'base04e-village-{c["base_id"]}-{c["destination_id"]}-{c["direction"]}-{c["service_date"]}'


def detail(r):
    c=r["candidate"]
    legs=[]
    for i,cap in enumerate(r["captures"]):
        l=cap["leg"]; a,b=cap["stops"]
        rail=effective_rail(l)
        legs.append(dict(capture_id=f"{review_id(r)}:{i}",mode="rail" if rail else "bus",
            service=str(l.get("trip_short_name") or cap["trip"].get("trip_headsign") or l["trip_id"]) if rail else l["route_short_name"],
            origin_station=a["stop_name"],destination_station=b["stop_name"],
            origin_binding=l["origin_id"],destination_binding=l["destination_id"],
            departure=clock(l["departure_seconds"]),arrival=clock(l["arrival_seconds"]),
            source_url=SOURCE,origin_stop_id=a["stop_id"],destination_stop_id=b["stop_id"]))
    links=[]
    for x in r["connections"]:
        k=x["connection"]
        links.append(dict(station_id=k["hub"],wait_seconds=k["wait_seconds"],
            editorial_minimum_seconds=k["minimum_seconds"],basis=k["status"],
            published_minimum_seconds=None,operation_verified=False,directed_rules=deepcopy(x["directed_rules"])))
    return dict(legs=legs,connections=links,duration_seconds=c["duration_seconds"],
                operation_verified=False,independent_crosscheck=False)


def build_row(r):
    c=r["candidate"]; d=detail(r); a,b=d["legs"][0],d["legs"][-1]
    elapsed=d["duration_seconds"]; minutes=(elapsed+59)//60
    return dict(base_id=a["origin_binding"],destination_id=b["destination_binding"],
        direction_scope="base_to_destination" if c["direction"]=="outbound" else "destination_to_base",
        mode="multimodal",kind=KIND,duration_kind=DURATION,duration_min=minutes,duration_seconds=elapsed,
        average_min=None,price_range_eur=None,price_scope=None,source_url=SOURCE,checked_at=CHECKED,
        service_date=c["service_date"],origin_station=a["origin_station"],destination_station=b["destination_station"],
        service_sample=dict(date=c["service_date"],departure_local=a["departure"],arrival_local=b["arrival"],
                            duration_min=minutes,transfers=len(d["legs"])-1),
        valid_for_2027=False,return_verified=False,composition_id=review_id(r),
        base04e_village_review_id=review_id(r),
        notes="BASE04E: composição multimodal datada a partir de linhas Fluo e estações revisadas; margens de transferência editoriais, sem garantia de conexão. Amostra de janeiro de 2027, não mínimo, frequência, preço ou confirmação de operação no período da viagem.")


@lru_cache(maxsize=1)
def _indexes():
    records={review_id(p[r]):p[r] for p in _registry()["pairs"] for r in ("outbound","inbound")}
    rows={k:build_row(v) for k,v in records.items()}
    require(len(rows)==30 and len({(r["base_id"],r["destination_id"]) for r in rows.values()})==30)
    return records,rows


def candidate_rows():
    return deepcopy(list(_indexes()[1].values()))


def validate_review(row):
    require(exact_equal(row,_indexes()[1].get(row.get(MARKER))))


def validate_multimodal(row):
    validate_review(row)
    require(row["kind"]==KIND and row["composition_id"]==row[MARKER])
    return detail(_indexes()[0][row[MARKER]])
