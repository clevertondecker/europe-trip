"""DATA63 reviewed nominal rail chains; reuse existing crossfeed validator."""
import json
from pathlib import Path
from rec06_data52_crossfeed import minute

_RAW = json.loads((Path(__file__).resolve().parent / "data/rec06_data63_reviewed_gtfs_2026_12.json").read_text(encoding="utf-8"))
DAY = _RAW["service_date"]
CHECKED = _RAW["checked_at"]
FEEDS = {k:tuple(v[:4]) for k,v in _RAW["feeds"].items()}
STOPS = {(f,sid):(label,parent,place) for f,sid,label,parent,place,_,_ in _RAW["stops"]}
CAPTURES = {}
for cid,(f,service,trip,route,agency,kind,cal,a,b) in _RAW["captures"].items():
    source,digest,run,artifact = FEEDS[f]
    CAPTURES[cid] = dict(feed=f,service=service,trip_id=trip,route_id=route,agency_id=agency,route_type=kind,
        calendar=cal,origin=a,destination=b,frequency_templates=[],source_url=source,feed_sha256=digest,
        run_id=run,artifact_id=artifact,access_method="reviewed_gtfs_rows",service_date=DAY)
CHAINS,ROLES,CONNECTIONS = {},{},{}
for a,b,role,ids,minimums in _RAW["chains"]:
    if (a,b) in CHAINS or len(ids)!=2 or len(set(ids))!=2 or minimums != [None]:
        raise ValueError("Invalid DATA63 chain")
    CHAINS[a,b] = ids
    ROLES[a,b] = role
    left,right = (CAPTURES[c] for c in ids)
    f,sid = left["feed"],left["destination"][0]
    if (f,sid)!=(right["feed"],right["origin"][0]):
        raise ValueError("DATA63 exact same stop required")
    station,_,place = STOPS[f,sid]
    CONNECTIONS[tuple(ids)] = (station,place,20,None)

def composition_id(a,b):
    return f"data63-gtfs-{a}-{b}-{DAY}"

def build_row(key):
    first,last = (CAPTURES[c] for c in CHAINS[key])
    dep,arr = first["origin"][2],last["destination"][2]
    elapsed = minute(arr)-minute(dep)
    note = ("Restrição temporária Offenburg–Kehl conhecida; amostra nominal não confirma circulação na data. "
            if "kehl" in key else "")
    return dict(base_id=key[0],destination_id=key[1],direction_scope=ROLES[key],mode="rail",
        kind="official_composed_rail_schedule",duration_kind="composed_schedule_elapsed",duration_min=elapsed,
        average_min=None,price_range_eur=None,price_scope=None,source_url=first["source_url"],
        checked_at=CHECKED,service_date=DAY,origin_station=STOPS[first["feed"],first["origin"][0]][0],
        destination_station=STOPS[last["feed"],last["destination"][0]][0],composition_id=composition_id(*key),
        service_sample=dict(date=DAY,departure_local=dep,arrival_local=arr,duration_min=elapsed,transfers=1),
        valid_for_2027=False,return_verified=False,
        notes="DATA63: amostra dominical nominal SNCF via Strasbourg; margem editorial de conexão. "+note+
            "Não é mínimo, garantia de operação, frequência, preço ou disponibilidade em 2027.")
