"""DATA37: offline GTFS candidate scan. Never writes application data or promotes evidence.
A sampled direct service or up to two same-stop transfers (20 minute hypothetical allowance),
not a verified connection, a minimum across all modes, a return or a 2027 schedule.
"""
import argparse
import bisect
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import unicodedata
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/audits/data37_batch_research_2026_11.json"
FEEDS = {
    "swiss": ("https://data.opentransportdata.swiss/dataset/3d2c18f9-9ef1-463f-a249-5c67604efd74/resource/f45a5a2c-2f09-4bdb-adf0-28a1370e2b49/download/gtfs_fp2026_20261128.zip", "https://data.opentransportdata.swiss/en/dataset/timetable-2026-gtfs2020"),
    "fluo": ("https://transport.data.gouv.fr/resources/83635/download", "https://transport.data.gouv.fr/resources/83635?issue_type=NullDuration"),
    "germany_long": ("https://download.gtfs.de/germany/fv_free/latest.zip", "https://www.gtfs.de/en/feeds/de_fv/"),
    "germany_regional": ("https://download.gtfs.de/germany/rv_free/latest.zip", "https://www.gtfs.de/en/feeds/de_rv/"),
    "sncf": ("https://eu.ftp.opendatasoft.com/sncf/plandata/Export_OpenData_SNCF_GTFS_NewTripId.zip", "https://transport.data.gouv.fr/datasets/horaires-sncf"),
    "luxembourg": ("https://download.data.public.lu/resources/horaires-et-arrets-des-transport-publics-gtfs/20261126-054921/gtfs-20261125-20261231.zip", "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/"),
    "flix": ("https://gtfs.gis.flix.tech/gtfs_generic_eu.zip", "https://transport.data.gouv.fr/datasets/flixbus-horaires-theoriques-du-reseau-europeen-1"),
}
# Opt-in DATA39B feeds; 83635 (legacy fluo) is road-only.
BATCH_FEEDS = {
    "fluo_integrated": ("https://transport.data.gouv.fr/resources/83634/download",
                        "https://transport.data.gouv.fr/resources/83634"),
    "fluo_68": ("https://transport.data.gouv.fr/resources/80419/download",
                "https://transport.data.gouv.fr/resources/80419"),
    "fluo_67": ("https://transport.data.gouv.fr/resources/80417/download",
                "https://transport.data.gouv.fr/resources/80417"),
    **{k: FEEDS[k] for k in ("luxembourg", "germany_long", "germany_regional")},
}
BATCH_AUDIT = ROOT / "docs/audits/data39a_documentary_recovery_2026_11.json"
VILLAGE_TARGETS = {"riquewihr", "haut_koenigsbourg", "vianden"}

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
        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig", newline="")):
            # Some published feeds pad calendar dates with ASCII whitespace.
            # Normalize only date fields; never strip stop/trip/service IDs.
            date_fields = {
                "calendar.txt": ("start_date", "end_date"),
                "calendar_dates.txt": ("date",),
                "feed_info.txt": ("feed_start_date", "feed_end_date"),
            }.get(name, ())
            for field in date_fields:
                if row.get(field) is not None:
                    row[field] = row[field].strip()
            yield row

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

def public_route_type(value):
    """Conservative rail/bus/coach/tram subset, not taxi or demand response."""
    if value in ("0", "1", "2", "3"):
        return True
    if not value.isdigit():
        return False
    n = int(value)
    return 100 <= n <= 117 or 200 <= n <= 209 or 700 <= n <= 711 or n == 714 or 900 <= n <= 906


def allowed(row, field):
    return row.get(field,"") in ("","0")

def collect(z, day, pending, max_transfers=2, rail_only=False, direct_observer=None,
            station_matches=None, *, endpoint_aliases=None, public_only=False, include_metadata=False,
            endpoint_filter=None, transfer_links=None, departure_window=(21600, 72000)):
    if (len(departure_window) != 2 or any(type(x) is not int for x in departure_window)
            or not 0 <= departure_window[0] < departure_window[1] <= 86400):
        raise ValueError("invalid departure window")
    if max_transfers not in (0, 1, 2):
        raise ValueError("unsupported transfer limit")
    stops = {r["stop_id"]:r for r in rows(z,"stops.txt")}
    # Exact label -> one or more distinct published stops; preserve every ID.
    lookup = defaultdict(set)
    for ident, names in (ALIASES if endpoint_aliases is None else endpoint_aliases).items():
        for name in names:
            lookup[norm(name)].add(ident)
    matches = {sid:{ident for ident in lookup.get(norm(r["stop_name"]),set())
                    if endpoint_filter is None or endpoint_filter(ident,r)}
               for sid,r in stops.items()}
    for sid, ident in (station_matches or {}).items():
        if sid in matches and (endpoint_filter is None or endpoint_filter(ident,stops[sid])):
            matches[sid] = matches[sid] | {ident}
    targets = {d for _,d in pending}
    bases = {b for b,_ in pending}
    route_rows = {r["route_id"]:r for r in rows(z,"routes.txt")}
    route_types = {k:r["route_type"] for k,r in route_rows.items()}
    if rail_only:
        route_types = {k:v for k,v in route_types.items()
                       if v == "2" or (v.isdigit() and 100 <= int(v) <= 117)}
    if public_only:
        route_types = {k:v for k,v in route_types.items() if public_route_type(v)}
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
    # Drop invalid whole trips once, before both routing passes.
    for t, values in list(times.items()):
        values.sort(key=lambda x:x[0])
        if len({x[0] for x in values}) != len(values) or any(
                y[1] < x[2] for x,y in zip(values,values[1:])):
            del times[t]
    # GTFS stop-level rules are respected. Trip/route-specific rules are
    # conservatively folded into the stop-pair maximum/forbidden flag.
    rules = {}
    for row in rows(z,"transfers.txt"):
        a,b = row.get("from_stop_id"),row.get("to_stop_id")
        if not a or not b or a != b:
            continue
        previous = rules.get(a,1200)
        if row.get("transfer_type") == "3":
            rules[a] = None
        elif previous is not None:
            try:
                required = int(row.get("min_transfer_time") or 0)
            except ValueError:
                required = 1200
            rules[a] = max(previous,required)
    def wait(sid):
        return rules.get(sid,1200)
    links=transfer_links or {}
    # Only directed, pre-reviewed distinct-stop links; never group stop IDs.
    reverse_links=defaultdict(set)
    for (a,b), minimum in links.items():
        if a==b or a not in stops or b not in stops or minimum<1200:
            raise ValueError("invalid reviewed transfer link")
        reverse_links[b].add(a)
    def boarding_stops(sid):
        return [(sid,wait(sid))]+[(b,m) for (a,b),m in links.items() if a==sid]
    def leg(t, start, end):
        _,_,dep,x = start
        _,arr,_,y = end
        result = {"trip_id":t,"route_id":trips[t]["route_id"],
                "route_type":route_types[trips[t]["route_id"]],
                "origin_stop_id":x["stop_id"],"origin_stop":stops[x["stop_id"]]["stop_name"],
                "destination_stop_id":y["stop_id"],"destination_stop":stops[y["stop_id"]]["stop_name"],
                "departure_seconds":dep,"arrival_seconds":arr}
        if direct_observer is not None or include_metadata:
            trip=trips[t]
            hub_path=[]
            for seq,_,_,stop in times[t]:
                if start[0] <= seq <= end[0]:
                    hub=(station_matches or {}).get(stop["stop_id"])
                    if hub and (not hub_path or hub_path[-1] != hub):
                        hub_path.append(hub)
            result.update(reviewed_hub_path=hub_path,service_id=trip["service_id"],
                          trip_short_name=trip.get("trip_short_name") or None,
                          route_short_name=route_rows[trip["route_id"]].get("route_short_name") or None,
                          origin_stop_sequence=start[0],destination_stop_sequence=end[0])
        return result
    def boundary_loop(legs):
        # Detect revisits to a physical stop/station at leg boundaries.
        # Parent identity is used ONLY for rejection, never to join platforms.
        path=[]
        for l in legs:
            for sid in (l["origin_stop_id"],l["destination_stop_id"]):
                station=stops[sid].get("parent_station") or sid
                if not path or path[-1]!=station:
                    path.append(station)
        return len(path)!=len(set(path))

    def usable_combination(legs):
        return len({l["trip_id"] for l in legs})==len(legs) and (
            transfer_links is None or not boundary_loop(legs))

    best = {}
    def offer(b,d,legs):
        if (b,d) not in pending or len(legs)-1 > max_transfers or not usable_combination(legs):
            return
        duration = legs[-1]["arrival_seconds"]-legs[0]["departure_seconds"]
        if not 0 < duration <= 86400:
            return
        candidate = {"base_id":b,"destination_id":d,"duration_seconds":duration,
                     "service_date":day.isoformat(),"legs":legs,"transfers":len(legs)-1,
                     "status":"candidate_only","valid_for_2027":False,"return_verified":False}
        if transfer_links is not None:
            connections=[]
            for left,right in zip(legs,legs[1:]):
                # Never overwrite b (base_id) with a platform ID.
                alight,board=left["destination_stop_id"],right["origin_stop_id"]
                minimum=wait(alight) if alight==board else links.get((alight,board))
                elapsed=right["departure_seconds"]-left["arrival_seconds"]
                if minimum is None or elapsed<minimum:
                    return
                connections.append({"from_stop_id":alight,"to_stop_id":board,"wait_seconds":elapsed,
                    "minimum_seconds":minimum,"status":"same_stop_hypothesis" if alight==board else
                    "published_directed_transfer_hypothesis"})
            candidate["connections"]=connections
        if direct_observer is not None and len(legs) == 1:
            direct_observer(b,d,legs[0])
        old=best.get((b,d))
        if old is None or (duration,len(legs),legs[0]["departure_seconds"]) < (
                old["duration_seconds"],len(old["legs"]),old["legs"][0]["departure_seconds"]):
            best[b,d]=candidate
    incoming=defaultdict(list)
    outgoing=defaultdict(list)
    for t, values in times.items():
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
                # Default preserves the historical 06:00–20:00 research window.
                first=bool(bs and departure_window[0] <= start[2] < departure_window[1])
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
    def make_index(options):
        indexed={}
        for k, itineraries in options.items():
            itineraries.sort(key=lambda ls:ls[0]["departure_seconds"])
            deps=[ls[0]["departure_seconds"] for ls in itineraries]
            suffix=[None]*len(itineraries)
            for i in range(len(itineraries)-1,-1,-1):
                ls=itineraries[i]
                suffix[i]=min(ls,suffix[i+1],key=lambda x:x[-1]["arrival_seconds"]) if i+1<len(itineraries) else ls
            indexed[k]=(deps,suffix,itineraries)
        return indexed

    def continuation(index,sid,d,arrival,prefix=()):
        choices=[]
        for board,minimum in boarding_stops(sid):
            if minimum is None or (board,d) not in index:
                continue
            deps,suffix,options=index[board,d]
            i=bisect.bisect_left(deps,arrival+minimum)
            if i>=len(deps):
                continue
            selected=suffix[i]
            # Keep legacy selection intact. For the batch only, when the
            # suffix winner repeats a trip or revisits a station, inspect
            # the remaining departures rather than silently losing the pair.
            if transfer_links is not None and not usable_combination([*prefix,*selected]):
                selected=min((ls for ls in options[i:] if usable_combination([*prefix,*ls])),
                             key=lambda ls:(ls[-1]["arrival_seconds"],len(ls),ls[0]["departure_seconds"]),
                             default=None)
            if selected is not None:
                choices.append(selected)
        return min(choices,key=lambda x:x[-1]["arrival_seconds"]) if choices else None

    if max_transfers:
        indexed=make_index({k:[[l] for l in legs] for k,legs in outgoing.items()})
        for sid, entries in incoming.items():
            for b,first in entries:
                for d in targets:
                    if (b,d) not in pending:
                        continue
                    rest=continuation(indexed,sid,d,first["arrival_seconds"],[first])
                    if rest:
                        offer(b,d,[first,*rest])
    if max_transfers == 2:
        # Extend only from a stop reached by a base leg to a stop with a
        # continuation to a target. Keep one earliest arrival for each
        # sampled middle departure. This is an advisory bounded search,
        # not an exhaustive or guaranteed optimal trip planner.
        middle=defaultdict(list)
        target_at_stop=defaultdict(set)
        for sid,d in indexed:
            target_at_stop[sid].add(d)
            for a in reverse_links[sid]:
                target_at_stop[a].add(d)
        for t, values in times.items():
            for i,start in enumerate(values):
                sid=start[3]["stop_id"]
                if (not (sid in incoming or reverse_links[sid] & incoming.keys())
                        or not allowed(start[3],"pickup_type")):
                    continue
                chosen={}
                for end in values[i+1:]:
                    eid=end[3]["stop_id"]
                    if not allowed(end[3],"drop_off_type") or end[1] <= start[2]:
                        continue
                    for d in target_at_stop.get(eid,()):
                        first_middle=leg(t,start,end)
                        rest=continuation(indexed,eid,d,end[1],[first_middle])
                        if not rest or rest[0]["trip_id"] == t:
                            continue
                        candidate=[first_middle,*rest]
                        if transfer_links is not None:
                            # Retain alternatives across middle alighting stops
                            # so prefix-aware selection can reject circular paths.
                            middle[sid,d].append(candidate)
                        elif d not in chosen or candidate[-1]["arrival_seconds"] < chosen[d][-1]["arrival_seconds"]:
                            chosen[d]=candidate
                for d,ls in chosen.items():
                    middle[sid,d].append(ls)
        middle_index=make_index(middle)
        for sid, entries in incoming.items():
            for b,first in entries:
                for d in targets:
                    if (b,d) not in pending:
                        continue
                    rest=continuation(middle_index,sid,d,first["arrival_seconds"],[first])
                    if rest:
                        offer(b,d,[first,*rest])
    selected=sorted(best.values(),key=lambda x:(x["base_id"],x["destination_id"]))
    if transfer_links is not None:
        # Check the actual payload, not merely the number of dictionary keys.
        if len(selected)!=len({(r["base_id"],r["destination_id"]) for r in selected}):
            raise ValueError("duplicate selected pair")
        if any(key!=(value["base_id"],value["destination_id"]) for key,value in best.items()):
            raise ValueError("selected pair key mismatch")
    return selected, {
        "active_trips":len(trips),"matched_stop_counts":{k:sum(k in v for v in matches.values()) for k in sorted(bases|targets)}
    }

def download_feed(name, *, source=None):
    url,_=source if source is not None else FEEDS[name]
    req=urllib.request.Request(url,headers={"User-Agent":"EuropeTripResearch/1.0"})
    limit=350_000_000 if name == "swiss" else 200_000_000
    with urllib.request.urlopen(req,timeout=90) as response:
        data=response.read(limit+1)
        final_url=response.geturl()
    if len(data)>limit:
        raise ValueError("download size limit exceeded")
    return data,final_url


def check_archive(z,name):
    expanded_limit=5_000_000_000 if name == "swiss" else 2_000_000_000
    if sum(f.file_size for f in z.infolist())>expanded_limit:
        raise ValueError("expanded size limit exceeded")


def run(output,day,feed_names,max_transfers=2):
    manifest=json.loads(MANIFEST.read_text())
    pending={(r["base_id"],r["destination_id"]) for r in manifest["pending"]}
    result={"schema_version":1,"scope_size":len(pending),"service_date":day.isoformat(),"max_transfers":max_transfers,"feeds":{},"candidate_pairs":0,"promotion_count":0}
    for name in feed_names:
        from tools.data37_crossfeed_candidates import dated_feed_source
        url,source=dated_feed_source(name,day)
        try:
            data, final_url=download_feed(name,source=(url,source))
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                check_archive(z,name)
                candidates,stats=collect(z,day,pending,max_transfers,rail_only=(name == "swiss"))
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

def batch_scope(manifest, audit):
    """Frozen DATA37 pending inventory less explicit DATA37/DATA39A recoveries,
    not a live REC10 recalculation."""
    def pairs(items):
        result = {(r["base_id"], r["destination_id"]) for r in items}
        if len(result) != len(items):
            raise ValueError("duplicate research pairs")
        return result
    pending = pairs(manifest["pending"])
    recovered = pairs(manifest["reconciliations"])
    promoted = pairs(audit["promotions"])
    if not recovered <= pending or not promoted <= pending - recovered:
        raise ValueError("promotion outside pending research inventory")
    return pending - recovered - promoted


def batch_plan(feed, pending):
    if feed not in BATCH_FEEDS:
        raise ValueError("unreviewed research feed")
    if feed.startswith("germany_"):
        return {p for p in pending if p[1] not in VILLAGE_TARGETS}, set()
    if feed == "luxembourg":
        return {p for p in pending if p[1] == "vianden"}, {("luxembourg_city","vianden")}
    if feed == "fluo_integrated":
        return {p for p in pending if p[1] != "vianden"}, {
            ("colmar","riquewihr"),("selestat","haut_koenigsbourg")}
    return {p for p in pending if p[1] in {"riquewihr","haut_koenigsbourg"}}, {
        ("colmar","riquewihr"),("selestat","haut_koenigsbourg")}


def batch_aliases():
    # Endpoint candidates only. Distinct stops remain distinct IDs.
    aliases = {key:list(names) for key,names in ALIASES.items()}
    aliases["riquewihr"] = ["Riquewihr Poste", "RIQUEWIHR - Poste, Riquewihr"]
    aliases["haut_koenigsbourg"] = ["Haut-Koenigsbourg Château", "Château du Haut-Koenigsbourg",
                                    "Haut-Koenigsbourg - Château", "Château Haut-Koenigsbourg"]
    aliases["freiburg"] += ["Freiburg (Breisgau) Hauptbahnhof"]
    aliases["vianden"] = ["Vianden, Gare", "Vianden, Bréck", "Vianden, Breck", "Vianden, Aale Moart"]
    aliases["colmar"] += ["COLMAR - Gare SNCF, Colmar", "Colmar Gare SNCF"]
    aliases["selestat"] += ["Sélestat Gare SNCF"]
    aliases["arlon"] += ["Arlon, Gare", "Arlon, Pl.des Chasseurs Ard."]
    return aliases


def near_stop(stop, lat, lon, tolerance=0.002):
    try:
        return (abs(float(stop["stop_lat"])-lat) <= tolerance
                and abs(float(stop["stop_lon"])-lon) <= tolerance)
    except (KeyError, TypeError, ValueError):
        return False


def batch_endpoint_allowed(ident, stop):
    # Exclude station parents/entrances and known homonyms. No label-only
    # association of Luxembourg-named urban bus stops in France.
    if stop.get("location_type") not in (None, "", "0"):
        return False
    if ident == "kehl":
        return near_stop(stop,48.576656,7.806556,0.02)
    # Exact names can also be local urban stops in another city. Coordinates
    # below are the actual SNCF station points in the third DATA39B exports.
    station_centres={"rennes":(48.103517,-1.672744),"belfort":(47.633278,6.854053),
        "nancy":(48.689857,6.174579),"strasbourg":(48.58511,7.733882),
        "mulhouse":(47.742691,7.34316),"dijon":(47.323411,5.027256),
        "saint_louis":(47.590609,7.555988)}
    if ident in station_centres:
        return near_stop(stop,*station_centres[ident],0.02)
    if ident == "arlon" and stop.get("stop_id")=="CITELINE:187":
        return False
    if ident == "luxembourg_city":
        return (near_stop(stop,49.599969,6.134240,0.015)
                or near_stop(stop,49.598,6.108,0.008))
    return True


def reviewed_endpoint_matches(feed, stops):
    """Reviewed feed-specific identifiers, not global aliases for 'Gare'.
    Recheck exact label, parent and coordinates each time; ID drift is pending.
    """
    expected = {}
    if feed.startswith("germany_"):
        expected["7knu"] = ("freiburg","Freiburg, Hauptbahnhof","6vyg",47.996544,7.840532)
    if feed in ("fluo_integrated","fluo_67"):
        prefix, parent = ("CG67:","ST:") if feed=="fluo_integrated" else ("","")
        for sid in ("2089A","2089R"):
            expected[prefix+sid] = ("selestat","Gare",parent+"8637",48.260119,7.44352)
    result={}
    for sid,(ident,label,parent,lat,lon) in expected.items():
        stop=stops.get(sid)
        if (stop and stop.get("stop_name")==label and stop.get("parent_station")==parent
                and near_stop(stop,lat,lon) and batch_endpoint_allowed(ident,stop)):
            result[sid]=ident
    return result


def transfer_diagnostics(z, feed, stops):
    """Report exact published rules for reviewed hub pairs. A common parent
    or geographic distance alone never authorizes a change of stop ID.
    """
    hubs = {}
    if feed == "fluo_integrated":
        for hub,parent in (("colmar","ST:139982"),("selestat","ST:8637")):
            hubs[hub]={sid for sid,s in stops.items() if s.get("parent_station")==parent
                       and s.get("location_type") in ("0","",None)}
    elif feed == "luxembourg":
        hubs["ettelbruck"]={"000140701022","000140701053"} & stops.keys()
    rules=list(rows(z,"transfers.txt"))
    pathways=list(rows(z,"pathways.txt"))
    return [{"hub":hub,"stop_ids":sorted(ids),
             "transfer_rules":[r for r in rules if r.get("from_stop_id") in ids
                               and r.get("to_stop_id") in ids],
             "pathways":[r for r in pathways if r.get("from_stop_id") in ids
                         and r.get("to_stop_id") in ids],
             "status":"distinct_stop_transfer_unresolved"}
            for hub,ids in sorted(hubs.items()) if len(ids)>1]


def reviewed_transfer_links(z, feed, stops):
    """Accept only explicit directed Fluo rules at two reviewed hubs.
    Type 0 is a recommended transfer, not a timed/guaranteed connection.
    A 20-minute hypothesis remains the floor; conflicting/prohibited or
    trip/route-specific rules are rejected conservatively.
    """
    if feed!="fluo_integrated":
        return {}
    allowed_pairs={}
    for parent,rail,bus in (
        ("ST:8637",("SNCF:OCETrainTER87214056","SNCF:OCETGVINOUI87214056"),("CG67:2089A","CG67:2089R")),
        ("ST:139982",("SNCF:OCEOUIGO87182014","SNCF:OCETrainTER87182014","SNCF:OCETGVINOUI87182014"),("CG68:130","CG68:8025","CG68:8036"))):
        for a in rail:
            for b in bus:
                if all(stops.get(x,{}).get("parent_station")==parent
                       and stops[x].get("location_type") in ("0","",None) for x in (a,b)):
                    allowed_pairs[a,b]=[]
    for r in rows(z,"transfers.txt"):
        key=(r.get("from_stop_id"),r.get("to_stop_id"))
        if key in allowed_pairs:
            allowed_pairs[key].append(r)
    result={}
    for key,rules in allowed_pairs.items():
        if not rules:
            continue
        minimum=1200
        for r in rules:
            if (r.get("transfer_type") not in ("0","2") or
                any(r.get(k) for k in ("from_route_id","to_route_id","from_trip_id","to_trip_id"))):
                break
            try:
                seconds=int(r.get("min_transfer_time") or 0)
                if seconds<0 or (r["transfer_type"]=="2" and not r.get("min_transfer_time")):
                    break
            except (ValueError,TypeError):
                break
            minimum=max(minimum,seconds)
        else:
            result[key]=minimum
    return result


def unmatched_station_diagnostics(z):
    """Discovery only; substring/geography must NEVER grant route eligibility."""
    result = []
    for stop in rows(z,"stops.txt"):
        name = norm(stop["stop_name"])
        if not any(token in name for token in ("freiburg","hautkoenigsbourg","ettelbruck","selestat","kehl")):
            continue
        result.append({k:stop.get(k) for k in
                       ("stop_id","stop_name","parent_station","location_type","stop_lat","stop_lon")})
        if len(result) > 2000:
            raise ValueError("diagnostic stop limit exceeded")
    return sorted(result,key=lambda r:r["stop_id"])


def line_diagnostics(z, feed, day):
    """Inspect the actual stop IDs and service-date trips on last-mile lines.
    Never used to add aliases or join platforms automatically."""
    wanted = ({"181","950"} if feed == "luxembourg" else
              {"500","816"} if feed.startswith("fluo") else set())
    if not wanted:
        return []
    routes = {r["route_id"]:r for r in rows(z,"routes.txt")
              if (r.get("route_short_name") or "").strip() in wanted}
    if not routes:
        return []
    active = active_services(z,day)
    trips = {r["trip_id"]:r for r in rows(z,"trips.txt") if r["route_id"] in routes}
    for r in rows(z,"frequencies.txt"):
        trips.pop(r["trip_id"],None)
    stops = {r["stop_id"]:r for r in rows(z,"stops.txt")}
    by_trip = defaultdict(list)
    # Include inactive trips for mapping, but identify their status explicitly.
    for r in rows(z,"stop_times.txt"):
        if r["trip_id"] in trips:
            by_trip[r["trip_id"]].append(r)
    result=[]
    for rid, route in sorted(routes.items()):
        members=[t for t in trips.values() if t["route_id"] == rid]
        ids={r["stop_id"] for t in members for r in by_trip[t["trip_id"]]}
        if len(ids)>1000:
            raise ValueError("line diagnostic stop limit exceeded")
        result.append({"route_id":rid,"route_short_name":route["route_short_name"],
            "route_long_name":route.get("route_long_name"),"route_type":route["route_type"],
            "active_trip_count":sum(t["service_id"] in active for t in members),
            "all_trip_count":len(members),
            "stops":[{k:stops[sid].get(k) for k in
                      ("stop_id","stop_name","parent_station","stop_lat","stop_lon")}
                     for sid in sorted(ids) if sid in stops]})
    return result


def station_inventory(z, aliases, pairs, reviewed=None):
    """Exact label diagnostics, not a cross-feed station equivalence rule."""
    keys = {k for p in pairs for k in p} | {
        "basel","mulhouse","strasbourg","colmar","selestat","belfort","angers",
        "freiburg","karlsruhe","offenburg","kehl","luxembourg_city","saarbrucken","trier"}
    labels = {key:{norm(x) for x in aliases.get(key,())} for key in keys}
    routing_labels = dict(labels)
    labels["ettelbruck"] = {norm(s) for s in (
        "Ettelbruck", "Ettelbruck Gare", "Ettelbruck Gare routière",
        "Ettelbruck Gare routière Quai A", "Ettelbruck Gare routière Quai D",
        "Ettelbruck Gare routière Quai E")}
    inventory = []
    for stop in rows(z,"stops.txt"):
        label = norm(stop["stop_name"])
        matched = sorted(key for key, names in labels.items() if label in names)
        extra=(reviewed or {}).get(stop["stop_id"])
        if extra and extra not in matched:
            matched=sorted([*matched,extra])
        if matched:
            inventory.append({"stop_id":stop["stop_id"],"stop_name":stop["stop_name"],
                              "parent_station":stop.get("parent_station") or None,
                              "location_type":stop.get("location_type") or None,
                              "stop_lat":stop.get("stop_lat") or None,
                              "stop_lon":stop.get("stop_lon") or None,
                              "matched_labels":matched,
                              "routing_labels":[k for k in matched if (k==extra or
                                  label in routing_labels.get(k,set())) and batch_endpoint_allowed(k,stop)]})
        if len(inventory) > 2500:
            raise ValueError("station inventory limit exceeded")
    return sorted(inventory,key=lambda r:r["stop_id"])


def validate_batch_export(result, day):
    """Fail closed on a contradictory payload. Never deduplicate silently."""
    def pair_set(items):
        keys=[tuple(item) for item in items]
        if any(len(k)!=2 for k in keys) or len(keys)!=len(set(keys)):
            raise ValueError("duplicate or malformed scope")
        return set(keys)
    research=pair_set(result["research_scope"])
    controls=pair_set(result["control_scope"])
    if research & controls:
        raise ValueError("overlapping research/control scope")
    selected={}
    for name,scope in (("research",research),("control",controls)):
        items=result[name+"_candidates"]
        keys=[(r["base_id"],r["destination_id"]) for r in items]
        if len(keys)!=len(set(keys)) or not set(keys)<=scope:
            raise ValueError("duplicate or out-of-scope "+name+" candidate")
        if any(r["service_date"]!=day.isoformat() or r["status"]!="candidate_only"
               or r.get("valid_for_2027") is not False or r.get("return_verified") is not False
               for r in items):
            raise ValueError("invalid candidate status or date")
        selected[name]=set(keys)
    if pair_set(result["unresolved_research_pairs"])!=research-selected["research"]:
        raise ValueError("inconsistent unresolved scope")
    diagnostics=result["research_pair_diagnostics"]
    if pair_set([r["pair"] for r in diagnostics])!=research:
        raise ValueError("inconsistent diagnostics scope")
    if {tuple(r["pair"]) for r in diagnostics if r["status"]=="candidate_only"}!=selected["research"]:
        raise ValueError("inconsistent candidate diagnostics")
    mapped=result["mapped_research_pair_count"]
    eligible=result["calendar_eligible_mapped_pair_count"]
    if not len(selected["research"])<=eligible<=mapped<=len(research):
        raise ValueError("inconsistent mapped count")
    calendar=result["calendar"]
    valid=calendar["date_covered"] and bool(calendar["active_services"])
    expected=("inconclusive_calendar" if not valid else "sample_read" if selected["research"]
              else "control_only_sample_read" if selected["control"] else "inconclusive_no_sample")
    if result["collection_status"]!=expected or (not valid and (eligible or selected["research"] or selected["control"])):
        raise ValueError("inconsistent calendar or collection status")
    return {"research_pairs":len(selected["research"]),"control_pairs":len(selected["control"])}


def batch_result(z, feed, day, pending, max_transfers=2):
    from tools.data37_crossfeed_candidates import calendar_metadata, offset_seconds
    research, controls = batch_plan(feed,pending)
    controls -= research
    aliases = batch_aliases()
    scope = research | controls
    calendar = calendar_metadata(z,day)
    offset = offset_seconds(z,day)
    stops={s["stop_id"]:s for s in rows(z,"stops.txt")}
    reviewed=reviewed_endpoint_matches(feed,stops)
    inventory=station_inventory(z,aliases,scope,reviewed)
    mapped={ident for item in inventory for ident in item["routing_labels"]}
    valid_calendar=calendar["date_covered"] and bool(calendar["active_services"])
    links=reviewed_transfer_links(z,feed,stops)
    # A calendar conflict must not export or count a service sample.
    if valid_calendar:
        candidates, stats = collect(z,day,scope,max_transfers,
                                    rail_only=feed.startswith("germany_"),
                                    endpoint_aliases=aliases,public_only=True,
                                    include_metadata=True,endpoint_filter=batch_endpoint_allowed,
                                    station_matches=reviewed,transfer_links=links)
    else:
        candidates=[]
        stats={"active_trips":None,"matched_stop_counts":{
            k:sum(k in item["routing_labels"] for item in inventory) for k in sorted({x for pair in scope for x in pair})}}
    found = {(r["base_id"],r["destination_id"]) for r in candidates}
    transfers=transfer_diagnostics(z,feed,stops)
    def reason(pair):
        b,d=pair
        if not valid_calendar:
            return "calendar_inconclusive"
        if b not in mapped or d not in mapped:
            return "both_endpoints_unmapped" if b not in mapped and d not in mapped else (
                "origin_unmapped" if b not in mapped else "destination_unmapped")
        if pair in found:
            return "candidate_only"
        # Do not claim a transfer is the cause of every missing journey.
        return "no_sample_mapped_endpoints"
    pair_diagnostics=[{"pair":list(pair),"status":reason(pair)} for pair in sorted(research)]
    mapped_pairs=sum(b in mapped and d in mapped for b,d in research)
    status = ("inconclusive_calendar" if not calendar["date_covered"] or not calendar["active_services"]
              else "sample_read" if found & research
              else "control_only_sample_read" if found & controls
              else "inconclusive_no_sample")
    result={"collection_status":status,"calendar":calendar,"utc_offset_seconds":offset,
            "station_inventory":inventory,
            "reviewed_endpoint_matches":reviewed,
            "transfer_diagnostics":transfers,
            "reviewed_directed_transfer_links":[{"from_stop_id":a,"to_stop_id":b,"minimum_seconds":m}
                for (a,b),m in sorted(links.items())],
            "mapped_research_pair_count":mapped_pairs,
            "calendar_eligible_mapped_pair_count":mapped_pairs if valid_calendar else 0,
            "research_pair_diagnostics":pair_diagnostics,
            "unmatched_station_diagnostics":unmatched_station_diagnostics(z),
            "last_mile_line_diagnostics":line_diagnostics(z,feed,day),**stats,
            "research_scope":[list(p) for p in sorted(research)],
            "control_scope":[list(p) for p in sorted(controls)],
            "research_candidates":[r for r in candidates if (r["base_id"],r["destination_id"]) in research],
            "control_candidates":[r for r in candidates if (r["base_id"],r["destination_id"]) in controls],
            "unresolved_research_pairs":[list(p) for p in sorted(research-found)],
            "limitations":["same-stop or explicitly reviewed directed Fluo transfers only; no cross-feed joins",
                           "20-minute hypothetical allowance, not a guaranteed connection",
                           "actual endpoint IDs retained; distinct named stops not equated",
                           "school/seasonal/access restrictions and disruptions require separate review",
                           "no result does not imply no service; no promotion, return, fare or 2027 guarantee",
                           "bounded search retains one middle continuation per departure; not exhaustive",
                           "revisiting a stop/parent at leg boundaries is excluded; intermediate stops not exhaustively checked"]}
    result["selected_counts"]=validate_batch_export(result,day)
    return result


def validate_batch_source(feed, final_url, z):
    """Exact known final paths, plus content identity for shared API endpoint.
    Query tokens are not persisted. Reject unknown redirects.
    """
    from tools.data37_crossfeed_candidates import stable_final_url
    actual=stable_final_url(final_url)
    expected={"fluo_integrated":"https://tsi.grandest2.cityway.fr/ftp/opendata/REGION_GRANDEST.gtfs.zip",
              "fluo_67":"https://api.grandest2.cityway.fr/exs/GTFS",
              "fluo_68":"https://api.grandest2.cityway.fr/exs/GTFS"}.get(feed,BATCH_FEEDS[feed][0])
    if actual != expected:
        raise ValueError("unexpected final feed resource")
    # The regional APIs share the final path; check actual route and stop
    # identities, not only host/path or a query token.
    signature={"fluo_67":("500","500",{"2089A","2187A"}),
               "fluo_68":("1003228","816",{"130","575"}),
               "fluo_integrated":("CG67:500","500",{"CG67:2089A","CG67:2187A"})}.get(feed)
    if signature:
        rid,line,ids=signature
        if (not any(r["route_id"]==rid and r.get("route_short_name")==line
                    for r in rows(z,"routes.txt"))
                or not ids <= {s["stop_id"] for s in rows(z,"stops.txt")}):
            raise ValueError("feed content identity not reproduced")
    return actual


def probe_selection(mode, dates, feeds):
    from tools.data37_crossfeed_candidates import sample_days
    available=FEEDS if mode=="legacy" else BATCH_FEEDS if mode=="data39b" else None
    if available is None:
        raise ValueError("unsupported probe mode")
    names=[v.strip() for v in feeds.split(",")] if feeds else list(available)
    if not names or len(names)!=len(set(names)) or any(n not in available for n in names):
        raise ValueError("duplicate or unsupported probe feed")
    days=sample_days(dates or ("2026-12-05" if mode=="legacy" else "2026-12-05,2026-12-08"),
                     require_swiss="swiss" in names)
    return {"days":days,"feeds":names}


def run_research_batch(output,day,feed_names,max_transfers):
    pending=batch_scope(json.loads(MANIFEST.read_text()),json.loads(BATCH_AUDIT.read_text()))
    report={"schema_version":2,"batch":"DATA39B","scope_size":len(pending),
            "provenance":{"commit":os.environ.get("GITHUB_SHA"),"run_id":os.environ.get("GITHUB_RUN_ID"),
                          "job":os.environ.get("GITHUB_JOB"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),
                          "collector_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
            "service_date":day.isoformat(),"max_transfers":max_transfers,
            "feeds":{},"promotion_count":0}
    for name in feed_names:
        source=BATCH_FEEDS[name]
        try:
            data, final_url=download_feed(name,source=source)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                check_archive(z,name)
                final=validate_batch_source(name,final_url,z)
                result=batch_result(z,name,day,pending,max_transfers)
            report["feeds"][name]={**result,"source_url":source[1],
                "requested_download_url":source[0],"final_url":final,
                "sha256":hashlib.sha256(data).hexdigest(),
                "retrieved_at":dt.datetime.now(dt.timezone.utc).isoformat()}
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
            report["feeds"][name]={"source_url":source[1],"requested_download_url":source[0],
                "collection_status":"error","error_type":type(exc).__name__,
                "research_candidates":[],"control_candidates":[]}
        output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    if any(x["collection_status"]=="error" for x in report["feeds"].values()):
        raise SystemExit("At least one requested research feed failed; inspect artifact")
    print("DATA39B_RESEARCH_RESULT",json.dumps({
        "service_date":report["service_date"],
        "scope_size":report["scope_size"],
        "feeds":{n:{"status":f["collection_status"],
                    "mapped_pairs":f.get("mapped_research_pair_count"),
                    "research_candidates":len(f["research_candidates"]),
                    "control_candidates":len(f["control_candidates"]),
                    "selected_counts":f.get("selected_counts")}
                 for n,f in report["feeds"].items()},
        "promotion_count":0}))
    print("DATA39B_REPORT_SHA256",hashlib.sha256(output.read_bytes()).hexdigest())

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--day",type=dt.date.fromisoformat,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--feeds",nargs="+",choices=sorted(set(FEEDS)|set(BATCH_FEEDS)))
    parser.add_argument("--batch",choices=("data39b",))
    parser.add_argument("--max-transfers",type=int,choices=(0,1,2),default=2)
    args=parser.parse_args()
    available=BATCH_FEEDS if args.batch else FEEDS
    feeds=args.feeds or list(available)
    if len(set(feeds)) != len(feeds) or any(f not in available for f in feeds):
        parser.error("duplicate or unsupported feed for selected batch")
    if args.batch:
        run_research_batch(args.output,args.day,feeds,args.max_transfers)
    else:
        run(args.output,args.day,feeds,args.max_transfers)
