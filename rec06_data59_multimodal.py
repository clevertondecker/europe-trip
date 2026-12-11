"""DATA59: four reviewed returns with distinct intermodal poles in Rennes/Paris.
Fixed documentary samples, no operational or walking-time guarantee.
"""
from datetime import date, time
from rec06_data52_crossfeed import validate_capture
from rec06_data52_multimodal import KIND, DURATION
from rec06_data59_gtfs import DAY, CHECKED, FEEDS as RAIL_FEEDS

FEEDS = {
    "sncf": RAIL_FEEDS["sncf"],
    "sncf_final": ("https://transport.data.gouv.fr/datasets/horaires-sncf",
                   RAIL_FEEDS["sncf"][1],48835788163,16551317457),
    "idfm": ("https://transport.data.gouv.fr/resources/80921",
             "5dde129c154fc0f94e47c5378d28cf60a66d388bde747abd3205196d0699f821",
             48834760780,16550012758),
    "breizhgo": ("https://transport.data.gouv.fr/resources/81463",
                 "734651d6d4b9ff1c4e7b4f0ba84ed09c9c73944b9e860278d4cf530ba3c2ddcb",
                 48826627527,16544633347),
}
# Explicit physical station bindings, not generic city matches.
STOPS = {}
for code,name,binding in (
    ("87471003","Rennes","rennes"),("87478107","Saint-Malo","saint_malo"),
    ("87391003","Paris Montparnasse Hall 1 - 2","paris_montparnasse"),
    ("87113001","Paris Est","paris_est"),("87171009","Reims","reims"),
    ("87271007","Paris Gare du Nord","paris_nord"),("87342014","Arras","arras")):
    STOPS["sncf","StopPoint:OCETGV INOUI-"+code]=(name,"StopArea:OCE"+code,binding)
STOPS.update({
    ("idfm","IDFM:462996"):("Montparnasse Bienvenue","IDFM:71139","paris_montparnasse"),
    ("idfm","IDFM:463022"):("Gare de l'Est","IDFM:71359","paris_est"),
    ("idfm","IDFM:463183"):("Gare du Nord","IDFM:71410","paris_nord"),
    ("breizhgo","40002"):("Place /Duclos","","dinan"),
    ("breizhgo","23834$3"):("Gare routière","","rennes"),
})
STOPS.update({
    ("sncf_final","StopPoint:OCEINTERCITES-87487603"):("Saumur","StopArea:OCE87487603","saumur"),
    ("sncf_final","StopPoint:OCEINTERCITES-87571240"):("Saint-Pierre-des-Corps","StopArea:OCE87571240","saint_pierre_des_corps"),
    ("sncf_final","StopPoint:OCETGV INOUI-87571240"):("Saint-Pierre-des-Corps","StopArea:OCE87571240","saint_pierre_des_corps"),
    ("sncf_final","StopPoint:OCETGV INOUI-87391003"):STOPS["sncf","StopPoint:OCETGV INOUI-87391003"],
})
def cap(feed,service,trip,route,agency,kind,calendar,origin,dest):
    source,digest,run,artifact=FEEDS[feed]
    return dict(feed=feed,service=service,trip_id=trip,route_id=route,agency_id=agency,
                route_type=kind,calendar=calendar,origin=origin,destination=dest,
                frequency_templates=[],source_url=source,feed_sha256=digest,run_id=run,
                artifact_id=artifact,access_method="reviewed_gtfs_rows",service_date=DAY)

def rail(number,uuid,suffix,calendar,a,b):
    route="FR:Line::"+uuid+":"
    return cap("sncf","TGV INOUI "+number,"OCESN"+number+"F1187_F:OUI:"+route+":"+suffix,
               route,"1187","2",(calendar,None,None,None,(("20261220","1"),)),
               ("StopPoint:OCETGV INOUI-"+a[0],*a[1:]),
               ("StopPoint:OCETGV INOUI-"+b[0],*b[1:]))
def metro(dest,sequence,arrival):
    return cap("idfm","Métro 4","IDFM:RATP:COU_RATP_04DIHOGGAR_2026_Clig06Clig11-22",
               "IDFM:C01374","IDFM:Operator_100","1",
               ("IDFM:100015","20261213","20270103","0000001",()),
               ("IDFM:462996",9,"20:37:19","0","0"),(dest,sequence,arrival,"0","0"))
CAPTURES={
    "data59-m01":cap("breizhgo","BreizhGo 507","148891{L7_13}-Breizhgo Sept 26 VS V2_01_VDF",
       "L7_13","3","200",("10210:125-20-127","20261220","20270509","1111111",()),
       ("40002",3,"16:34:00","0","0"),("23834$3",8,"17:40:00","1","0")),
    "data59-m02":rail("8088","18B0FAF0-44B1-4D0A-A8AD-2E32B7602EAD",
       "87478107:87391003:4:2004:20270110","005021",
       ("87471003",2,"18:35:00","0","0"),("87391003",3,"20:04:00","1","0")),
    "data59-m03":rail("8088","18B0FAF0-44B1-4D0A-A8AD-2E32B7602EAD",
       "87478107:87391003:4:2004:20270110","005021",
       ("87478107",0,"17:42:00","0","1"),("87391003",3,"20:04:00","1","0")),
    "data59-m04":metro("IDFM:463022",22,"20:52:30"),
    "data59-m05":metro("IDFM:463183",23,"20:54:05"),
    "data59-m06":rail("2765","0DDDEAB2-4EBA-4985-96AB-1DEDD0F4902D",
       "87113001:87172254:5:2335:20270530","001647",
       ("87113001",0,"21:28:00","0","1"),("87171009",1,"22:14:00","0","0")),
    "data59-m07":rail("7295","BCFC862A-9AA4-4346-A561-488369FB0F16",
       "87271007:87223263:3:2304:20270110","002778",
       ("87271007",0,"21:51:00","0","1"),("87342014",1,"22:40:00","1","0")),
}
CHAINS={
    ("dinan","reims"):("data59-m01","data59-m02","data59-m04","data59-m06"),
    ("dinan","arras"):("data59-m01","data59-m02","data59-m05","data59-m07"),
    ("saint_malo","reims"):("data59-m03","data59-m04","data59-m06"),
    ("saint_malo","arras"):("data59-m03","data59-m05","data59-m07"),
}
# Retained operator pages document access to each distinct interchange.
ACCESS={
    ("breizhgo","23834$3","sncf","StopPoint:OCETGV INOUI-87471003"):
      ("rennes","https://www.garesetconnexions.sncf/sites/default/files/2022-10/PLANRENNESN0.pdf"),
    ("sncf","StopPoint:OCETGV INOUI-87391003","idfm","IDFM:462996"):
      ("paris_montparnasse","https://www.garesetconnexions.sncf/fr/gares-services/paris-montparnasse/intermodalites"),
    ("idfm","IDFM:463022","sncf","StopPoint:OCETGV INOUI-87113001"):
      ("paris_est","https://www.garesetconnexions.sncf/fr/gares-services/paris-est/intermodalites"),
    ("idfm","IDFM:463183","sncf","StopPoint:OCETGV INOUI-87271007"):
      ("paris_nord","https://www.garesetconnexions.sncf/fr/gares-services/paris-gare-du-nord/intermodalites"),
}
CAPTURES.update({
    "data59-m08":cap("sncf_final","Intercités 4406",
        "OCESN4406F1187_F:IC:FR:Line::8ba8a419-03e7-45ba-aef8-33b50dc5179b::87481002:87722025:12:2140:20270214",
        "FR:Line::8ba8a419-03e7-45ba-aef8-33b50dc5179b:","1187","2",("000881",None,None,None,(("20261220","1"),)),
        ("StopPoint:OCEINTERCITES-87487603",2,"15:55:00","0","0"),
        ("StopPoint:OCEINTERCITES-87571240",3,"16:30:00","0","0")),
    "data59-m09":cap("sncf_final","TGV INOUI 8318",
        "OCESN8318F1187_F:OUI:FR:Line::B5CF3630-53A0-4E1C-BF67-9B0EC6B69C5E::87571000:87391003:4:1836:20270529",
        "FR:Line::B5CF3630-53A0-4E1C-BF67-9B0EC6B69C5E:","1187","2",("005171",None,None,None,(("20261220","1"),)),
        ("StopPoint:OCETGV INOUI-87571240",1,"17:30:00","0","0"),
        ("StopPoint:OCETGV INOUI-87391003",3,"18:36:00","1","0")),
    "data59-m10":cap("idfm","Métro 4","IDFM:RATP:COU_RATP_04DIHOGGAR_2026_Bagl01Clig07-22",
        "IDFM:C01374","IDFM:Operator_100","1",("IDFM:100015","20261213","20270103","0000001",()),
        ("IDFM:462996",9,"19:07:34","0","0"),("IDFM:463183",23,"19:24:20","0","0")),
})
CHAINS["saumur","arras"]=("data59-m08","data59-m09","data59-m10","data59-m07")
ACCESS.update({
    ("sncf_final","StopPoint:OCEINTERCITES-87571240","sncf_final","StopPoint:OCETGV INOUI-87571240"):
        ("saint_pierre_des_corps",FEEDS["sncf_final"][0]),
    ("sncf_final","StopPoint:OCETGV INOUI-87391003","idfm","IDFM:462996"):
        ACCESS["sncf","StopPoint:OCETGV INOUI-87391003","idfm","IDFM:462996"],
})
def composition_id(a,b):
    return f"data59-multimodal-{a}-{b}-{DAY}"

def require(ok):
    if not ok:
        raise ValueError("Invalid DATA59 multimodal evidence")

def seconds(clock):
    t=time.fromisoformat(clock)
    require(t.tzinfo is None and t.isoformat(timespec="seconds")==clock)
    return t.hour*3600+t.minute*60+t.second

def leg(cid):
    c=CAPTURES[cid]
    f=c["feed"];a,b=c["origin"],c["destination"];day=date.fromisoformat(DAY)
    if f in ("sncf","sncf_final"):
        # The shared rail validator accepts minute-exact clocks only. The
        # retained SNCF clocks are second-exact with zero seconds; do not round.
        require(a[2].endswith(":00") and b[2].endswith(":00"))
        validate_capture({**c,"origin":(*a[:2],a[2][:5],*a[3:]),
                          "destination":(*b[:2],b[2][:5],*b[3:])},day,feeds=FEEDS,stops=STOPS)
        mode="rail"
    else:
        require((c["source_url"],c["feed_sha256"],c["run_id"],c["artifact_id"])==FEEDS[f]
                and c["service_date"]==DAY and c["frequency_templates"]==[]
                and c["access_method"]=="reviewed_gtfs_rows"
                and (f,c["route_type"]) in (("idfm","1"),("breizhgo","200")))
        sid,start,end,week,exceptions=c["calendar"]
        require(sid and start<=day.strftime("%Y%m%d")<=end
                and week[day.weekday()]=="1" and not exceptions
                and a[1]<b[1] and a[3]==b[4]=="0"
                and seconds(a[2])<seconds(b[2]))
        mode="subway" if f=="idfm" else "bus"
    p,q=STOPS[f,a[0]],STOPS[f,b[0]]
    return dict(capture_id=cid,mode=mode,service=c["service"],origin_station=p[0],
                destination_station=q[0],origin_binding=p[2],destination_binding=q[2],
                departure=a[2],arrival=b[2],source_url=c["source_url"])

def validate_multimodal(row):
    try:
        key=row["base_id"],row["destination_id"]
        ids=CHAINS[key]
        require(row["composition_id"]==composition_id(*key)
                and row["direction_scope"]=="destination_to_base"
                and row["kind"]==KIND and row["duration_kind"]==DURATION
                and row["mode"]=="multimodal" and row["service_date"]==DAY
                and row["checked_at"]==CHECKED and row["valid_for_2027"] is False
                and row["return_verified"] is False and row["average_min"] is None
                and row["price_range_eur"] is None and row["price_scope"] is None
                and not any(k in row for k in ("source_crosscheck","legacy_reconciliation",
                    "connection_review","capture_origin","weekday_sample")))
        legs=[leg(cid) for cid in ids]
        require([l["mode"] for l in legs]==(["bus","rail","subway","rail"]
                if key[0]=="dinan" else ["rail","rail","subway","rail"] if key[0]=="saumur" else ["rail","subway","rail"]))
        links=[]
        for a,b in zip(legs,legs[1:]):
            l,r=CAPTURES[a["capture_id"]],CAPTURES[b["capture_id"]]
            binding,source=ACCESS[l["feed"],l["destination"][0],r["feed"],r["origin"][0]]
            wait=seconds(b["departure"])-seconds(a["arrival"])
            require(a["destination_binding"]==b["origin_binding"]==binding and wait>=1800)
            links.append(dict(station_id=binding,wait_seconds=wait,editorial_minimum_seconds=1800,
                       basis="reviewed_interchange_pole_not_minimum",published_minimum_seconds=None,
                       operation_verified=False,source_url=source))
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
                   arrival_local=last["arrival"],duration_min=minutes,transfers=len(legs)-1)
                and type(row["service_sample"]["duration_min"]) is int
                and type(row["service_sample"]["transfers"]) is int)
        return dict(legs=legs,connections=links,duration_seconds=elapsed,
                    operation_verified=False,independent_crosscheck=False)
    except (KeyError,TypeError,IndexError,AttributeError) as exc:
        raise ValueError("Invalid DATA59 multimodal evidence") from exc
