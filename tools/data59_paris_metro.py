"""DATA59: bounded review of metro line 4 at the three Paris rail terminals.
Exact source rows, candidate only. No inference of pedestrian connections.
"""
import argparse
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
import zipfile
from collections import defaultdict
from tools.data37_gtfs_candidates import active_services, rows, download_feed, check_archive, norm
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data56_directed_scan import DAY, retain

URL="https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/80921/80921.20261211.122645.600632.zip"
SOURCE="https://transport.data.gouv.fr/resources/80921"
START="IDFM:462996"
ENDS={"IDFM:22153","IDFM:463022"}
# Gare du Nord is separately identified by stop name and mode, not conflated
# with Gare de l'Est. Exact observed stop IDs retained for human review.
def scan(z):
    stops={r["stop_id"]:r for r in rows(z,"stops.txt")}
    ends=ENDS | {sid for sid,s in stops.items() if norm(s["stop_name"])=="garedunord"}
    routes={r["route_id"]:r for r in rows(z,"routes.txt")
            if r["route_type"] in ("1","400","401","402") and r.get("route_short_name")=="4"}
    active=active_services(z,DAY)
    frequency={r["trip_id"] for r in rows(z,"frequencies.txt")}
    trips={r["trip_id"]:r for r in rows(z,"trips.txt") if r["route_id"] in routes
           and r["service_id"] in active and r["trip_id"] not in frequency}
    times=defaultdict(list)
    for r in rows(z,"stop_times.txt"):
        if r["trip_id"] in trips and r["stop_id"] in ({START}|ends):
            times[r["trip_id"]].append(r)
    def minute(s):
        h,m,sec=map(int,s.split(":"))
        return h*60+m+sec/60
    matches=[]
    for tid,rs in times.items():
        for a in rs:
            if a["stop_id"]!=START or a.get("pickup_type","") not in ("","0") or not a["departure_time"]:
                continue
            dep=minute(a["departure_time"])
            if not (20*60+24<=dep<=20*60+40 or 18*60+58<=dep<=19*60+10 or 21*60+2<=dep<=21*60+10):
                continue
            for b in rs:
                if b["stop_id"] not in ends or b.get("drop_off_type","") not in ("","0") or not b["arrival_time"]:
                    continue
                arr=minute(b["arrival_time"])
                if int(a["stop_sequence"])<int(b["stop_sequence"]) and dep<arr<=dep+30:
                    matches.append({"legs":[{"trip_id":tid,"origin_stop_id":a["stop_id"],
                                           "destination_stop_id":b["stop_id"]}],
                                    "origin":a,"destination":b})
    return {"candidates":matches,"source_rows":retain(z,matches,stops,DAY),
            "matched_routes":list(routes.values())}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    raw,final=download_feed("idfm",source=(URL,SOURCE))
    if stable_final_url(final)!=URL:
        raise ValueError("Unexpected archive redirect")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,"idfm")
        cal=calendar_metadata(z,DAY)
        if not cal["date_covered"] or not cal["active_services"]:
            raise ValueError("Date not covered")
        result=scan(z)
    payload={**result,"source_url":SOURCE,"archive_url":URL,"sha256":hashlib.sha256(raw).hexdigest(),
             "service_date":DAY.isoformat(),"retrieved_at":datetime.now(timezone.utc).isoformat(),
             "calendar_summary":cal,"promotion_count":0,"valid_for_2027":False}
    a.output.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DATA59_METRO",json.dumps({"candidates":len(result["candidates"]),
          "matches":[[x["origin"]["trip_id"],x["origin"]["departure_time"],
                      x["destination"]["stop_id"],x["destination"]["arrival_time"]]
                     for x in result["candidates"]]},ensure_ascii=False))
if __name__=="__main__":
    main()
