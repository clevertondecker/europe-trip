"""Explicit January weekend complement, with one download per publication.

9/10 January are a separate representative weekend, not a substitution
for uncovered 16/17 January. Keep both dates and calendar gaps.
"""
import argparse
from datetime import date, datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.base04e_normal_week import edge_plan
from tools.base04e_international_week import GERMAN, BRIDGES, SOURCES as INT_SOURCES, valid_url
from tools.base04a_gtfs_pilot import SOURCES as FR_SOURCES
from tools.base04a_corridor_scan import station_inventory
from tools.base04a_corridor_compose import effective_rail
from tools.data37_gtfs_candidates import check_archive, collect, download_feed, rows, validate_batch_source
from tools.data37_crossfeed_candidates import calendar_metadata, offset_seconds, stable_final_url
from tools.data56_directed_scan import retain

DATES = tuple(date(2027,1,d) for d in (9,10,16,17))
SOURCES = {**FR_SOURCES, **{f:INT_SOURCES[f] for f in ("germany_long","germany_regional")}}


def permitted(feed,a,b,leg):
    if not 0 <= leg["departure_seconds"] < leg["arrival_seconds"] < 86400:
        return False
    if effective_rail(leg):
        return True
    return (feed=="fluo_integrated" and {a,b}=={"chatenois","selestat"}
            and leg["route_type"]=="3" and leg.get("route_short_name")=="P811")


def scan(feed):
    url,source=SOURCES[feed]
    raw,final=download_feed(feed,source=(url,source))
    digest=hashlib.sha256(raw).hexdigest()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,feed)
        if feed=="fluo_integrated":
            final=validate_batch_source(feed,final,z)
        elif feed=="sncf":
            if stable_final_url(final)!=url:
                raise ValueError("Unexpected SNCF redirect")
        elif not valid_url(feed,final):
            raise ValueError("Unexpected German redirect")
        edges=edge_plan(GERMAN,BRIDGES)
        wanted={i for p in edges for i in p}
        stops={r["stop_id"]:r for r in rows(z,"stops.txt")}
        mapping={s:i for s,i in station_inventory(feed,stops).items() if i in wanted}
        mapped={p for p in edges if set(p)<=set(mapping.values())}
        days=[]
        for day in DATES:
            cal=calendar_metadata(z,day)
            found={}
            def observe(a,b,l):
                if (a,b) not in mapped or mapping[l["origin_stop_id"]]!=a or mapping[l["destination_stop_id"]]!=b:
                    raise ValueError("Unexpected endpoint")
                if not permitted(feed,a,b,l):
                    return
                k=(a,b,l["trip_id"],l["origin_stop_id"],l["destination_stop_id"],l["origin_stop_sequence"],l["destination_stop_sequence"])
                if len(found)>=100000 and k not in found:
                    raise ValueError("Bounded segment limit")
                found[k]={"base_id":a,"destination_id":b,"legs":[l]}
            stats={}
            if mapped and cal["date_covered"] and cal["active_services"]:
                _,stats=collect(z,day,mapped,max_transfers=0,rail_only=feed!="fluo_integrated",
                    public_only=True,direct_observer=observe,include_metadata=True,station_matches=mapping,
                    endpoint_aliases={},transfer_links={},departure_window=(5*3600,23*3600))
            legs=[found[k] for k in sorted(found)]
            days.append({"service_date":day.isoformat(),"calendar":cal,"segments":legs,
                "diagnostics":stats,"utc_offset_seconds":offset_seconds(z,day) if legs else None,
                "source_rows":retain(z,legs,stops,day) if legs else {}})
            print("BASE04E_GERMAN_WEEKEND_DAY",json.dumps({"feed":feed,"date":day.isoformat(),
                "calendar":cal,"segments":len(legs)}),flush=True)
    return {"schema_version":1,"feed":feed,"source_url":source,"download_url":url,
        "final_url":stable_final_url(final),"sha256":digest,"retrieved_at":datetime.now(timezone.utc).isoformat(),
        "planned_edges":sorted(edges),"mapped_edges":sorted(mapped),
        "endpoint_inventory":[{"identity":i,**stops[s]} for s,i in sorted(mapping.items())],
        "days":days,"promotion_count":0,"return_verified":False,"valid_for_2027":False,
        "independent_corroboration":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=SOURCES,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    r=scan(a.feed)
    a.output.write_text(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_GERMAN_WEEKEND",json.dumps({"feed":a.feed,"sha256":r["sha256"],
        "days":[{"date":d["service_date"],"segments":len(d["segments"])} for d in r["days"]]}),flush=True)


if __name__=="__main__":
    main()
