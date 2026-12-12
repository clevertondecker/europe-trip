"""DATA63 alternate-Sunday reviewed rail samples (13 December only)."""
import json
from pathlib import Path
from math import cos, hypot, radians
from rec06_data60_gtfs import _validate_chain_shape
from rec06_data52_crossfeed import minute

_RAW = json.loads((Path(__file__).resolve().parent / "data/rec06_data63_nominal_gtfs_2026_12.json").read_text(encoding="utf-8"))
DAY = _RAW["service_date"]
CHECKED = _RAW["checked_at"]
if DAY != "2026-12-13":
    raise ValueError("Invalid alternate Sunday")
FEEDS = {f:tuple(v[:4]) for f,v in _RAW["feeds"].items()}
STOPS = {(f,s):(label,parent,place) for f,s,label,parent,place,_,_ in _RAW["stops"]}
COORDS = {(f,s):(lat,lon) for f,s,_,_,_,lat,lon in _RAW["stops"]}
GROUPS = {
    "strasbourg": {("sncf","StopPoint:OCETrain TER-87212027"),("sncf","StopPoint:OCEICE-87212027"),
                   ("sncf","StopPoint:OCETGV INOUI-87212027"),("germany_regional","8sir")},
    "offenburg": {("sncf","StopPoint:OCETrain TER-80143099"),("germany_regional","4uy7"),("germany_long","4uy7")},
}
NOTES = "DATA63: amostra dominical nominal SNCF/DELFI em 13/12/2026 via Strasbourg, margem editorial de 20 min; serviço de longa distância pode exigir reserva. Não é mínimo, garantia de operação, frequência, preço ou disponibilidade em 2027."

def endpoint(feed, p):
    return [*p[:3], p[3] or "0", p[4] or "0"] if feed in ("germany_regional","germany_long") else p

CAPTURES = {}
for cid,(f,service,trip,route,agency,kind,cal,a,b) in _RAW["captures"].items():
    if not cid.startswith("data63-nominal-") or kind != "2" or "OCECar" in a[0]+b[0] or ":CTE:" in trip:
        raise ValueError("Invalid nominal rail capture")
    source,digest,run,artifact = FEEDS[f]
    CAPTURES[cid] = dict(feed=f,service=service,trip_id=trip,route_id=route,agency_id=agency,route_type=kind,
        calendar=cal,origin=endpoint(f,a),destination=endpoint(f,b),frequency_templates=[],source_url=source,
        feed_sha256=digest,run_id=run,artifact_id=artifact,access_method="reviewed_gtfs_rows",service_date=DAY)

CHAINS,ROLES,CONNECTIONS = {},{},{}
for a,b,role,ids,minimums in _RAW["chains"]:
    _validate_chain_shape(a,b,role,ids,minimums,CHAINS)
    CHAINS[a,b],ROLES[a,b] = ids,role
    for lid,rid,published in zip(ids,ids[1:],minimums):
        l,r = CAPTURES[lid],CAPTURES[rid]
        left,right = (l["feed"],l["destination"][0]),(r["feed"],r["origin"][0])
        name,parent,place = STOPS[left]
        other,other_parent,target = STOPS[right]
        if place != target or name != other or published is not None or not {left,right} <= GROUPS.get(place,set()):
            raise ValueError("Unreviewed nominal interchange")
        if left[0] == right[0] and left != right and (not parent or parent != other_parent):
            raise ValueError("Nominal platform parent mismatch")
        lat,lon = COORDS[left]
        lat2,lon2 = COORDS[right]
        if 111000*hypot(lat-lat2,(lon-lon2)*cos(radians(lat))) > 100:
            raise ValueError("Nominal station coordinate mismatch")
        CONNECTIONS[lid,rid] = (name,place,20,None)

def composition_id(a,b):
    return f"data63-gtfs-{a}-{b}-{DAY}"

def build_row(key):
    ids = CHAINS[key]
    first,last = CAPTURES[ids[0]],CAPTURES[ids[-1]]
    dep,arr = first["origin"][2],last["destination"][2]
    elapsed = minute(arr)-minute(dep)
    return dict(base_id=key[0],destination_id=key[1],direction_scope=ROLES[key],mode="rail",
        kind="official_composed_rail_schedule",duration_kind="composed_schedule_elapsed",duration_min=elapsed,
        average_min=None,price_range_eur=None,price_scope=None,source_url=first["source_url"],
        checked_at=CHECKED,service_date=DAY,origin_station=STOPS[first["feed"],first["origin"][0]][0],
        destination_station=STOPS[last["feed"],last["destination"][0]][0],composition_id=composition_id(*key),
        service_sample=dict(date=DAY,departure_local=dep,arrival_local=arr,duration_min=elapsed,transfers=len(ids)-1),
        valid_for_2027=False,return_verified=False,notes=NOTES)
