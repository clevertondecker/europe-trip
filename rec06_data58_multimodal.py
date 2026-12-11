"""DATA58: exact rail + BreizhGo 507 samples, not operational guarantees."""
from datetime import date, time
from math import cos, hypot, radians
from rec06_data58_gtfs import CAPTURES, FEEDS, STOPS, COORDS, CONNECTIONS, DAY, CHECKED
from rec06_data52_crossfeed import validate_capture
from rec06_data52_multimodal import KIND, DURATION

BUS_ID = "data58-bus-507"
BUS_SOURCE = "https://transport.data.gouv.fr/resources/81463"
BUS = {
    "source_url": BUS_SOURCE,
    "archive_sha256": "734651d6d4b9ff1c4e7b4f0ba84ed09c9c73944b9e860278d4cf530ba3c2ddcb",
    "run_id": 48826627527, "artifact_id": 16544633347,
    "route_id": "L7_13", "agency_id": "3", "route_type": "200",
    "trip_id": "148865{L7_13}-Breizhgo Sept 26 VS V2_01_DF",
    "service_id": "10210:110-20-127", "calendar": ("20261220", "20270509", "1111111"),
    "exceptions": (), "frequency_templates": (),
    "origin": ("23834$3", 1, "15:40:00", "0", "1"),
    "destination": ("40002", 9, "16:57:00", "0", "0"),
    "origin_coords": (48.103781,-1.670566),
    "destination_coords": (48.4539,-2.04837),
}
ACCESS_SOURCE = "https://www.garesetconnexions.sncf/sites/default/files/2022-10/PLANRENNESN0.pdf"
OPERATOR_SOURCE = "https://www.breizhgo.bzh/actualites/rennes-certaines-lignes-breizhgo-vont-evoluer-compter-du-4-juillet"
CHAINS = {
    ("reims","dinan"): ("data58-c07","data58-c08",BUS_ID),
    ("arras","dinan"): ("data58-c10","data58-c11",BUS_ID),
}
def composition_id(a,b):
    return f"data58-multimodal-{a}-{b}-{DAY}"

def require(ok):
    if not ok:
        raise ValueError("Invalid DATA58 reviewed multimodal composition")

def seconds(clock):
    t = time.fromisoformat(clock)
    require(t.tzinfo is None)
    return t.hour*3600+t.minute*60+t.second

def _bus_leg():
    a,b = BUS["origin"],BUS["destination"]
    start,end,weekdays = BUS["calendar"]
    day = date.fromisoformat(DAY)
    require(start <= day.strftime("%Y%m%d") <= end and weekdays[day.weekday()] == "1"
            and not BUS["exceptions"] and not BUS["frequency_templates"]
            and BUS["route_type"] == "200" and a[1] < b[1]
            and a[3] == b[4] == "0" and seconds(a[2]) < seconds(b[2]))
    return dict(capture_id=BUS_ID, mode="bus", service="BreizhGo 507",
                origin_station="Gare routière", destination_station="Place /Duclos",
                origin_binding="rennes", destination_binding="dinan",
                departure=a[2], arrival=b[2], source_url=BUS_SOURCE)

def _rail_leg(cid):
    c = CAPTURES[cid]
    a,b = validate_capture(c,date.fromisoformat(DAY),feeds=FEEDS,stops=STOPS)
    return dict(capture_id=cid, mode="rail",service=c["service"],
                origin_station=a[0],destination_station=b[0],
                origin_binding=a[2],destination_binding=b[2],
                departure=c["origin"][2]+":00",arrival=c["destination"][2]+":00",
                source_url=c["source_url"])

def validate_multimodal(row):
    try:
        key=row["base_id"],row["destination_id"]
        ids=CHAINS[key]
        require(row["composition_id"]==composition_id(*key)
                and row["direction_scope"]=="base_to_destination"
                and row["kind"]==KIND and row["duration_kind"]==DURATION
                and row["mode"]=="multimodal" and row["service_date"]==DAY
                and row["checked_at"]==CHECKED and row["valid_for_2027"] is False
                and row["return_verified"] is False and row["average_min"] is None
                and row["price_range_eur"] is None and row["price_scope"] is None
                and not any(k in row for k in ("source_crosscheck","legacy_reconciliation",
                    "connection_review","capture_origin","weekday_sample")))
        legs=[_rail_leg(cid) for cid in ids[:-1]]+[_bus_leg()]
        links=[]
        for a,b in zip(legs,legs[1:]):
            require(a["destination_binding"]==b["origin_binding"])
            left,right=a["capture_id"],b["capture_id"]
            wait=seconds(b["departure"])-seconds(a["arrival"])
            if right==BUS_ID:
                capture=CAPTURES[left]
                sid=capture["destination"][0]
                require(left in ("data58-c08","data58-c11") and capture["feed"]=="sncf"
                        and sid=="StopPoint:OCETGV INOUI-87471003"
                        and BUS["origin"][0]=="23834$3" and a["destination_binding"]=="rennes")
                lat,lon=COORDS["sncf",sid]
                lat2,lon2=BUS["origin_coords"]
                require(111000*hypot(lat-lat2,(lon-lon2)*cos(radians(lat)))<=200)
                # Official station plan has Gare Routière exit. 30 min is an
                # editorial margin, NOT a measured walking time or published rule.
                minimum=1800
                basis="reviewed_interchange_pole_not_minimum"
            else:
                _,binding,min_minutes,published=CONNECTIONS[left,right]
                require(binding==a["destination_binding"] and published is None)
                minimum=min_minutes*60
                basis="reviewed_interchange_pole_not_minimum"
            require(wait>=minimum>=1200)
            links.append(dict(station_id=a["destination_binding"],wait_seconds=wait,
                              editorial_minimum_seconds=minimum,basis=basis,
                              published_minimum_seconds=None,operation_verified=False))
        first,last=legs[0],legs[-1]
        elapsed=seconds(last["arrival"])-seconds(first["departure"])
        minutes=(elapsed+59)//60
        require(first["origin_binding"]==key[0] and last["destination_binding"]==key[1]
                and row["origin_station"]==first["origin_station"]
                and row["destination_station"]==last["destination_station"]
                and row["source_url"]==first["source_url"]
                and type(row["duration_min"]) is int and row["duration_min"]==minutes
                and type(row["duration_seconds"]) is int and row["duration_seconds"]==elapsed
                and row["service_sample"]==dict(date=DAY,departure_local=first["departure"],
                    arrival_local=last["arrival"],duration_min=minutes,transfers=2)
                and type(row["service_sample"]["duration_min"]) is int
                and type(row["service_sample"]["transfers"]) is int)
        return dict(legs=legs,connections=links,duration_seconds=elapsed,
                    operation_verified=False,independent_crosscheck=False)
    except (KeyError,TypeError,IndexError,AttributeError) as exc:
        raise ValueError("Invalid DATA58 reviewed multimodal composition") from exc
