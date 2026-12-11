"""DATA55 final bounded gap scan. Exact source rows, candidate only."""
import argparse
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import zipfile
from bisect import bisect_left, bisect_right
from collections import defaultdict

from tools.data37_gtfs_candidates import check_archive, download_feed, rows, active_services, norm
from tools.data37_crossfeed_candidates import stable_final_url, hub_mapping
from tools.data50b1_post_change_scan import SOURCES, PINNED, verified_redirect
from tools.data54_alsace_gap_scan import SPECS
from tools.data53_belgian_return_scan import BELGIAN, BELGIAN_SHA256
from tools.data52_vianden_return_scan import LU_SOURCE

DAY = dt.date(2026, 12, 20)
DAYKEY = DAY.strftime("%Y%m%d")
SOURCES_ALL = {
    "sncf": (*SOURCES["sncf"], PINNED["sncf"]),
    "swiss": (*SOURCES["swiss"], PINNED["swiss"]),
    "sncb": (*BELGIAN, BELGIAN_SHA256),
    "lu": (*LU_SOURCE, "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1"),
    "fluo": ("https://transport.data.gouv.fr/resources/83634/download",
             "https://transport.data.gouv.fr/resources/83634", None),
}
CODES = {"87212225":"saverne", "87214056":"selestat", "87212027":"strasbourg",
         "87182014":"colmar", "87182063":"mulhouse", "87184002":"belfort",
         "85000109":"basel", "87192039":"metz", "82001000":"luxembourg",
         "88140010":"brussels", "8000107":"freiburg"}
LU_STOPS = {"000130301006":"vianden", "000140701053":"ettelbruck",
            "000140701022":"ettelbruck", "000200405060":"luxembourg"}
# Fixed corridor templates only; never unconstrained route search.
TEMPLATES = {
    ("selestat","bruges_be"): [
        ("selestat","strasbourg","brussels","bruges_be"),
        ("selestat","strasbourg","metz","luxembourg","brussels","bruges_be")],
    ("selestat","oeschinen"): [
        ("selestat","basel","spiez","oeschinen"),
        ("selestat","basel","bern","oeschinen")],
    ("saverne","oeschinen"): [
        ("saverne","selestat","basel","spiez","oeschinen"),
        ("saverne","strasbourg","basel","spiez","oeschinen"),
        ("saverne","strasbourg","basel","bern","oeschinen")],
    ("freiburg","saverne"): [
        ("freiburg","strasbourg","saverne"),
        ("freiburg","basel","strasbourg","saverne"),
        ("freiburg","mulhouse","strasbourg","saverne")],
    ("riquewihr","selestat"): [
        ("riquewihr","selestat"), ("riquewihr","colmar","selestat")],
    ("riquewihr","saverne"): [
        ("riquewihr","selestat","saverne"),
        ("riquewihr","colmar","strasbourg","saverne"),
        ("riquewihr","colmar","selestat","saverne")],
    ("haut_koenigsbourg","saverne"): [
        ("haut_koenigsbourg","selestat","saverne"),
        ("haut_koenigsbourg","selestat","strasbourg","saverne")],
    ("belfort","selestat"): [("belfort","mulhouse","selestat")],
}
for base in ("selestat","saverne"):
    corridors = [(base,"strasbourg","metz","luxembourg","ettelbruck","vianden"),
                 (base,"strasbourg","luxembourg","ettelbruck","vianden")]
    if base == "saverne":
        corridors.append((base,"metz","luxembourg","ettelbruck","vianden"))
    TEMPLATES[(base,"vianden")] = corridors
    TEMPLATES[("vianden",base)] = [tuple(reversed(c)) for c in corridors]
PAIRS = {p for ts in TEMPLATES.values() for t in ts for p in zip(t,t[1:])}

def identity(feed, stops):
    if feed == "swiss":
        result = hub_mapping(feed, stops, hub_specs=SPECS)
        return {k: ("oeschinen" if v == "kandersteg" else v)
                for k,v in result.items() if v in ("basel","bern","spiez","kandersteg")}
    result = {}
    for sid, r in stops.items():
        if r.get("location_type") not in ("0", "", None):
            continue
        if feed in ("sncf", "fluo"):
            code = next((code for code in CODES if sid.endswith(code)), None)
            if code and (sid.startswith("StopPoint:OCE") if feed=="sncf" else sid.startswith("SNCF:OCE")):
                result[sid] = CODES[code]
            if feed == "fluo" and sid in ("CG68:575","CG68:130","CG67:2089A","CG67:2187A"):
                result[sid] = {"CG68:575":"riquewihr","CG68:130":"colmar",
                               "CG67:2089A":"selestat","CG67:2187A":"haut_koenigsbourg"}[sid]
            if feed == "sncf" and norm(r["stop_name"]) in ("riquewihr poste","riquewihr"):
                result[sid] = "riquewihr"
            if feed == "sncf" and norm(r["stop_name"]) in ("selestat","selestat gare sncf") and "Car" in sid:
                result[sid] = "selestat"
        elif feed=="lu" and sid in LU_STOPS:
            result[sid] = LU_STOPS[sid]
        elif feed=="sncb":
            p = r.get("parent_station","")
            if p == "gs:nmbssncb:S8891009" and norm(r["stop_name"]) in ("bruges","brugge"):
                result[sid] = "bruges_be"
            elif p == "gs:nmbssncb:S8814001":
                result[sid] = "brussels"
    return result

def clock(s):
    h,m,sec = map(int,s.split(":"))
    return h*3600+m*60+sec

def scan(feed):
    url, source, pinned = SOURCES_ALL[feed]
    raw, final = download_feed(feed, source=(url,source))
    sha = hashlib.sha256(raw).hexdigest()
    if pinned and sha != pinned:
        raise ValueError("Pinned archive mismatch")
    if feed in ("sncf","swiss") and not verified_redirect(feed,final):
        raise ValueError("Unexpected pinned redirect")
    if feed in ("sncb","lu") and stable_final_url(final)!=url:
        raise ValueError("Unexpected archive redirect")
    if feed=="fluo" and stable_final_url(final)!="https://tsi.grandest2.cityway.fr/ftp/opendata/REGION_GRANDEST.gtfs.zip":
        raise ValueError("Unexpected Fluo redirect")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,feed)
        stops = {r["stop_id"]:r for r in rows(z,"stops.txt")}
        mapping = identity(feed,stops)
        active = active_services(z,DAY)
        freq = {r["trip_id"] for r in rows(z,"frequencies.txt")}
        routes = {r["route_id"]:r for r in rows(z,"routes.txt")}
        trips = {r["trip_id"]:r for r in rows(z,"trips.txt") if r["service_id"] in active and r["trip_id"] not in freq}
        times = defaultdict(list)
        for r in rows(z,"stop_times.txt"):
            if r["trip_id"] in trips and r["stop_id"] in mapping:
                times[r["trip_id"]].append(r)
        legs = []
        for tid, ss in times.items():
            t=trips[tid]
            route=routes[t["route_id"]]
            kind=route["route_type"]
            rail=kind=="2" or kind in ("101","102","106","109")
            bus=kind=="3" or kind in ("200","201","202","204","700","701","702","704")
            if not (rail or bus):
                continue
            ss.sort(key=lambda x:int(x["stop_sequence"]))
            for i,a in enumerate(ss):
                for b in ss[i+1:]:
                    origin,dest=mapping[a["stop_id"]],mapping[b["stop_id"]]
                    if (origin,dest) not in PAIRS or a["pickup_type"] not in ("","0") or b["drop_off_type"] not in ("","0"):
                        continue
                    if bus and not ((feed=="lu" and route.get("route_short_name") in ("180","181")
                                      and {origin,dest}=={"vianden","ettelbruck"})
                                    or (feed in ("sncf","fluo") and origin in ("riquewihr","haut_koenigsbourg"))):
                        continue
                    dep,arr=clock(a["departure_time"]),clock(b["arrival_time"])
                    if not 5*3600<=dep<arr<24*3600:
                        continue
                    legs.append(dict(feed=feed, origin=origin,dest=dest,mode="rail" if rail else "bus",
                                     dep=dep,arr=arr,trip=t,route=route,a=a,b=b,
                                     sa=stops[a["stop_id"]],sb=stops[b["stop_id"]]))
        used={l["trip"]["service_id"] for l in legs}
        calendars={r["service_id"]:r for r in rows(z,"calendar.txt") if r["service_id"] in used}
        exceptions=defaultdict(list)
        for r in rows(z,"calendar_dates.txt"):
            if r["service_id"] in used and r["date"]==DAYKEY:
                exceptions[r["service_id"]].append(r)
        rules=[r for r in rows(z,"transfers.txt") if r.get("from_stop_id") in mapping and r.get("to_stop_id") in mapping]
        for l in legs:
            sid=l["trip"]["service_id"]
            l["calendar"]=calendars.get(sid)
            l["exceptions"]=exceptions[sid]
        report=dict(feed=feed,source_url=source,archive_url=url,final_url=stable_final_url(final),
                    sha256=sha,date=DAY.isoformat(),legs=legs,rules=rules,promotion_count=0)
    print("DATA55_SCAN",feed,sha,len(legs),sorted(set(mapping.values())))
    return report

def join(reports):
    if len(reports)!=len(SOURCES_ALL) or {r["feed"] for r in reports}!=set(SOURCES_ALL):
        raise ValueError("Incomplete feed set")
    index=defaultdict(list)
    rules={}
    for r in reports:
        for l in r["legs"]:
            index[l["origin"],l["dest"]].append(l)
        rules[r["feed"]]=r["rules"]
    for pair,ls in index.items():
        ls.sort(key=lambda x:x["dep"])
    def minimum(a,b):
        base=60*60 if a["dest"]=="brussels" and a["feed"]!=b["feed"] else 30*60 if a["dest"] in ("selestat","luxembourg") and a["mode"]!=b["mode"] else 20*60
        if a["feed"]==b["feed"]:
            match=[r for r in rules[a["feed"]] if r.get("from_stop_id")==a["sb"]["stop_id"] and r.get("to_stop_id")==b["sa"]["stop_id"]]
            if any(r.get("transfer_type")=="3" for r in match): return None
            base=max([base]+[int(r.get("min_transfer_time") or 0) for r in match])
        return base
    result=[]
    for pair,templates in TEMPLATES.items():
        outbound=pair[0] in ("selestat","saverne")
        best=None
        for t in templates:
            paths=[[]]
            for i,edge in enumerate(zip(t,t[1:])):
                next_paths=[]
                for path in paths:
                    for l in index[edge]:
                        if i==0:
                            if outbound and not 6*3600<=l["dep"]<=12*3600: continue
                            if not outbound and not 15*3600<=l["dep"]<=20*3600: continue
                        else:
                            a=path[-1]
                            wait=l["dep"]-a["arr"]
                            m=minimum(a,l)
                            if m is None or not m<=wait<=180*60: continue
                            if any((x["feed"],x["trip"]["trip_id"])==(l["feed"],l["trip"]["trip_id"]) for x in path): continue
                        next_paths.append(path+[l])
                # Keep bounded distinct endpoints and first departures, not an exhaustive routing claim.
                next_paths.sort(key=lambda p:(p[-1]["arr"]-p[0]["dep"],p[-1]["arr"]))
                paths=next_paths[:300]
                if not paths: break
            for p in paths:
                score=(p[-1]["arr"]-p[0]["dep"],len(p),p[-1]["arr"])
                if best is None or score<best[0]: best=(score,p)
        if best is not None:
            score,p=best
            candidate=dict(pair=pair,seconds=score[0],legs=p,minimums=[minimum(a,b) for a,b in zip(p,p[1:])],
                           promotion_count=0,valid_for_2027=False)
            result.append(candidate)
            print("DATA55_FINAL",json.dumps(candidate,ensure_ascii=False,separators=(",",":")))
        else: print("DATA55_UNRESOLVED",pair)
    return dict(date=DAY.isoformat(),candidates=result,promotion_count=0,
                sources=[{k:v for k,v in r.items() if k not in ("legs","rules")} for r in reports],
                unresolved=[p for p in TEMPLATES if p not in {tuple(c["pair"]) for c in result}])

def main():
    p=argparse.ArgumentParser()
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--feed",choices=SOURCES_ALL)
    mode.add_argument("--inputs",type=Path)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    result=scan(args.feed) if args.feed else join([json.loads(f.read_text()) for f in sorted(args.inputs.rglob("data55-final-*.json"))])
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")

if __name__=="__main__":
    main()
