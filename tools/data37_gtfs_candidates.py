"""DATA37: offline GTFS candidate scan. Never writes application data or promotes evidence.
A sampled direct service or same-stop transfer (20 minute conservative assumption),
not a verified connection, a minimum across all modes, a return or a 2027 schedule.
"""
import argparse
import bisect
import csv
import datetime as dt
import hashlib
import io
import json
import re
import unicodedata
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/audits/data37_batch_research_2026_11.json"
FEEDS = {
    "sncf": ("https://eu.ftp.opendatasoft.com/sncf/plandata/Export_OpenData_SNCF_GTFS_NewTripId.zip", "https://transport.data.gouv.fr/datasets/horaires-sncf"),
    "luxembourg": ("https://download.data.public.lu/resources/horaires-et-arrets-des-transport-publics-gtfs/20261126-054921/gtfs-20261125-20261231.zip", "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/"),
    "flix": ("https://gtfs.gis.flix.tech/gtfs_generic_eu.zip", "https://transport.data.gouv.fr/datasets/flixbus-horaires-theoriques-du-reseau-europeen-1"),
}
# Exact station aliases only; never match substrings or peripheral TGV stations.
# A missing match is an unresolved mapping, not missing service.
ALIASES = {
    "aachen": ["Aachen Hbf", "Aachen Hauptbahnhof"],
    "angers": ["Angers Saint-Laud", "Angers St Laud"],
    "annecy": ["Annecy", "Annecy (Central Bus Station)"],
    "arlon": ["Arlon"], "arras": ["Arras"], "baden_baden": ["Baden-Baden"],
    "basel": ["Basel SBB", "Basel SBB station"],
    "belfort": ["Belfort", "Belfort-Ville", "Belfort (bus station)"],
    "besancon": ["Besançon Viotte", "Besançon (Avenue du Maréchal Foch)"],
    "colmar": ["Colmar", "Colmar Gare"],
    "dijon": ["Dijon Ville", "Dijon"],
    "esch": ["Esch-sur-Alzette, Gare", "Esch-sur-Alzette"],
    "freiburg": ["Freiburg (Breisgau) Hbf", "Freiburg im Breisgau Hauptbahnhof", "Freiburg (im Breisgau) central station"],
    "haguenau": ["Haguenau"], "haut_koenigsbourg": ["Château du Haut-Koenigsbourg", "Haut-Koenigsbourg"],
    "interlaken": ["Interlaken Ost", "Interlaken West"],
    "karlsruhe": ["Karlsruhe Hbf", "Karlsruhe central train station"],
    "kehl": ["Kehl"], "le_mans": ["Le Mans"], "liege": ["Liège-Guillemins"],
    "lille": ["Lille Flandres", "Lille Europe"], "lorrach": ["Lörrach Hbf"],
    "luxembourg_city": ["Luxembourg, Gare Centrale", "Luxembourg", "Luxembourg, P+R Bouillon"],
    "metz": ["Metz Ville"], "mulhouse": ["Mulhouse Ville", "Mulhouse"],
    "namur": ["Namur"], "nancy": ["Nancy Ville", "Nancy"], "obernai": ["Obernai"],
    "offenburg": ["Offenburg", "Offenburg Bahnhof"],
    "paris": ["Paris Est", "Paris Gare de Lyon", "Paris Montparnasse", "Paris Nord"],
    "reims": ["Reims"], "rennes": ["Rennes"], "riquewihr": ["Riquewihr", "Riquewihr Poste"],
    "saarbrucken": ["Saarbrücken Hbf"], "saint_louis": ["Saint-Louis (Haut-Rhin)", "Saint-Louis"],
    "saverne": ["Saverne"], "selestat": ["Sélestat"], "strasbourg": ["Strasbourg", "Strasbourg Gare Centrale"],
    "thionville": ["Thionville"], "trier": ["Trier Hbf"], "vianden": ["Vianden, Bréck", "Vianden, Gare"],
}
def norm(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s.casefold()).encode("ascii","ignore").decode())

def minutes(value):
    h,m,s = map(int,value.split(":"))
    if not (0 <= h < 48 and 0 <= m < 60 and 0 <= s < 60):
        raise ValueError("invalid GTFS clock")
    return h*3600+m*60+s

def rows(z, name):
    if name not in z.namelist():
        return
    with z.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))

def active_services(z, day):
    key = day.strftime("%Y%m%d")
    weekday = day.strftime("%A").lower()
    active = {r["service_id"] for r in rows(z,"calendar.txt")
              if r["start_date"] <= key <= r["end_date"] and r[weekday] == "1"}
    for r in rows(z,"calendar_dates.txt"):
        if r["date"] == key:
            if r["exception_type"] == "1":
                active.add(r["service_id"])
            elif r["exception_type"] == "2":
                active.discard(r["service_id"])
    return active

def allowed(row, field):
    return row.get(field,"") in ("","0")

def collect(z, day, pending):
    stops = {r["stop_id"]:r for r in rows(z,"stops.txt")}
    # Exact label -> one or more distinct published stops; preserve every ID.
    lookup = defaultdict(set)
    for ident, names in ALIASES.items():
        for name in names:
            lookup[norm(name)].add(ident)
    matches = {sid:lookup.get(norm(r["stop_name"]),set()) for sid,r in stops.items()}
    targets = {d for _,d in pending}
    bases = {b for b,_ in pending}
    route_types = {r["route_id"]:r["route_type"] for r in rows(z,"routes.txt")}
    active = active_services(z,day)
    trips = {r["trip_id"]:r for r in rows(z,"trips.txt") if r["service_id"] in active
             and r["route_id"] in route_types}
    # Frequency-based trips require separate expansion; never treat template as a service.
    for r in rows(z,"frequencies.txt"):
        trips.pop(r["trip_id"],None)
    times = defaultdict(list)
    for r in rows(z,"stop_times.txt"):
        if r["trip_id"] in trips and r["stop_id"] in stops:
            try:
                a,b = minutes(r["arrival_time"]), minutes(r["departure_time"])
                seq = int(r["stop_sequence"])
            except (ValueError,KeyError,TypeError):
                continue
            if a <= b:
                times[r["trip_id"]].append((seq,a,b,r))
    def leg(t, start, end):
        _,_,dep,x = start
        _,arr,_,y = end
        return {"trip_id":t,"route_id":trips[t]["route_id"],
                "route_type":route_types[trips[t]["route_id"]],
                "origin_stop_id":x["stop_id"],"origin_stop":stops[x["stop_id"]]["stop_name"],
                "destination_stop_id":y["stop_id"],"destination_stop":stops[y["stop_id"]]["stop_name"],
                "departure_seconds":dep,"arrival_seconds":arr}
    best = {}
    def offer(b,d,legs):
        if (b,d) not in pending:
            return
        duration = legs[-1]["arrival_seconds"]-legs[0]["departure_seconds"]
        if not 0 < duration <= 86400:
            return
        candidate = {"base_id":b,"destination_id":d,"duration_seconds":duration,
                     "service_date":day.isoformat(),"legs":legs,"transfers":len(legs)-1,
                     "status":"candidate_only","valid_for_2027":False,"return_verified":False}
        old=best.get((b,d))
        if old is None or (duration,len(legs),legs[0]["departure_seconds"]) < (
                old["duration_seconds"],len(old["legs"]),old["legs"][0]["departure_seconds"]):
            best[b,d]=candidate
    incoming=defaultdict(list)
    outgoing=defaultdict(list)
    for t, values in times.items():
        values.sort(key=lambda x:x[0])
        # Ignore malformed sequences rather than infer missing ordering.
        if len({x[0] for x in values}) != len(values) or any(
                y[1] < x[2] for x,y in zip(values,values[1:])):
            continue
        for i,start in enumerate(values):
            sid=start[3]["stop_id"]
            bs=matches[sid]&bases
            if not allowed(start[3],"pickup_type"):
                continue
            for end in values[i+1:]:
                if not allowed(end[3],"drop_off_type") or end[1] <= start[2]:
                    continue
                eid=end[3]["stop_id"]
                ds=matches[eid]&targets
                if not bs and not ds:
                    continue
                # Only journeys departing in the selected service day's 06:00–20:00 window.
                first=bool(bs and 21600 <= start[2] < 72000)
                if not first and not ds:
                    continue
                l=leg(t,start,end)
                if first:
                    for b in bs:
                        incoming[eid].append((b,l))
                        for d in ds:
                            offer(b,d,[l])
                for d in ds:
                    outgoing[sid,d].append(l)
    # Same exact stop ID only. No walking between similarly named stations,
    # no cross-feed stitching. A 20-minute allowance is a hypothesis.
    indexed={}
    for k,legs in outgoing.items():
        legs.sort(key=lambda x:x["departure_seconds"])
        deps=[l["departure_seconds"] for l in legs]
        suffix=[None]*len(legs)
        for i in range(len(legs)-1,-1,-1):
            suffix[i]=min(legs[i],suffix[i+1],key=lambda l:l["arrival_seconds"]) if i+1<len(legs) else legs[i]
        indexed[k]=(deps,suffix)
    for sid, entries in incoming.items():
        for b,first in entries:
            for d in targets:
                if (b,d) not in pending or (sid,d) not in indexed:
                    continue
                deps,suffix=indexed[sid,d]
                i=bisect.bisect_left(deps,first["arrival_seconds"]+1200)
                if i<len(deps):
                    second=suffix[i]
                    if second["trip_id"] != first["trip_id"]:
                        offer(b,d,[first,second])
    return sorted(best.values(),key=lambda x:(x["base_id"],x["destination_id"])), {
        "active_trips":len(trips),"matched_stop_counts":{k:sum(k in v for v in matches.values()) for k in sorted(bases|targets)}
    }

def run(output,day,feed_names):
    manifest=json.loads(MANIFEST.read_text())
    pending={(r["base_id"],r["destination_id"]) for r in manifest["pending"]}
    result={"schema_version":1,"scope_size":len(pending),"service_date":day.isoformat(),"feeds":{},"candidate_pairs":0,"promotion_count":0}
    for name in feed_names:
        url,source=FEEDS[name]
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"EuropeTripResearch/1.0"})
            with urllib.request.urlopen(req,timeout=90) as response:
                data=response.read(200_000_001)
                final_url=response.geturl()
            if len(data)>200_000_000:
                raise ValueError("download size limit exceeded")
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if sum(f.file_size for f in z.infolist())>2_000_000_000:
                    raise ValueError("expanded size limit exceeded")
                candidates,stats=collect(z,day,pending)
            result["feeds"][name]={"source_url":source,"download_url":url,"final_url":final_url,
                "sha256":hashlib.sha256(data).hexdigest(),"retrieved_at":dt.datetime.now(dt.timezone.utc).isoformat(),
                "candidates":candidates,**stats}
        except (OSError,ValueError,KeyError,zipfile.BadZipFile) as exc:
            result["feeds"][name]={"source_url":source,"download_url":url,"error":str(exc),"candidates":[]}
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    result["candidate_pairs"]=len({(r["base_id"],r["destination_id"]) for f in result["feeds"].values() for r in f["candidates"]})
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print("DATA37 candidate pairs:",result["candidate_pairs"],"/",len(pending),"; promotions: 0")
    if all("error" in x for x in result["feeds"].values()):
        raise SystemExit("No feed successfully read")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--day",type=dt.date.fromisoformat,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--feeds",nargs="+",choices=FEEDS,default=list(FEEDS))
    args=parser.parse_args()
    run(args.output,args.day,args.feeds)
