"""Focused January last-mile capture; exact previously reviewed stop IDs only."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.base04e_normal_week import BASES, DAYS, edge_plan
from tools.base04a_last_mile_scan import exact_stops
from tools.base04a_gtfs_pilot import SOURCES
from tools.base04a_corridor_scan import station_inventory
from tools.data55_final_gap_scan import LU_STOPS, SOURCES_ALL
from tools.data52_vianden_return_scan import endpoint_allowed
from tools.data37_gtfs_candidates import check_archive, collect, download_feed, rows, validate_batch_source
from tools.data37_crossfeed_candidates import calendar_metadata, offset_seconds, stable_final_url
from tools.data56_directed_scan import retain
from tools.base04a_corridor_compose import effective_rail

VILLAGES = {"eguisheim", "kaysersberg", "riquewihr", "haut_koenigsbourg"}
HUBS = {"colmar", "selestat", "mulhouse", "strasbourg"}
FEEDS = ("fluo_integrated", "lu")
LU_NAMES = {"luxembourg": "luxembourg_city", "ettelbruck": "ettelbruck", "vianden": "vianden"}


def scope(feed, stops, *, full_chain=False):
    if feed == "fluo_integrated":
        mapping = {sid: ident for sid, ident in station_inventory(feed, stops).items()
                   if ident in HUBS | {"riquewihr", "haut_koenigsbourg"}}
        mapping.update(exact_stops(stops))
        edges = {(h, v) for h in HUBS for v in VILLAGES}
        if full_chain:
            hubs = HUBS | {"saverne", "metz", "nancy", "luxembourg"}
            edges = edge_plan(VILLAGES | {"luxembourg"}, hubs)
            mapping.update({sid: ident for sid, ident in station_inventory(feed, stops).items()
                            if ident in set(BASES) | hubs})
    elif feed == "lu":
        mapping = {sid: ident for sid, ident in LU_STOPS.items()
                   if sid in stops and endpoint_allowed(LU_NAMES[ident], stops[sid])}
        edges = {("luxembourg", "ettelbruck"), ("ettelbruck", "vianden")}
    else:
        raise ValueError("Unexpected feed")
    return mapping, edges | {(b, a) for a, b in edges}


def allowed(feed, a, b, leg):
    if not 0 <= leg["departure_seconds"] < leg["arrival_seconds"] < 86400:
        return False
    if feed == "lu":
        if {a,b} == {"luxembourg", "ettelbruck"}:
            return effective_rail(leg)
        return (leg["route_type"] == "3" and leg.get("route_short_name") in ("180", "181")
                and {a,b} == {"ettelbruck", "vianden"})
    return True  # village modes and line identities retained for subsequent review


def scan(feed, *, full_chain=False):
    if feed == "fluo_integrated":
        url, source = SOURCES[feed]
        pinned = None
    else:
        url, source, pinned = SOURCES_ALL["lu"]
    raw, final = download_feed(feed, source=(url,source))
    digest = hashlib.sha256(raw).hexdigest()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z, feed)
        if feed == "fluo_integrated":
            final = validate_batch_source(feed, final, z)
        elif digest != pinned or stable_final_url(final) != url:
            raise ValueError("Unexpected Luxembourg archive identity")
        stops = {r["stop_id"]: r for r in rows(z,"stops.txt")}
        mapping, edges = scope(feed, stops, full_chain=full_chain)
        mapped = {p for p in edges if set(p) <= set(mapping.values())}
        days = []
        for day in DAYS:
            cal = calendar_metadata(z, day)
            found = {}
            def observe(a,b,l):
                if (a,b) not in mapped or mapping[l["origin_stop_id"]] != a or mapping[l["destination_stop_id"]] != b:
                    raise ValueError("Unexpected endpoint")
                if not allowed(feed,a,b,l):
                    return
                k = (a,b,l["trip_id"],l["origin_stop_id"],l["destination_stop_id"],
                     l["origin_stop_sequence"],l["destination_stop_sequence"])
                found[k] = {"base_id":a,"destination_id":b,"legs":[l]}
                if len(found)>100000:
                    raise ValueError("Bounded segment limit")
            stats = {}
            if mapped and cal["date_covered"] and cal["active_services"]:
                _, stats = collect(z,day,mapped,max_transfers=0,public_only=True,rail_only=False,
                    direct_observer=observe,include_metadata=True,station_matches=mapping,
                    endpoint_aliases={},transfer_links={},departure_window=(5*3600,23*3600))
            legs = [found[k] for k in sorted(found)]
            days.append({"service_date":day.isoformat(),"calendar":cal,"segments":legs,
                         "diagnostics":stats,"utc_offset_seconds":offset_seconds(z,day) if legs else None,
                         "source_rows":retain(z,legs,stops,day) if legs else {}})
            print("BASE04E_LAST_MILE_DAY",json.dumps({"feed":feed,"date":day.isoformat(),
                  "covered":bool(cal["date_covered"] and cal["active_services"]),
                  "segments":len(legs),"edges":sorted({(x["base_id"],x["destination_id"]) for x in legs})}),flush=True)
    return {"schema_version":1,"feed":feed,"source_url":source,"download_url":url,
            "final_url":stable_final_url(final),"sha256":digest,
            "planned_edges":sorted(edges),"mapped_edges":sorted(mapped),
            "endpoint_inventory":[{"identity":i,**stops[s]} for s,i in sorted(mapping.items())],
            "days":days,"promotion_count":0,"valid_for_2027":False,"return_verified":False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=FEEDS,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--full-chain",action="store_true",help="Capture base and hub legs in the same Fluo publication")
    a = p.parse_args()
    if a.full_chain and a.feed != "fluo_integrated":
        p.error("--full-chain requires Fluo")
    data = scan(a.feed, full_chain=a.full_chain)
    a.output.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_LAST_MILE",json.dumps({"feed":a.feed,"sha256":data["sha256"],
          "mapped_edges":len(data["mapped_edges"]),"identities":sorted({x["identity"] for x in data["endpoint_inventory"]})}),flush=True)


if __name__ == "__main__":
    main()
