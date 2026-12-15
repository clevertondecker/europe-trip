"""BASE04A round 3: multi-network corridor segment inventory.

Collect dated directed legs with raw evidence, not complete cross-network
itineraries. Labels are discovery candidates; no station equivalence or
automatic cross-feed joins. Never copy journeys from an existing base.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools import data56_directed_scan as common
from tools.data62_direct_scan import ALIASES as EXISTING_ALIASES
from tools.data55_final_gap_scan import identity as reviewed_gap_identity
from tools.data37_gtfs_candidates import (
    batch_endpoint_allowed, check_archive, collect, download_feed, norm, rows,
    validate_batch_source,
)
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url, offset_seconds
from tools.base04a_gtfs_pilot import SCOPE, DAYS, SOURCES, inventory
from destination_identity import canonical_destination_id

FEEDS = {**common.FEEDS, "fluo_integrated": (*SOURCES["fluo_integrated"], None)}
BASE_HUBS = {"strasbourg", "selestat", "colmar", "mulhouse", "basel", "saverne"}
GROUPS = {
    "germany": (
        {"strasbourg", "kehl", "offenburg", "freiburg", "basel", "basel_bad_bf",
         "karlsruhe", "saarbrucken", "stuttgart", "cologne"},
        {"aachen", "baden_baden", "cologne", "freiburg", "gengenbach", "heidelberg",
         "karlsruhe", "kehl", "lorrach", "offenburg", "saarbrucken", "stuttgart",
         "titisee", "triberg", "trier"}),
    "switzerland": (
        {"basel", "bern", "spiez", "interlaken_ost", "zurich", "lausanne", "lauterbrunnen", "grindelwald"},
        {"basel", "grindelwald", "interlaken", "lausanne", "lauterbrunnen", "lucerne",
         "kandersteg", "rhine_falls_north", "rhine_falls_south", "thun", "wengen"}),
    "benelux": (
        {"strasbourg", "metz", "luxembourg", "ettelbruck", "brussels_midi",
         "lille_flandres", "lille_europe", "cologne", "paris_nord", "amsterdam", "rotterdam", "liege", "arlon", "namur"},
        {"amsterdam", "arlon", "bruges_be", "brussels_midi", "brussels_central",
         "ghent", "liege", "lille_flandres", "lille_europe", "luxembourg",
         "namur", "rotterdam", "vianden", "esch"}),
    "france": (
        {"strasbourg", "selestat", "colmar", "mulhouse", "belfort", "metz", "nancy",
         "dijon", "paris_est", "paris_lyon", "paris_montparnasse", "paris_nord",
         "rennes", "lille_flandres", "lille_europe", "angers", "dol_de_bretagne", "lamballe"},
        {"angers", "annecy", "arras", "beaune", "belfort", "besancon", "colmar",
         "dijon", "dinan", "eguisheim", "epernay", "haguenau", "haut_koenigsbourg",
         "kaysersberg", "le_mans", "lyon", "metz", "mulhouse", "nancy", "obernai",
         "paris_est", "paris_lyon", "paris_montparnasse", "paris_nord", "reims",
         "rennes", "riquewihr", "saint_louis", "saint_malo", "saumur", "saverne",
         "selestat", "strasbourg", "thionville"}),
}
# Different city stations remain distinct; last-mile rail is not the attraction.
DESTINATION_PROXIES = {"paris_est": "paris", "paris_lyon": "paris",
    "paris_montparnasse": "paris", "paris_nord": "paris",
    "brussels_midi": "brussels", "brussels_central": "brussels",
    "lille_flandres": "lille", "lille_europe": "lille",
    "interlaken_ost": "interlaken", "kandersteg": "oeschinen",
    "rhine_falls_north": "rhine_falls", "rhine_falls_south": "rhine_falls"}
EXTRA = {
    "amsterdam": ["Amsterdam Centraal"], "rotterdam": ["Rotterdam Centraal"],
    "basel": ["Basel SBB", "Bâle SBB", "Bâle CFF"],
    "basel_bad_bf": ["Basel Bad Bf", "Basel Badischer Bahnhof"],
    "bern": ["Bern", "Bern Bahnhof"], "spiez": ["Spiez"],
    "interlaken_ost": ["Interlaken Ost"], "interlaken": ["Interlaken West"],
    "zurich": ["Zürich HB", "Zürich Hauptbahnhof"],
    "grindelwald": ["Grindelwald"], "lauterbrunnen": ["Lauterbrunnen"],
    "wengen": ["Wengen"], "thun": ["Thun"], "lausanne": ["Lausanne"],
    "kandersteg": ["Kandersteg"],
    "rhine_falls_north": ["Neuhausen Rheinfall"],
    "rhine_falls_south": ["Schloss Laufen am Rheinfall"],
    "gengenbach": ["Gengenbach", "Gengenbach Bahnhof"],
    "heidelberg": ["Heidelberg Hbf", "Heidelberg Hauptbahnhof"],
    "titisee": ["Titisee", "Titisee Bahnhof"], "triberg": ["Triberg", "Triberg Bahnhof"],
    "ettelbruck": ["Ettelbruck", "Ettelbruck Gare", "Ettelbruck, Gare"],
    "paris_est": ["Paris Est", "Paris-Est", "Paris Gare de l'Est"],
    "paris_nord": ["Paris Nord", "Paris Gare du Nord"],
    "paris_lyon": ["Paris Gare de Lyon", "Paris Gare de Lyon Hall 1 - 2", "Paris Gare de Lyon Hall 3"],
    "paris_montparnasse": ["Paris Montparnasse", "Paris Montparnasse Hall 1 - 2"],
    "brussels_midi": ["Bruxelles-Midi", "Brussel-Zuid", "Bruxelles Midi"],
    "brussels_central": ["Bruxelles-Central", "Brussel-Centraal"],
    "lille_flandres": ["Lille Flandres"], "lille_europe": ["Lille Europe"],
    "bruges_be": ["Bruges", "Brugge"],
    "eguisheim": ["Eguisheim", "Eguisheim Centre"],
    "kaysersberg": ["Kaysersberg", "Kaysersberg Porte Basse"],
    "lyon": ["Lyon Part Dieu", "Lyon Part-Dieu"],
    "ghent": ["Gent-Sint-Pieters", "Gent Sint Pieters", "Gand-Saint-Pierre", "Gand Saint-Pierre"],
    "dol_de_bretagne": ["Dol-de-Bretagne", "Dol de Bretagne"], "lamballe": ["Lamballe"],
}
SPLIT = {"paris", "brussels", "lille", "interlaken", "oeschinen", "rhine_falls", "basel"}
# All destination IDs must be included in the planned corridor inventory.
def edge_plan(scope):
    bases = set(scope["base_ids"])
    edges = {(b,h) for b in bases for h in BASE_HUBS}
    targets = set()
    for hubs, destinations in GROUPS.values():
        targets |= destinations
        edges |= {(h,d) for h in hubs for d in destinations | hubs if h != d}
        edges |= {(b,h) for b in bases for h in hubs & BASE_HUBS}
    covered = {DESTINATION_PROXIES.get(d,d) for d in targets}
    if covered != set(scope["destination_ids"]):
        raise ValueError(f"Corridor scope mismatch: missing={set(scope['destination_ids'])-covered}, extra={covered-set(scope['destination_ids'])}")
    return edges | {(b,a) for a,b in edges}


def station_inventory(feed, stops):
    mapping = inventory(feed, stops)
    mapping = {s:i for s,i in mapping.items() if i not in SPLIT}
    lookup = defaultdict(set)
    for ident, names in {**EXISTING_ALIASES, **EXTRA}.items():
        if ident in SPLIT and ident not in EXTRA:
            continue
        for label in names:
            lookup[norm(label)].add(canonical_destination_id(ident))
    for sid, stop in stops.items():
        ids = {i for i in lookup.get(norm(stop["stop_name"]), ())
               if batch_endpoint_allowed("luxembourg_city" if i == "luxembourg" else i, stop)}
        if len(ids) == 1 and sid not in mapping:
            mapping[sid] = ids.pop()
    # Reuse only exact, already-reviewed DATA55 identifiers for known gaps.
    if feed in ("sncf", "fluo_integrated", "lu", "sncb"):
        old = reviewed_gap_identity("fluo" if feed == "fluo_integrated" else feed, stops)
        for sid, ident in old.items():
            if ident in ("metz", "ettelbruck", "vianden", "haut_koenigsbourg"):
                mapping[sid] = ident
    # For discovered aliases the raw ID, geography and station must be reviewed.
    # New candidates may not re-enter via a generic alias.
    candidate_stops = inventory_candidates(feed, stops)
    return {s:i for s,i in mapping.items() if i not in ("barr","benfeld","brumath","rouffach","chatenois")
            or s in candidate_stops}


def inventory_candidates(feed, stops):
    return {s for s,i in inventory(feed, stops).items()
            if i in ("barr","benfeld","brumath","rouffach","chatenois")}


def gap_stop_diagnostics(stops):
    """Discovery only: never automatically route fuzzy station labels."""
    targets = {"eguisheim": ("eguisheim",), "kaysersberg": ("kaysersberg",),
               "ghent": ("gent", "gand"), "vianden": ("vianden",),
               "ettelbruck": ("ettelbruck",), "metz": ("metz",),
               "wengen": ("wengen",), "rotterdam": ("rotterdam",),
               "dinan": ("dinan",)}
    out = {}
    for ident, terms in targets.items():
        candidates = [s for s in stops.values() if any(t in norm(s["stop_name"]) for t in terms)]
        out[ident] = {"total": len(candidates), "truncated": len(candidates)>250,
                      "stops": sorted(candidates, key=lambda s:s["stop_id"])[:250]}
    return out


def scan(feed, scope, days):
    url, source, pinned = FEEDS[feed]
    raw, final = download_feed(feed, source=(url,source))
    digest = hashlib.sha256(raw).hexdigest()
    if pinned and digest != pinned:
        raise ValueError("Pinned archive changed")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,feed)
        if feed == "fluo_integrated":
            final = validate_batch_source(feed,final,z)
        elif not (common.verified_redirect(feed,final) if feed in common.SOURCES else stable_final_url(final)==url):
            raise ValueError("Unexpected archive redirect")
        stops = {r["stop_id"]:r for r in rows(z,"stops.txt")}
        mapping = station_inventory(feed,stops)
        planned = edge_plan(scope)
        identities = set(mapping.values())
        eligible = {p for p in planned if set(p)<=identities}
        samples = []
        for day in days:
            cal = calendar_metadata(z,day)
            direct = {}
            def observe(a,b,leg):
                key=(a,b,leg["trip_id"],leg["origin_stop_id"],leg["destination_stop_id"],
                     leg["origin_stop_sequence"],leg["destination_stop_sequence"])
                if len(direct)>=100000 and key not in direct:
                    raise ValueError("Bounded segment limit exceeded")
                direct[key]={"base_id":a,"destination_id":b,"legs":[leg]}
            if eligible and cal["date_covered"] and cal["active_services"]:
                _,stats=collect(z,day,eligible,max_transfers=0,
                    rail_only=feed not in ("fluo_integrated","lu"),
                    public_only=True,direct_observer=observe,include_metadata=True,
                    station_matches=mapping,endpoint_aliases={},transfer_links={},
                    departure_window=(5*3600,23*3600))
            else:
                stats={}
            legs=[direct[k] for k in sorted(direct)]
            for item in legs:
                l=item["legs"][0]
                if ((item["base_id"],item["destination_id"]) not in eligible
                    or mapping[l["origin_stop_id"]]!=item["base_id"]
                    or mapping[l["destination_stop_id"]]!=item["destination_id"]):
                    raise ValueError("Segment scope mismatch")
            samples.append({"service_date":day.isoformat(),"calendar":cal,
                "utc_offset_seconds":offset_seconds(z,day) if legs else None,
                "segments":legs,"diagnostics":stats,
                "source_rows":common.retain(z,legs,stops,day)})
        planned_identities={k for p in planned for k in p}
        endpoint_rows=[{"identity":i,**stops[s]} for s,i in sorted(mapping.items())
                       if i in planned_identities]
    return {"schema_version":1,"feed":feed,"source_url":source,"download_url":url,
            "final_url":stable_final_url(final),"sha256":digest,
            "retrieved_at":datetime.now(timezone.utc).isoformat(),"planned_edges":sorted(planned),
            "mapped_edges":sorted(eligible),"endpoint_inventory":endpoint_rows,
            "destination_proxies":DESTINATION_PROXIES,"gap_stop_diagnostics":gap_stop_diagnostics(stops),
            "days":samples,"promotion_count":0,
            "valid_for_2027":False,"return_verified":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=FEEDS,required=True)
    p.add_argument("--phase",choices=("pilot","all"),default="pilot")
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    days=DAYS if args.phase=="all" else (DAYS[1],)
    data=scan(args.feed,json.loads(SCOPE.read_text(encoding="utf-8")),days)
    args.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04A_CORRIDORS",json.dumps({"feed":args.feed,"planned":len(data["planned_edges"]),
        "mapped":len(data["mapped_edges"]),"days":[{"date":d["service_date"],
            "segments":len(d["segments"]),"edges":len({(s["base_id"],s["destination_id"]) for s in d["segments"]})}
            for d in data["days"]]}),flush=True)


if __name__=="__main__":
    main()
