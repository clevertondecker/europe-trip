"""Offline BASE04A composition of dated GTFS legs.

Bounded research search, not a trip planner or an admission gate. A physical
station identity is not a commercial or operational connection guarantee.
"""
import argparse
from bisect import bisect_left, bisect_right
from collections import defaultdict, Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04a_corridor_scan import SCOPE, BASE_HUBS, GROUPS, DESTINATION_PROXIES
from tools.base04a_gtfs_pilot import WINDOWS
from tools.data37_gtfs_candidates import public_route_type

MANIFEST = SCOPE.with_name("base04a_corridors_full_2026_12.json")
MAX_LEGS = 4
MAX_WAIT = 180 * 60
MAX_DURATION = 12 * 3600
BEAM = 60
ALTERNATIVES = 2
HUBS = BASE_HUBS | {h for hubs, _ in GROUPS.values() for h in hubs}
# Exact station parent identities observed in the retained source inventories.
# Deliberately not inferred from label or proximity. Different terminals remain
# distinct. Cross-feed rail interchange is still a hypothesis, never verified.
FRENCH = {
    "angers": "87484006", "basel": "85000109", "belfort": "87184002",
    "bern": "85070003", "brussels_midi": "88140010", "colmar": "87182014",
    "dijon": "87713040", "dol_de_bretagne": "87478073", "freiburg": "80143503",
    "karlsruhe": "80142281", "kehl": "80142927", "lamballe": "87473108",
    "lausanne": "85011205", "lille_europe": "87223263", "lille_flandres": "87286005",
    "luxembourg": "82001000", "metz": "87192039", "mulhouse": "87182063",
    "nancy": "87141002", "offenburg": "80143099", "paris_est": "87113001",
    "paris_nord": "87271007", "rennes": "87471003", "saverne": "87212225",
    "selestat": "87214056", "strasbourg": "87212027", "stuttgart": "80290346",
}
FLUO = {"angers":"5756", "basel":"166742", "belfort":"151804", "brussels_midi":"208792",
    "colmar":"139982", "dijon":"151789", "freiburg":"155791", "karlsruhe":"9965",
    "kehl":"178098", "lille_europe":"151870", "lille_flandres":"152060",
    "luxembourg":"171902", "metz":"7334", "mulhouse":"61967", "nancy":"6374",
    "offenburg":"202280", "paris_est":"179165", "rennes":"151853", "saverne":"28337",
    "selestat":"8637", "strasbourg":"144528", "stuttgart":"151904"}
GERMAN = {"amsterdam":"46x0", "basel":"5mh4", "bern":"8kda", "brussels_midi":"cgsg",
    "cologne":"bw2x", "freiburg":"6vyg", "interlaken_ost":"tdr", "karlsruhe":"9xle",
    "kehl":"1clt", "liege":"dp8z", "luxembourg":"2yn9", "metz":"611z",
    "mulhouse":"5h2q", "offenburg":"eor9", "paris_est":"e0de", "paris_nord":"9iau",
    "rotterdam":"5110", "saarbrucken":"7jkt", "spiez":"dyj6", "strasbourg":"83sy",
    "stuttgart":"7zm5", "zurich":"ba8b"}
SWISS = {"amsterdam":"8400058", "angers":"8748400", "basel":"ch:1:sloid:10",
    "belfort":"8718400", "bern":"ch:1:sloid:7000", "brussels_midi":"8814001",
    "colmar":"8718201", "dijon":"8771304", "freiburg":"8014350",
    "grindelwald":"ch:1:sloid:7380", "interlaken_ost":"ch:1:sloid:7492",
    "karlsruhe":"8014228", "lausanne":"ch:1:sloid:1120", "lauterbrunnen":"ch:1:sloid:7384",
    "lille_europe":"8722326", "lille_flandres":"8728600", "metz":"8719203",
    "mulhouse":"8718206", "nancy":"8714100", "offenburg":"8014309", "paris_est":"8711300",
    "rennes":"8747100", "saverne":"8721222", "selestat":"8721405", "spiez":"ch:1:sloid:7483",
    "strasbourg":"8721202", "stuttgart":"8029034", "zurich":"ch:1:sloid:3000"}
BELGIAN = {"arlon":"8866001", "brussels_midi":"8814001", "liege":"8841004", "namur":"8863008"}
DUTCH = {"amsterdam":"stoparea:18188","rotterdam":"stoparea:17894",
         "brussels_midi":"stoparea:482359","cologne":"stoparea:489912"}


def rail(kind):
    return kind == "2" or (kind.isdigit() and 100 <= int(kind) <= 117)


def effective_rail(leg):
    # Published route_type can remain rail for a replacement coach.
    # Treat contradictory modes conservatively; never authorize a rail-only
    # station interchange from a coach stop or a CTE replacement trip.
    stops = (leg.get("origin_stop_id",""),leg.get("destination_stop_id",""))
    return (rail(leg["route_type"]) and not any("ocecar" in s.casefold() for s in stops)
            and ":CTE:" not in leg.get("trip_id",""))


def parent_identity(feed, ident, stop):
    parent = stop.get("parent_station") or ""
    if feed == "sncf":
        expected = "StopArea:OCE" + FRENCH[ident] if ident in FRENCH else None
    elif feed == "fluo_integrated":
        expected = "ST:" + FLUO[ident] if ident in FLUO else None
    elif feed.startswith("germany_"):
        expected = GERMAN.get(ident)
    elif feed == "swiss":
        expected = "Parent" + SWISS[ident] if ident in SWISS else None
    elif feed == "sncb":
        expected = "gs:nmbssncb:S" + BELGIAN[ident] if ident in BELGIAN else None
    elif feed == "ovapi_nl":
        expected = DUTCH.get(ident)
    elif feed == "lu":
        return ident == "luxembourg" and stop["stop_id"] == "000200405060"
    else:
        expected = None
    return expected is not None and expected == parent


def rule_floor(rules, default):
    minimum = default
    for r in rules:
        # Specific rules cannot safely be assumed applicable or irrelevant.
        if r.get("transfer_type") not in ("0", "2") or any(
            r.get(k) for k in ("from_route_id", "to_route_id", "from_trip_id", "to_trip_id")
        ):
            return None
        try:
            value = int(r.get("min_transfer_time") or 0)
        except (ValueError, TypeError):
            return None
        if value < 0 or (r["transfer_type"] == "2" and not r.get("min_transfer_time")):
            return None
        minimum = max(minimum, value)
    return minimum


def selestat_coach_hypothesis(left,right,sa,sb):
    """Narrow documented physical interchange, not a reversed GTFS rule."""
    return (left["feed"] == right["feed"] == "fluo_integrated"
        and left["destination_id"] == right["origin_id"] == "selestat"
        and left["destination_stop_id"] in ("SNCF:OCETrainTER87214056","SNCF:OCETGVINOUI87214056")
        and right["origin_stop_id"] == "SNCF:OCECarTER87214056"
        and right["destination_id"] == "chatenois"
        and right["destination_stop_id"] in ("SNCF:OCECarTER87640441","SNCF:OCECarTER87640458")
        and right.get("route_short_name") == "P811"
        and effective_rail(left) and right["route_type"] == "3"
        and sa.get("parent_station") == sb.get("parent_station") == "ST:8637"
        and sb.get("stop_code") == "4700253"
        and all(s.get("stop_lat") == "48.259824" and s.get("stop_lon") == "7.443157" for s in (sa,sb)))


def colmar_813_hypothesis(left,right,sa,sb):
    """Documented station complex, no inferred GTFS transfer rule."""
    if left["feed"] != right["feed"] or left["feed"] != "fluo_integrated":
        return False
    if left["destination_id"] != "colmar" or right["origin_id"] != "colmar":
        return False
    if sa.get("parent_station") != "ST:139982" or sb.get("parent_station") != "ST:139982":
        return False
    rail_ids={"SNCF:OCETrainTER87182014","SNCF:OCETGVINOUI87182014","SNCF:OCEOUIGO87182014"}
    bus_ids={"CG68:130":"4791377","CG68:8036":"4792300"}
    a,b=left["destination_stop_id"],right["origin_stop_id"]
    def bus(l, destination):
        return l.get("route_short_name")=={"kaysersberg":"813","eguisheim":"830","riquewihr":"816"}.get(destination) and destination in ("kaysersberg","eguisheim","riquewihr") and l["route_type"] in ("3","204")
    # Only CG68:130 (code 4791377) is reviewed for lines 830/816.
    def platform(sid, destination):
        return sid in bus_ids and (destination=="kaysersberg" or sid=="CG68:130")
    return ((a in rail_ids and effective_rail(left) and b in bus_ids
             and sb.get("stop_code")==bus_ids[b] and bus(right,right["destination_id"])
             and platform(b,right["destination_id"]))
            or (a in bus_ids and sa.get("stop_code")==bus_ids[a] and bus(left,left.get("origin_id"))
                and platform(a,left.get("origin_id")) and b in rail_ids and effective_rail(right)))


def ettelbruck_vianden_hypothesis(left,right,sa,sb):
    """Exact documented station/coach terminal, with a 30-minute hypothesis."""
    if left["feed"] != right["feed"] or left["feed"] != "lu":
        return False
    if left["destination_id"] != "ettelbruck" or right["origin_id"] != "ettelbruck":
        return False
    train="000140701022"
    coach="000140701053"
    a,b=left["destination_stop_id"],right["origin_stop_id"]
    def match(s,ident):
        expected={train:("Ettelbruck, Gare",49.847968,6.107725),
                  coach:("Ettelbruck, Gare routière",49.847235,6.106127)}[ident]
        try:
            return (s["stop_name"]==expected[0] and
                    abs(float(s["stop_lat"])-expected[1])<=0.0002 and
                    abs(float(s["stop_lon"])-expected[2])<=0.0002)
        except (KeyError,TypeError,ValueError):
            return False
    def bus(l):
        return l["route_type"]=="3" and l.get("route_short_name") in ("180","181")
    if {a,b}!={train,coach} or not (match(sa,a) and match(sb,b)):
        return False
    return ((a==train and effective_rail(left) and bus(right) and right["destination_id"]=="vianden")
            or (a==coach and bus(left) and left.get("origin_id")=="vianden" and effective_rail(right)))


def connection(left, right, stops, rules, *, parent_check=parent_identity):
    hub = left["destination_id"]
    if hub != right["origin_id"] or hub not in HUBS:
        return None
    f, g = left["feed"], right["feed"]
    a, b = left["destination_stop_id"], right["origin_stop_id"]
    sa, sb = stops[f][a], stops[g][b]
    pa, pb = sa.get("parent_station"), sb.get("parent_station")
    wait = right["departure_seconds"] - left["arrival_seconds"]
    if not 1200 <= wait <= MAX_WAIT:
        return None
    explicit = []
    if f == g:
        for x,y in {(a,b),(a,pb),(pa,b),(pa,pb)}:
            if x and y:
                explicit.extend(rules[f].get((x,y), ()))
        floor = rule_floor(explicit,1200)
        if floor is None:
            return None
        if a == b:
            kind = "same_stop_hypothesis"
        elif explicit:
            kind = "published_directed_transfer_hypothesis"
        elif selestat_coach_hypothesis(left,right,sa,sb) or colmar_813_hypothesis(left,right,sa,sb) or ettelbruck_vianden_hypothesis(left,right,sa,sb):
            floor = max(floor,1800)
            kind = "documented_physical_interchange_hypothesis"
        elif effective_rail(left) and effective_rail(right) and pa and pa == pb and (
            parent_check(f,hub,sa) and parent_check(g,hub,sb)
        ):
            floor = max(floor,1800)
            kind = "same_station_rail_hypothesis"
        else:
            return None
    else:
        if not (effective_rail(left) and effective_rail(right)
                and parent_check(f,hub,sa) and parent_check(g,hub,sb)):
            return None
        # No published rule spans these two feeds. Reject any explicit
        # restriction on each actual stop/parent interchange locally.
        local = []
        for feed, sid, parent in ((f,a,pa),(g,b,pb)):
            for x,y in {(sid,sid),(sid,parent),(parent,sid),(parent,parent)}:
                if x and y:
                    local.extend(rules[feed].get((x,y),()))
        floor = rule_floor(local,1800)
        if floor is None:
            return None
        kind = "cross_feed_rail_station_hypothesis"
    if wait < floor:
        return None
    return {"hub":hub,"from_feed":f,"to_feed":g,"from_stop_id":a,"to_stop_id":b,
            "wait_seconds":wait,"minimum_seconds":floor,"status":kind}


def extend_hub_path(previous, leg):
    # Review interior hubs as well as transfer boundaries. A train may pass a
    # destination before a later interchange sends the journey backwards.
    seq = [leg["origin_id"], *leg.get("reviewed_hub_path", ()), leg["destination_id"]]
    path = list(previous)
    for hub in seq:
        if path and path[-1] == hub:
            continue
        if hub in path:
            return None
        path.append(hub)
    return tuple(path)


def load_reports(directory, manifest):
    reports = {}
    for item in manifest["sources"]:
        feed = item["feed"]
        path = directory / f"{feed}.zip"
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["zip_sha256"]:
            raise ValueError("Original artifact hash mismatch")
        with zipfile.ZipFile(path) as z:
            if len(z.namelist()) != 1:
                raise ValueError("Unexpected ZIP entries")
            report = json.loads(z.read(z.namelist()[0]))
        if (report["feed"] != feed or report["sha256"] != item["archive_sha256"]
            or report["promotion_count"] != 0 or report["valid_for_2027"] is not False
            or [d["service_date"] for d in report["days"]] != manifest["service_dates"]):
            raise ValueError("Artifact identity mismatch")
        reports[feed] = report
    return reports


def merge_villages(report, path, metadata):
    """Same byte-identical Fluo edition: merge raw evidence, not feed votes."""
    if hashlib.sha256(path.read_bytes()).hexdigest() != metadata["zip_sha256"]:
        raise ValueError("Village artifact hash mismatch")
    with zipfile.ZipFile(path) as z:
        if len(z.namelist()) != 1:
            raise ValueError("Unexpected village ZIP entries")
        extra = json.loads(z.read(z.namelist()[0]))
    if (extra["feed"] != report["feed"] or extra["sha256"] != report["sha256"]
        or extra["sha256"] != metadata["archive_sha256"] or extra["promotion_count"] != 0
        or extra["valid_for_2027"] is not False):
        raise ValueError("Village edition or status mismatch")
    if [d["service_date"] for d in extra["days"]] != [d["service_date"] for d in report["days"]]:
        raise ValueError("Village dates mismatch")
    def unique(items):
        return list({json.dumps(r,sort_keys=True,ensure_ascii=False):r for r in items}.values())
    inventory = {}
    for stop in report["endpoint_inventory"] + extra["endpoint_inventory"]:
        sid=stop["stop_id"]
        if sid in inventory and inventory[sid]!=stop:
            raise ValueError("Conflicting village endpoint")
        inventory[sid]=stop
    report["endpoint_inventory"]=list(inventory.values())
    report["planned_edges"]=sorted(set(map(tuple,report["planned_edges"]+extra["planned_edges"])))
    report["mapped_edges"]=sorted(set(map(tuple,report["mapped_edges"]+extra["mapped_edges"])))
    for original, additional in zip(report["days"],extra["days"]):
        if original["calendar"]!=additional["calendar"]:
            raise ValueError("Same edition calendar mismatch")
        original["segments"]=unique(original["segments"]+additional["segments"])
        for key,rows in additional["source_rows"].items():
            original["source_rows"][key]=unique(original["source_rows"].get(key,[])+rows)


def compose_day(reports, scope, day, *, focus=None, max_legs=MAX_LEGS, windows=None, paris_interstation=False, parent_check=parent_identity, pair_limits=()):
    if paris_interstation:
        from tools.base04a_paris_transfer import ALTERNATE_HUBS, reviewed_connection
    else:
        ALTERNATE_HUBS = {}
    windows = WINDOWS if windows is None else windows
    if not windows or not set(windows) <= set(WINDOWS) or any(not 0<=a<b<=86400 for a,b in windows.values()):
        raise ValueError("Invalid sample windows")
    stops, rules, outgoing = {}, {}, defaultdict(list)
    offsets = set()
    for f, report in reports.items():
        sample = next(d for d in report["days"] if d["service_date"] == day)
        if not sample["calendar"]["date_covered"] or not sample["calendar"]["active_services"]:
            continue
        if sample["segments"]:
            offsets.add(sample["utc_offset_seconds"])
        stops[f] = {r["stop_id"]:r for r in sample["source_rows"]["stops"]}
        rules[f] = defaultdict(list)
        for r in sample["source_rows"]["transfers"]:
            rules[f][r.get("from_stop_id"),r.get("to_stop_id")].append(r)
        inv = {r["stop_id"]:r["identity"] for r in report["endpoint_inventory"]}
        for s in sample["segments"]:
            a,b = s["base_id"],s["destination_id"]
            l = dict(s["legs"][0],feed=f,origin_id=a,destination_id=b)
            if (a == b or inv[l["origin_stop_id"]] != a or inv[l["destination_stop_id"]] != b
                or l["origin_stop_id"] not in stops[f] or l["destination_stop_id"] not in stops[f]
                or not public_route_type(l["route_type"])
                or not 0 <= l["departure_seconds"] < l["arrival_seconds"] < 172800):
                raise ValueError("Invalid segment endpoint or clock")
            outgoing[a].append(l)
    if offsets != {3600}:
        raise ValueError("Unexpected or incompatible UTC offsets")
    index = {}
    for a, legs in outgoing.items():
        legs.sort(key=lambda l:(l["departure_seconds"],l["arrival_seconds"],l["feed"],l["trip_id"]))
        index[a] = ([l["departure_seconds"] for l in legs],legs)
    bases, destinations = set(scope["base_ids"]),set(scope["destination_ids"])
    proxy = lambda i: DESTINATION_PROXIES.get(i,i)
    best, attempted = {}, set()
    paired_extremes = {}
    if any(type(n) is not int or not 0<n<=MAX_DURATION for n in pair_limits):
        raise ValueError("Invalid paired duration limit")
    if focus is not None:
        destinations &= {focus}
    if not destinations or not 1<=max_legs<=6:
        raise ValueError("Invalid focused search")
    # Reachability ignores clocks and transfer validity: pruning only.
    reverse=defaultdict(set)
    for origin, legs in outgoing.items():
        for leg in legs:
            reverse[leg["destination_id"]].add(origin)
            for arrival_hub, departures in ALTERNATE_HUBS.items():
                if origin in departures:
                    reverse[leg["destination_id"]].add(arrival_hub)
    def distances(targets):
        seen={t:0 for t in targets}
        frontier=set(targets)
        for depth in range(1,max_legs+1):
            frontier={p for h in frontier for p in reverse[h]}-seen.keys()
            seen.update({p:depth for p in frontier})
        return seen
    for role in windows:
        attempted |= {(b,d,role) for b in bases for d in destinations}
    counters = Counter()

    @lru_cache(maxsize=30000)
    def next_options(feed, trip, sid, hub, arrival, mode, origin_sid, origin_id, route_short_name):
        if hub not in index or hub not in HUBS:
            return ()
        clock, legs = index[hub]
        left = {"feed":feed,"trip_id":trip,"destination_stop_id":sid,
                "destination_id":hub,"arrival_seconds":arrival,"route_type":mode,
                "origin_stop_id":origin_sid,"origin_id":origin_id,"route_short_name":route_short_name}
        groups = defaultdict(list)
        for next_hub in [hub,*ALTERNATE_HUBS.get(hub,())]:
            if next_hub not in index:
                continue
            clock, legs = index[next_hub]
            for r in legs[bisect_left(clock,arrival+1200):bisect_right(clock,arrival+MAX_WAIT)]:
                if (r["feed"],r["trip_id"]) == (feed,trip):
                    continue
                c = (connection(left,r,stops,rules,parent_check=parent_check) if next_hub==hub
                     else reviewed_connection(left,r,stops,rules))
                if c is not None:
                    groups[r["destination_id"],r["feed"],r["destination_stop_id"]].append((r,c))
        return tuple(x for v in groups.values() for x in sorted(v,key=lambda x:
            (x[0]["arrival_seconds"],x[0]["departure_seconds"]))[:ALTERNATIVES])

    def offer(role, legs, conns):
        first,last = legs[0],legs[-1]
        b,d = ((first["origin_id"],proxy(last["destination_id"])) if role=="outbound"
               else (last["destination_id"],proxy(first["origin_id"])))
        key = b,d,role
        if key not in attempted:
            return
        duration = last["arrival_seconds"]-first["departure_seconds"]
        terminal = last["destination_id"] if role=="outbound" else first["origin_id"]
        item = {"base_id":b,"destination_id":d,"direction":role,"service_date":day,
                "duration_seconds":duration,"legs":legs,"connections":conns,
                "terminal_identity":terminal,"departure_window_seconds":list(windows[role]),"last_mile_unresolved":d in ("oeschinen","rhine_falls"),
                "status":"candidate_only","valid_for_2027":False,"return_verified":False,
                "promoted":False}
        score = (duration,len(legs),first["departure_seconds"])
        if key not in best or score < best[key][0]:
            best[key] = (score,item)
        # A fastest itinerary need not maximize a same-day visit. Keep the
        # earliest arrival / latest departure for each exact terminal pair.
        # Optional research projection: preserve historical fastest defaults.
        if pair_limits and not item["last_mile_unresolved"]:
            endpoint=(first["feed"],first["origin_stop_id"],last["feed"],last["destination_stop_id"])
            modes=tuple(sorted({l["route_type"] for l in legs}))
            for limit in pair_limits:
                if duration>limit or last["arrival_seconds"]>=86400:
                    continue
                pk=(*key,*endpoint,modes,limit)
                ps=(last["arrival_seconds"] if role=="outbound" else -first["departure_seconds"],duration,len(legs))
                if pk not in paired_extremes or ps<paired_extremes[pk][0]:
                    paired_extremes[pk]=(ps,item)

    for role, window in windows.items():
        starts = bases if role=="outbound" else {i for i in index if proxy(i) in destinations}
        reach=distances({i for i in reverse if proxy(i) in destinations} if role=="outbound" else bases) if focus else None
        for origin in sorted(starts):
            for first in outgoing.get(origin,()):
                if reach is not None and reach.get(first["destination_id"],max_legs+1)>max_legs-1:
                    continue
                if not window[0]<=first["departure_seconds"]<window[1]:
                    continue
                initial = extend_hub_path((),first)
                if initial is None:
                    counters["interior_loop_rejected"] += 1
                    continue
                states = [([first],[],initial)]
                for depth in range(max_legs):
                    expanded = {}
                    for legs,conns,visited in states:
                        last = legs[-1]
                        if last["arrival_seconds"]-first["departure_seconds"]>MAX_DURATION:
                            continue
                        offer(role,legs,conns)
                        if depth==max_legs-1 or last["destination_id"] in bases:
                            continue
                        for nxt,conn in next_options(last["feed"],last["trip_id"],last["destination_stop_id"],
                                last["destination_id"],last["arrival_seconds"],last["route_type"],last["origin_stop_id"],last["origin_id"],last.get("route_short_name")):
                            counters["expansions"] += 1
                            if reach is not None and reach.get(nxt["destination_id"],max_legs+1)>max_legs-depth-2:
                                continue
                            if (nxt["destination_id"] in visited or
                                nxt["arrival_seconds"]-first["departure_seconds"]>MAX_DURATION or
                                any((l["feed"],l["trip_id"])==(nxt["feed"],nxt["trip_id"]) for l in legs)):
                                continue
                            if role=="inbound" and nxt["destination_id"] not in HUBS|bases:
                                continue
                            if conn.get("status")=="documentary_interstation_transfer_estimate" and (conn["to_hub"] in visited or any(c.get("status")=="documentary_interstation_transfer_estimate" for c in conns)):
                                continue
                            path=extend_hub_path(visited,nxt)
                            if path is None:
                                counters["interior_loop_rejected"] += 1
                                continue
                            key=(nxt["feed"],nxt["destination_stop_id"],nxt["trip_id"])
                            state=([*legs,nxt],[*conns,conn],path)
                            old=expanded.get(key)
                            if old is None or nxt["arrival_seconds"]<old[0][-1]["arrival_seconds"]:
                                expanded[key]=state
                    states=sorted(expanded.values(),key=lambda x:(x[0][-1]["arrival_seconds"],
                        x[0][-1]["destination_id"],x[0][-1]["feed"],x[0][-1]["trip_id"]))[:BEAM]
                    if len(expanded)>BEAM:
                        counters["beam_pruned"] += len(expanded)-BEAM
                    if not states:
                        break
    return {"service_date":day,"candidates":[best[k][1] for k in sorted(best)],
            "unresolved":[{"base_id":b,"destination_id":d,"direction":r,
                "status":"no_candidate_in_bounded_search"} for b,d,r in sorted(attempted-best.keys())],
            "diagnostics":dict(counters),
            **({"paired_extremes":[{"limit_seconds":k[-1],"candidate":v[1]} for k,v in paired_extremes.items()]}
               if pair_limits else {})}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--villages",type=Path)
    p.add_argument("--dutch",type=Path)
    p.add_argument("--focus-ledger",type=Path)
    p.add_argument("--focus-destination",action="append",default=[])
    p.add_argument("--morning-returns",action="store_true")
    p.add_argument("--paris-interstation",action="store_true")
    p.add_argument("--swiss-long",action="store_true")
    args=p.parse_args()
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    scope=json.loads(SCOPE.read_text(encoding="utf-8"))
    reports=load_reports(args.inputs,manifest)
    if args.villages:
        supplemental=json.loads(SCOPE.with_name("base04a_supplemental_2026_12.json").read_text(encoding="utf-8"))
        merge_villages(reports["fluo_integrated"],args.villages,supplemental["villages"])
    if args.dutch:
        meta=json.loads(SCOPE.with_name("base04a_nl_extended_2026_12.json").read_text(encoding="utf-8"))
        if hashlib.sha256(args.dutch.read_bytes()).hexdigest()!=meta["zip_sha256"]:
            raise ValueError("Dutch artifact hash mismatch")
        with zipfile.ZipFile(args.dutch) as z:
            if len(z.namelist())!=1:
                raise ValueError("Unexpected Dutch ZIP entries")
            nl=json.loads(z.read(z.namelist()[0]))
        if (nl["feed"]!="ovapi_nl" or nl["sha256"]!=meta["archive_sha256"]
            or [d["service_date"] for d in nl["days"]]!=manifest["service_dates"]
            or [d["utc_offset_seconds"] for d in nl["days"]]!=meta["utc_offsets_seconds"]
            or nl["promotion_count"]!=0 or nl["valid_for_2027"] is not False):
            raise ValueError("Dutch archive scope or status mismatch")
        reports["ovapi_nl"]=nl
    if args.swiss_long and (args.morning_returns or args.paris_interstation or not args.focus_ledger):
        raise ValueError("Swiss long-chain search must remain a separate focused supplement")
    if args.paris_interstation and (args.morning_returns or not args.focus_ledger):
        raise ValueError("Paris interstation requires a separate focused ledger search")
    if args.morning_returns and not args.focus_ledger:
        raise ValueError("Morning return supplement requires the current ledger")
    if args.focus_ledger:
        expected_sha=("79ac09f0dde81977a56faf8e918b99dc8adc978607bc924dde5c4b7479509f6a" if args.morning_returns else "bb8ba9529b6a33242908c7ecf7a511dcd24bcf96225fe330037bee71cbbab24f")
        if args.paris_interstation or args.swiss_long:
            expected_sha="d6b47da6f3fa48a0d2293365063d439f80a1e822af0e61c54e60d43945b98e40"
        if hashlib.sha256(args.focus_ledger.read_bytes()).hexdigest()!=expected_sha:
            raise ValueError("Focus ledger hash mismatch")
        with zipfile.ZipFile(args.focus_ledger) as z:
            ledger=json.loads(z.read("base04a-ledger.json"))
        if ledger["scope"]!=scope or ledger["qualified_count"]!=0:
            raise ValueError("Focus ledger scope mismatch")
        if args.swiss_long:
            targets={(r["base_id"],r["destination_id"],r["direction"]) for r in ledger["rows"]
                     if r["status"]=="no_evidence_in_bounded_search"
                     and not r.get("daytime_return_observations")
                     and r["destination_id"] in {"grindelwald","lauterbrunnen","wengen","oeschinen","rhine_falls"}}
            focus=sorted({d for b,d,r in targets})
        elif args.paris_interstation:
            targets={(r["base_id"],r["destination_id"],r["direction"]) for r in ledger["rows"]
                     if r["status"]=="no_evidence_in_bounded_search"
                     and not r.get("daytime_return_observations")
                     and r["destination_id"] in {"rennes","angers","le_mans","arras","annecy","dinan"}}
            focus=sorted({d for b,d,r in targets})
        elif args.morning_returns:
            missing={(r["base_id"],r["destination_id"],"inbound") for r in ledger["rows"]
                     if r["direction"]=="inbound" and r["status"]=="no_evidence_in_bounded_search"}
            longer={(r["base_id"],r["destination_id"],"inbound") for r in ledger["rows"]
                    if r["direction"]=="outbound" and r["status"]=="preliminary"
                    and min((v["best_sample_seconds"] for v in r["days"].values() if v["best_sample_seconds"] is not None),default=0)>3*3600}
            targets=missing & longer
            focus=sorted({d for b,d,r in targets})
        else:
            focus=sorted({r["destination_id"] for r in ledger["rows"]
                          if r["status"]=="no_evidence_in_bounded_search"})
        if args.focus_destination:
            if not set(args.focus_destination)<=set(focus):
                raise ValueError("Focused destination not unresolved in ledger")
            focus=sorted(set(args.focus_destination))
        expected={(b,d,r) for b in scope["base_ids"] for d in scope["destination_ids"] for r in WINDOWS}
        samples=[]
        for day in manifest["service_dates"]:
            sample_windows=({"inbound":(6*3600,15*3600)} if args.morning_returns else
                            {"outbound":(6*3600,12*3600),"inbound":(6*3600,22*3600)} if args.swiss_long else None)
            parts=[compose_day(reports,scope,day,focus=d,max_legs=6 if args.swiss_long else 5,windows=sample_windows,paris_interstation=args.paris_interstation) for d in focus]
            candidates=[c for part in parts for c in part["candidates"]]
            if args.morning_returns or args.paris_interstation or args.swiss_long:
                candidates=[c for c in candidates if (c["base_id"],c["destination_id"],c["direction"]) in targets]
            if args.paris_interstation:
                for c in candidates:
                    c["status"]="documentary_composition_only" if any(t["status"]=="documentary_interstation_transfer_estimate" for t in c["connections"]) else "candidate_only"
            found={(c["base_id"],c["destination_id"],c["direction"]) for c in candidates}
            samples.append({"service_date":day,"candidates":candidates,
                "unresolved":[{"base_id":b,"destination_id":d,"direction":r,
                "status":"no_candidate_in_bounded_search" if ((b,d,r) in targets if args.morning_returns or args.paris_interstation or args.swiss_long else d in focus) else "not_targeted_in_supplement"}
                for b,d,r in sorted(expected-found)],
                "diagnostics":{"focused_destinations":len(focus),"max_legs":6 if args.swiss_long else 5}})
    else:
        focus=[]
        samples=[compose_day(reports,scope,day) for day in manifest["service_dates"]]
    result={"schema_version":1,"source_run_id":manifest["run_id"],"days":samples,
        "max_legs":6 if args.swiss_long else 5 if focus else MAX_LEGS,"focused_destinations":focus,"max_duration_seconds":MAX_DURATION,"beam":BEAM,
        "villages_included":bool(args.villages),"dutch_included":bool(args.dutch),
        "sample_purpose":"swiss_long_chain_multiday_supplement" if args.swiss_long else "documentary_urban_transfer_supplement" if args.paris_interstation else "morning_return_for_multiday_trip_only" if args.morning_returns else "standard_directional_windows",
        "promotion_count":0,"valid_for_2027":False,"return_verified":False,
        "limitations":["Bounded candidate search, not exhaustive or optimal.",
            "Station identity and transfer hypotheses not commercial/operational verification.",
            "Oeschinen and Rhine Falls terminal proxies require last-mile evidence.",
            "No candidate is not evidence of absence. No independent corroboration."]}
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    union={(c["base_id"],c["destination_id"],c["direction"]) for d in samples for c in d["candidates"]}
    print("BASE04A_COMPOSE",json.dumps({"unique_relations":len(union),
        "days":[{"date":d["service_date"],"count":len(d["candidates"]),
                  "diagnostics":d["diagnostics"]} for d in samples]}),flush=True)


if __name__=="__main__":
    main()
