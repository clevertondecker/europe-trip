"""DATA63 seasonal L500 + exact SNCF continuation, documentary evidence only."""
from datetime import date
from rec06_data52_multimodal import CAPTURES as BUS_CAPTURES, validate_capture as validate_bus, SHUTTLE, DAY, KIND, DURATION, seconds
from rec06_data52_crossfeed import validate_capture
from rec06_data63_gtfs import FEEDS, STOPS
from rec06_data62_direct import exact_equal

KEY = ("haut_koenigsbourg","saint_louis")
CHECKED = "2026-12-12"
RAIL = ["sncf","96227","OCESN96227F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::87212027:85000109:6:1738:20261220",
        "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:","1187","2",["000161",None,None,None,[["20261220","1"]]],
        ["StopPoint:OCETrain TER-87214056",1,"16:41","0","0"],["StopPoint:OCETrain TER-87182139",4,"17:30","0","0"]]

def require(ok):
    if not ok:
        raise ValueError("Invalid DATA63 seasonal multimodal return")

def build_detail():
    bus=BUS_CAPTURES["l500"]
    a,b=validate_bus(bus,DAY)
    f,service,trip,route,agency,kind,cal,origin,dest=RAIL
    url,digest,run,artifact=FEEDS[f]
    capture=dict(feed=f,service=service,trip_id=trip,route_id=route,agency_id=agency,route_type=kind,
                 calendar=cal,origin=origin,destination=dest,frequency_templates=[],source_url=url,
                 feed_sha256=digest,run_id=run,artifact_id=artifact,service_date=DAY,access_method="reviewed_gtfs_rows")
    c,d=validate_capture(capture,date.fromisoformat(DAY),feeds=FEEDS,stops=STOPS)
    require(a[1]==KEY[0] and b[1]==c[2]=="selestat" and d[2]==KEY[1]
            and b[0]=="Sélestat Gare SNCF" and c[0]=="Sélestat"
            and origin[0]=="StopPoint:OCETrain TER-87214056")
    legs=[dict(capture_id="data63-l500",mode="bus",service=bus["service"],origin_station=a[0],destination_station=b[0],
               origin_binding=a[1],destination_binding=b[1],departure=bus["origin"][2],arrival=bus["destination"][2],source_url=SHUTTLE),
          dict(capture_id="data63-ter96227",mode="rail",service="TER "+service,origin_station=c[0],destination_station=d[0],
               origin_binding=c[2],destination_binding=d[2],departure=origin[2]+":00",arrival=dest[2]+":00",source_url=url)]
    wait=seconds(legs[1]["departure"])-seconds(legs[0]["arrival"])
    require(wait>=1800)
    elapsed=seconds(legs[-1]["arrival"])-seconds(legs[0]["departure"])
    return dict(legs=legs,connections=[dict(station_id="selestat",wait_seconds=wait,editorial_minimum_seconds=1800,
                basis="published_possible_interchange_not_minimum",published_minimum_seconds=None,operation_verified=False)],
                duration_seconds=elapsed,operation_verified=False,independent_crosscheck=False)

def build_row():
    d=build_detail()
    first,last=d["legs"]
    duration=(d["duration_seconds"]+59)//60
    return dict(base_id=KEY[0],destination_id=KEY[1],direction_scope="destination_to_base",mode="multimodal",
                kind=KIND,duration_kind=DURATION,duration_min=duration,duration_seconds=d["duration_seconds"],
                average_min=None,price_range_eur=None,price_scope=None,source_url=SHUTTLE,
                checked_at=CHECKED,service_date=DAY,origin_station=first["origin_station"],destination_station=last["destination_station"],
                composition_id=f"data63-multimodal-{KEY[0]}-{KEY[1]}-{DAY}",
                service_sample=dict(date=DAY,departure_local=first["departure"],arrival_local=last["arrival"],duration_min=duration,transfers=1),
                valid_for_2027=False,return_verified=False,
                notes="DATA63: Fluo 500, tabela sazonal de inverno p. 1 (20/12/2026, dia laranja) e TER 96227, conexão em Sélestat Gare SNCF de 36 min, margem editorial de 30 min; não confirma operação, mínimo, frequência, preço ou disponibilidade em 2027.")

def validate_multimodal(row):
    require(exact_equal(row,build_row()))
    return build_detail()
