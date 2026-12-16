"""International priority corridor capture for the same January week.

Download each external publication once. Retain exact original segments and
calendar gaps, not confirmed cross-network journeys or production rows.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
from urllib.parse import urlsplit
import zipfile

from tools.base04e_normal_week import BASES, DAYS, HUBS, edge_plan
from tools.base04a_corridor_scan import station_inventory
from tools.base04a_corridor_compose import effective_rail
from tools.data50b1_post_change_scan import SWISS_SOURCE, PINNED, verified_redirect
from tools.data37_gtfs_candidates import check_archive, collect, download_feed, rows
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url, offset_seconds
from tools.data56_directed_scan import retain

SOURCES={
    "germany_long":("https://download.gtfs.de/germany/fv_free/latest.zip","https://gtfs.de/de/feeds/de_fv/"),
    "germany_regional":("https://download.gtfs.de/germany/rv_free/latest.zip","https://gtfs.de/de/feeds/de_rv/"),
    "swiss":SWISS_SOURCE,
}
GERMAN=("freiburg","gengenbach","baden_baden","karlsruhe","heidelberg","titisee","triberg")
SWISS=("interlaken","lauterbrunnen","thun","rhine_falls")
TARGETS={"germany_long":GERMAN,"germany_regional":GERMAN,"swiss":SWISS}
BRIDGES=HUBS|{"kehl","offenburg","freiburg","karlsruhe","basel_bad_bf","bern","spiez","interlaken_ost","zurich"}


def valid_url(feed, final):
    if feed=="swiss":
        return verified_redirect(feed,final)
    u=urlsplit(final); expected=urlsplit(SOURCES[feed][0])
    # The rolling endpoint must remain on the documented HTTPS publisher.
    return (u.scheme=="https" and u.netloc==expected.netloc
            and u.path.startswith(expected.path.rsplit("/",1)[0]+"/")
            and u.path.endswith(".zip"))


def scan(feed):
    url,source=SOURCES[feed]
    data,final=download_feed(feed,source=(url,source))
    if not valid_url(feed,final):
        raise ValueError("Unexpected international feed redirect")
    sha=hashlib.sha256(data).hexdigest()
    if feed=="swiss" and sha!=PINNED["swiss"]:
        raise ValueError("Previously reviewed Swiss archive changed")
    edges=edge_plan(TARGETS[feed],BRIDGES)
    wanted={i for p in edges for i in p}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        check_archive(z,feed)
        stops={r["stop_id"]:r for r in rows(z,"stops.txt")}
        mapping={s:i for s,i in station_inventory(feed,stops).items() if i in wanted}
        eligible={p for p in edges if set(p)<=set(mapping.values())}
        samples=[]
        for day in DAYS:
            cal=calendar_metadata(z,day)
            found={}
            def observe(a,b,l):
                if not effective_rail(l) or not 0<=l["departure_seconds"]<l["arrival_seconds"]<86400:
                    return
                if (a,b) not in eligible or mapping[l["origin_stop_id"]]!=a or mapping[l["destination_stop_id"]]!=b:
                    raise ValueError("Unexpected endpoint")
                k=(a,b,l["trip_id"],l["origin_stop_id"],l["destination_stop_id"],l["origin_stop_sequence"],l["destination_stop_sequence"])
                if len(found)>=100000 and k not in found:
                    raise ValueError("Bounded segment limit exceeded")
                found[k]={"base_id":a,"destination_id":b,"legs":[l]}
            stats={}
            if cal["date_covered"] and cal["active_services"] and eligible:
                _,stats=collect(z,day,eligible,max_transfers=0,rail_only=True,
                    public_only=True,direct_observer=observe,include_metadata=True,
                    station_matches=mapping,endpoint_aliases={},transfer_links={},departure_window=(5*3600,23*3600))
            legs=[found[k] for k in sorted(found)]
            sample={"service_date":day.isoformat(),"calendar":cal,"segments":legs,
                    "diagnostics":stats,"utc_offset_seconds":offset_seconds(z,day) if legs else None,
                    "source_rows":retain(z,legs,stops,day) if legs else {}}
            samples.append(sample)
            print("BASE04E_INTERNATIONAL_DAY",json.dumps({"feed":feed,"date":day.isoformat(),
                "calendar":cal,"segments":len(legs),"edges":len({(l["base_id"],l["destination_id"]) for l in legs})}),flush=True)
    return {"schema_version":1,"feed":feed,"source_url":source,"download_url":url,
            "final_url":stable_final_url(final),"sha256":sha,"retrieved_at":datetime.now(timezone.utc).isoformat(),
            "planned_edges":sorted(edges),"mapped_edges":sorted(eligible),
            "endpoint_inventory":[{"identity":i,**stops[s]} for s,i in sorted(mapping.items())],
            "days":samples,"promotion_count":0,"valid_for_2027":False,"return_verified":False,
            "independent_corroboration":False}


def summary(data):
    return {"feed":data["feed"],"sha256":data["sha256"],"mapped":sorted({s["identity"] for s in data["endpoint_inventory"]}),
            "planned_edges":len(data["planned_edges"]),"mapped_edges":len(data["mapped_edges"]),
            "covered_days":[d["service_date"] for d in data["days"] if d["calendar"]["date_covered"] and d["calendar"]["active_services"]],
            "days":[{"date":d["service_date"],"segments":len(d["segments"])} for d in data["days"]]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=SOURCES,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    data=scan(a.feed)
    a.output.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_INTERNATIONAL",json.dumps(summary(data),ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
