"""DATA63 reviewed nominal rail chains; reuse existing crossfeed validator."""
import json
from pathlib import Path
from math import cos, hypot, radians
from rec06_data60_gtfs import _validate_chain_shape
from rec06_data52_crossfeed import minute

_RAW = json.loads((Path(__file__).resolve().parent / "data/rec06_data63_reviewed_gtfs_2026_12.json").read_text(encoding="utf-8"))
DAY = _RAW["service_date"]
CHECKED = _RAW["checked_at"]
FEEDS = {k:tuple(v[:4]) for k,v in _RAW["feeds"].items()}
STOPS = {(f,sid):(label,parent,place) for f,sid,label,parent,place,_,_ in _RAW["stops"]}
COORDS = {(f,sid):(lat,lon) for f,sid,_,_,_,lat,lon in _RAW['stops']}
LINKS = {('sncf','StopPoint:OCETrain TER-85000109','germany_regional','dn0x'),
         ('germany_regional','dn0x','sncf','StopPoint:OCETrain TER-85000109'),
         ('sncf','StopPoint:OCETrain TER-85000109','germany_long_supp','dn0x'),
         ('germany_long_supp','dn0x','sncf','StopPoint:OCETrain TER-85000109')}

def endpoint(feed, p):
    return [*p[:3], p[3] or '0', p[4] or '0'] if feed in ('germany_regional','germany_long_supp') else p

CAPTURES = {}
for cid,(f,service,trip,route,agency,kind,cal,a,b) in _RAW["captures"].items():
    if not cid.startswith("data63-"):
        raise ValueError("DATA63 capture namespace")
    source,digest,run,artifact = FEEDS[f]
    CAPTURES[cid] = dict(feed=f,service=service,trip_id=trip,route_id=route,agency_id=agency,route_type=kind,
        calendar=cal,origin=endpoint(f,a),destination=endpoint(f,b),frequency_templates=[],source_url=source,feed_sha256=digest,
        run_id=run,artifact_id=artifact,access_method="reviewed_gtfs_rows",service_date=DAY)
CHAINS,ROLES,CONNECTIONS = {},{},{}
for a,b,role,ids,minimums in _RAW["chains"]:
    _validate_chain_shape(a,b,role,ids,minimums,CHAINS)
    CHAINS[a,b] = ids
    ROLES[a,b] = role
    for lid,rid,published in zip(ids,ids[1:],minimums):
        left,right = CAPTURES[lid],CAPTURES[rid]
        f,sid = left["feed"],left["destination"][0]
        g,tid = right["feed"],right["origin"][0]
        station,_,place = STOPS[f,sid]
        other,_,target = STOPS[g,tid]
        if place != target or published is not None:
            raise ValueError("Unreviewed DATA63 transfer")
        if (f,sid)!=(g,tid):
            if (f,sid,g,tid) not in LINKS or station != "Basel SBB" or other != station:
                raise ValueError("Unreviewed DATA63 cross-feed station")
            lat,lon=COORDS[f,sid]
            lat2,lon2=COORDS[g,tid]
            if 111000*hypot(lat-lat2,(lon-lon2)*cos(radians(lat)))>100:
                raise ValueError("DATA63 station coordinate mismatch")
        CONNECTIONS[lid,rid] = (station,place,20,published)


def composition_id(a,b):
    return f"data63-gtfs-{a}-{b}-{DAY}"

def build_row(key):
    ids = CHAINS[key]
    first,last = CAPTURES[ids[0]],CAPTURES[ids[-1]]
    dep,arr = first["origin"][2],last["destination"][2]
    elapsed = minute(arr)-minute(dep)
    note = ("Restrição temporária Offenburg–Kehl conhecida; amostra nominal não confirma circulação na data. "
            if "kehl" in key else "")
    return dict(base_id=key[0],destination_id=key[1],direction_scope=ROLES[key],mode="rail",
        kind="official_composed_rail_schedule",duration_kind="composed_schedule_elapsed",duration_min=elapsed,
        average_min=None,price_range_eur=None,price_scope=None,source_url=first["source_url"],
        checked_at=CHECKED,service_date=DAY,origin_station=STOPS[first["feed"],first["origin"][0]][0],
        destination_station=STOPS[last["feed"],last["destination"][0]][0],composition_id=composition_id(*key),
        service_sample=dict(date=DAY,departure_local=dep,arrival_local=arr,duration_min=elapsed,transfers=len(ids)-1),
        valid_for_2027=False,return_verified=False,
        notes=("DATA63: amostra dominical nominal SNCF/DELFI via Strasbourg e Basel SBB; margem editorial de conexão. " if "lorrach" in key else "DATA63: amostra dominical nominal SNCF/DELFI via Basel SBB; margem editorial de conexão. " if "saint_louis" in key and any(p in key for p in ("offenburg","baden_baden","karlsruhe")) else "DATA63: amostra dominical nominal SNCF via Strasbourg; margem editorial de conexão. ")+note+
            "Não é mínimo, garantia de operação, frequência, preço ou disponibilidade em 2027.")
