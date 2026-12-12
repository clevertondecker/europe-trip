"""DATA63: bounded, candidate-only corridor scan for the three shortlisted bases."""
import argparse
from datetime import date, datetime, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
import zipfile

from tools import data56_directed_scan as common
from tools.data62_direct_scan import ALIASES
from tools.data37_gtfs_candidates import collect, rows, download_feed, check_archive, batch_endpoint_allowed, norm
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url, offset_seconds

ROOT = common.ROOT
PLAN = ROOT / "docs/audits/data63_priority_plan.json"
DAY = date(2026, 12, 20)
FOCUS = {"selestat", "saverne", "saint_louis"}
FEEDS = {k: common.FEEDS[k] for k in ("sncf", "swiss", "germany_regional", "germany_long")}
WINDOWS = {"outbound": (6*3600,12*3600), "inbound": (15*3600,22*3600)}
EXTRA = {"basel": ["Basel SBB", "Bâle SBB", "Bâle CFF"],
         "basel_bad_bf": ["Basel Bad Bf", "Basel Badischer Bahnhof"],
         "lorrach": ["Lörrach Hbf", "Lörrach Hauptbahnhof", "Lörrach", "Lörrach Bahnhof"],
         "offenburg": ["Offenburg", "Offenburg Bahnhof", "Offenburg Hbf"],
         "kehl": ["Kehl", "Kehl Bahnhof"],
         "baden_baden": ["Baden-Baden", "Baden-Baden Bahnhof"],
         "karlsruhe": ["Karlsruhe Hbf", "Karlsruhe Hauptbahnhof"],
         "haguenau": ["Haguenau"],
         "paris": ["Paris Est", "Paris-Est", "Paris Gare de l'Est", "Paris Gare de Lyon",
                   "Paris Gare de Lyon Hall 1 - 2", "Paris Gare de Lyon Hall 3"]}
CORRIDORS = [
    (b, "strasbourg", d) for b in sorted(FOCUS) for d in ("kehl","offenburg","baden_baden","karlsruhe","haguenau")
    if not (d == "haguenau" and b != "saint_louis")
] + [
    (b, "strasbourg", "offenburg", d) for b in sorted(FOCUS) for d in ("baden_baden","karlsruhe")
] + [
    ("saverne","basel","lorrach"), ("saverne","strasbourg","basel","lorrach"),
    ("saverne","basel","basel_bad_bf","lorrach"),
    ("saint_louis","mulhouse","paris"), ("saint_louis","strasbourg","paris"),
    ("saint_louis","basel","paris")
]
# Explicit direction search; reversing the template is not reversing evidence.
CORRIDORS += [tuple(reversed(c)) for c in CORRIDORS]
EDGES = {edge for c in CORRIDORS for edge in zip(c,c[1:])}


def scope():
    p = json.loads(PLAN.read_text(encoding="utf-8"))
    if p["schema_version"] != 1 or p["promotion_count"] != 0 or p["valid_for_2027"] is not False:
        raise ValueError("Invalid DATA63 plan")
    out = {r:set() for r in WINDOWS}
    for item in p["pairs"] + p["improvements"]:
        a,b,r = item["origin"],item["destination"],item["role"]
        if a == b or (a,b) in out["outbound"] | out["inbound"]:
            raise ValueError("Duplicate pair")
        if (r == "outbound" and a not in FOCUS) or (r == "inbound" and b not in FOCUS):
            raise ValueError("Out-of-scope base")
        out[r].add((a,b))
    if sum(map(len,out.values())) != 30:
        raise ValueError("Unexpected plan size")
    return out


def endpoint_filter(ident, stop):
    if not batch_endpoint_allowed(ident, stop):
        return False
    if ident == "lorrach":
        return (abs(float(stop["stop_lat"])-47.614053)<=.004 and
                abs(float(stop["stop_lon"])-7.66542)<=.004)
    return True


def run(feed):
    url,source,expected = FEEDS[feed]
    raw,final = download_feed(feed,source=(url,source))
    digest = sha256(raw).hexdigest()
    if digest != expected or not (common.verified_redirect(feed,final) if feed in common.SOURCES else stable_final_url(final)==url):
        raise ValueError("Unreviewed archive")
    common.ALIASES = {**ALIASES, **EXTRA}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,feed)
        cal = calendar_metadata(z,DAY)
        if not cal["date_covered"] or not cal["active_services"]:
            raise ValueError("Date not covered")
        stops = {r["stop_id"]:r for r in rows(z,"stops.txt")}
        mapping = {sid:ident for sid,ident in common.endpoint_inventory(feed,stops).items()
                   if endpoint_filter(ident,stops[sid])}
        # Explicit Basel station separation; no label-only cross-feed transfer.
        mapping = {sid:ident for sid,ident in mapping.items()
                   if ident != "basel" or norm(stops[sid]["stop_name"]) in {"baselsbb","balesbb","balecff"}}
        identities = set(mapping.values())
        opts = dict(rail_only=True, include_metadata=True, endpoint_aliases={},
                    station_matches=mapping, endpoint_filter=endpoint_filter, transfer_links={})
        result, retained = {}, []
        for role,pairs in scope().items():
            mapped = {(a,b) for a,b in pairs if {a,b} <= identities}
            candidates,stats = collect(z,DAY,mapped,max_transfers=2,departure_window=WINDOWS[role],**opts) if mapped else ([],{})
            for c in candidates:
                c["direction_role"] = role
                if (c["base_id"],c["destination_id"]) not in mapped or c["valid_for_2027"] or c["return_verified"]:
                    raise ValueError("Invalid candidate")
            result[role] = {"scope":sorted(pairs),"mapped_scope":sorted(mapped),"candidates":candidates,"diagnostics":stats}
            retained.extend(candidates)
        samples = {}
        def observe(a,b,leg):
            key = (a,b,leg["trip_id"],leg["origin_stop_id"],leg["destination_stop_id"],
                   leg["origin_stop_sequence"],leg["destination_stop_sequence"])
            samples[key] = {"base_id":a,"destination_id":b,"legs":[leg]}
        edges = {(a,b) for a,b in EDGES if {a,b} <= identities}
        if edges:
            collect(z,DAY,edges,max_transfers=0,direct_observer=observe,departure_window=(6*3600,22*3600),**opts)
        segments = [samples[k] for k in sorted(samples)]
        retained.extend(segments)
        for c in retained:
            if mapping.get(c["legs"][0]["origin_stop_id"]) != c["base_id"] or mapping.get(c["legs"][-1]["destination_stop_id"]) != c["destination_id"]:
                raise ValueError("Endpoint mapping mismatch")
        source_rows = common.retain(z,retained,stops,DAY)
        offset = offset_seconds(z,DAY)
    return dict(schema_version=1,feed=feed,service_date=DAY.isoformat(),source_url=source,
        archive_url=url,final_url=stable_final_url(final),sha256=digest,retrieved_at=datetime.now(timezone.utc).isoformat(),
        calendar=cal,utc_offset_seconds=offset,roles=result,segments=segments,source_rows=source_rows,
        promotion_count=0,valid_for_2027=False,limitations=["Candidate only; no automatic admission.",
        "Nominal dated sample, not actual operation or September 2027 timetable.",
        "Separate station identities; cross-feed segments require individual interchange review."])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=FEEDS,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    result=run(args.feed)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DATA63",args.feed,{k:len(v["candidates"]) for k,v in result["roles"].items()},len(result["segments"]))


if __name__=="__main__":
    main()
