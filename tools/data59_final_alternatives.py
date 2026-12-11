"""DATA59 final targeted alternatives: Saumur via Paris and Kehl replacement buses.
Candidate-only exact GTFS row retention; do not promote automatically.
"""
import argparse
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
import zipfile
from tools import data57_transitous_review as review
from tools.data37_gtfs_candidates import active_services, rows, download_feed, check_archive
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data50b1_post_change_scan import verified_redirect

RAIL={
    "saumur_tours":{"from":"Saumur","to":"Saint-Pierre-des-Corps","departure":"15:55","arrival":"16:30","service":"4406"},
    "tours_paris":{"from":"Saint-Pierre-des-Corps","to":"Paris Montparnasse Hall 1 - 2","departure":"17:30","arrival":"18:36","service":"8318"},
    "karlsruhe_offenburg":{"from":"Karlsruhe Hbf","to":"Offenburg","departure":"07:08","arrival":"07:55","service":"004713"},
    "baden_offenburg":{"from":"Baden-Baden","to":"Offenburg","departure":"07:28","arrival":"07:55","service":"004713"},
    "karlsruhe_offenburg_2":{"from":"Karlsruhe Hbf","to":"Offenburg","departure":"08:08","arrival":"08:55","service":"004715"},
    "baden_offenburg_2":{"from":"Baden-Baden","to":"Offenburg","departure":"08:28","arrival":"08:55","service":"004715"},
}
for group in (("Karlsruhe Hbf","Karlsruhe Hauptbahnhof"),("Offenburg","Offenburg Bahnhof"),
              ("Saint-Pierre-des-Corps","Saint Pierre des Corps")):
    for name in group:
        review.ALIASES[review.norm(name)]=review.norm(group[0])
BUS={"431506":("08:18","08:45"),"431508":("09:18","09:45")}
def bus_scan(z):
    stops={s["stop_id"]:s for s in rows(z,"stops.txt")}
    routes={r["route_id"]:r for r in rows(z,"routes.txt") if r["route_type"] in ("3","200","201","202","204","700","702","704","715")}
    active=active_services(z,review.DAY)
    frequency={r["trip_id"] for r in rows(z,"frequencies.txt")}
    trips={r["trip_id"]:r for r in rows(z,"trips.txt") if r["route_id"] in routes and r["service_id"] in active and r["trip_id"] not in frequency}
    wanted={tid for tid,t in trips.items() if any(n in t["trip_id"] or t.get("trip_headsign")==n or t.get("trip_short_name")==n for n in BUS)}
    times={}
    for row in rows(z,"stop_times.txt"):
        if row["trip_id"] in wanted:
            times.setdefault(row["trip_id"],[]).append(row)
    result=[]
    for tid,rs in times.items():
        t=trips[tid]
        for n,(dep,arr) in BUS.items():
            if not (n in tid or t.get("trip_headsign")==n or t.get("trip_short_name")==n):
                continue
            for a in rs:
                if review.norm(stops[a["stop_id"]]["stop_name"])!="offenburg" or not a.get("departure_time") or review.seconds(a["departure_time"])!=review.seconds(dep) or a.get("pickup_type","") not in ("","0"):
                    continue
                for b in rs:
                    if review.norm(stops[b["stop_id"]]["stop_name"]) not in ("kehl","kehlbahnhof") or not b.get("arrival_time") or review.seconds(b["arrival_time"])!=review.seconds(arr) or b.get("drop_off_type","") not in ("","0"):
                        continue
                    if int(a["stop_sequence"])<int(b["stop_sequence"]):
                        result.append({"trip":t,"route":routes[t["route_id"]],"origin":a,"destination":b})
    selected={x[k]["stop_id"] for x in result for k in ("origin","destination")}
    service_ids={x["trip"]["service_id"] for x in result}
    return {"matches":result,"stops":[stops[s] for s in sorted(selected)],
            "calendar":[r for r in rows(z,"calendar.txt") if r["service_id"] in service_ids],
            "calendar_dates":[r for r in rows(z,"calendar_dates.txt") if r["service_id"] in service_ids and r["date"]=="20261220"]}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=("sncf","germany_regional"),required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    url,source,expected=review.FEEDS[a.feed]
    raw,final=download_feed(a.feed,source=(url,source))
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=expected or (not verified_redirect(a.feed,final) if a.feed in review.SOURCES else stable_final_url(final)!=url):
        raise ValueError("Unreviewed archive")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,a.feed)
        cal=calendar_metadata(z,review.DAY)
        if not cal["date_covered"] or not cal["active_services"]:
            raise ValueError("Date not covered")
        result=review.scan_archive(z,RAIL)
        if a.feed=="sncf":
            result["bus"]=bus_scan(z)
    result.update(feed=a.feed,source_url=source,archive_url=url,sha256=digest,service_date=review.DAY.isoformat(),
                  retrieved_at=datetime.now(timezone.utc).isoformat(),promotion_count=0,valid_for_2027=False)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DATA59_FINAL",a.feed,json.dumps({"rail":{k:len(v) for k,v in result["matches"].items()},
        "bus":len(result.get("bus",{}).get("matches",[]))}))
if __name__=="__main__":
    main()
