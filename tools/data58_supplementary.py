"""DATA58 targeted supplementary research, candidate-only, no Transitous calls."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from datetime import datetime, timezone
import zipfile

from tools.data37_gtfs_candidates import collect, rows, active_services, download_feed, check_archive, norm
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data56_directed_scan import DAY, FEEDS, retain
from tools.data50b1_post_change_scan import verified_redirect

# Explicit SNCF UIC station numbers; no association with urban bus stops.
UIC = {"87487603":"saumur", "87484006":"angers", "87396002":"le_mans",
       "87471003":"rennes", "87171009":"reims", "87342014":"arras",
       "87478164":"dinan", "87478107":"saint_malo", "87182014":"colmar",
       "85000109":"basel"}
OUT = {("reims","saumur"),("arras","saumur"),("reims","dinan"),("arras","dinan")}
BACK = {("saumur","angers"),("saumur","le_mans"),("saumur","rennes"),
        ("saint_malo","rennes")}
BREIZH = ("https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/81463/81463.20261209.122302.156928.zip",
          "https://transport.data.gouv.fr/resources/81463")

def rail(z):
    stops = {r["stop_id"]:r for r in rows(z,"stops.txt")}
    mapping = {sid:UIC[sid[-8:]] for sid,s in stops.items()
               if sid.startswith("StopPoint:OCE") and sid[-8:] in UIC
               and s.get("location_type") in (None,"","0")}
    result, retained = {}, []
    for name,pairs,window,transfers in (
        ("outbound",OUT,(6*3600,12*3600),2),
        ("return",BACK,(15*3600,21*3600),2),
        ("colmar_basel",{("colmar","basel")},(6*3600,18*3600),0)):
        direct = []
        def observe(a,b,leg):
            if leg["arrival_seconds"] < 86400:
                direct.append({"base_id":a,"destination_id":b,"legs":[leg],
                               "duration_seconds":leg["arrival_seconds"]-leg["departure_seconds"]})
        found,stats = collect(z,DAY,pairs,max_transfers=transfers,rail_only=True,
                              direct_observer=observe,station_matches=mapping,
                              endpoint_aliases={},include_metadata=True,
                              transfer_links={},departure_window=window)
        found = [c for c in found if c["legs"][-1]["arrival_seconds"] < 86400]
        direct.sort(key=lambda c:(c["base_id"],c["destination_id"],c["legs"][0]["departure_seconds"],c["legs"][0]["trip_id"]))
        retained.extend(found+direct)
        result[name] = {"scope":sorted(pairs),"best":found,"direct":direct,"diagnostics":stats}
    return {"groups":result,"source_rows":retain(z,retained,stops,DAY)}

def bus(z):
    stops = {r["stop_id"]:r for r in rows(z,"stops.txt")}
    routes = {r["route_id"]:r for r in rows(z,"routes.txt") if r.get("route_short_name")=="507"}
    active = active_services(z,DAY)
    frequency = {r["trip_id"] for r in rows(z,"frequencies.txt")}
    trips = {r["trip_id"]:r for r in rows(z,"trips.txt")
             if r["route_id"] in routes and r["service_id"] in active and r["trip_id"] not in frequency}
    wanted = {sid for sid,s in stops.items() if norm(s["stop_name"]) in
              {norm("Place Pasteur"),norm("Place /Duclos"),norm("Gare routière")}}
    times = {}
    for r in rows(z,"stop_times.txt"):
        if r["trip_id"] in trips and r["stop_id"] in wanted:
            times.setdefault(r["trip_id"],[]).append(r)
    # Retain all candidate endpoint rows. No same-city station equivalence.
    selected = set(times)
    service_ids = {trips[t]["service_id"] for t in selected}
    selected_stops = {r["stop_id"] for rr in times.values() for r in rr}
    return {"routes":list(routes.values()),"trips":[trips[t] for t in sorted(selected)],
            "stops":[stops[s] for s in sorted(selected_stops)],"stop_times":times,
            "calendar":[r for r in rows(z,"calendar.txt") if r["service_id"] in service_ids],
            "calendar_dates":[r for r in rows(z,"calendar_dates.txt") if r["service_id"] in service_ids and r["date"]==DAY.strftime("%Y%m%d")],
            "transfers":[r for r in rows(z,"transfers.txt") if r.get("from_stop_id") in selected_stops or r.get("to_stop_id") in selected_stops]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=("sncf","breizhgo35"),required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    url,source,expected=FEEDS["sncf"] if a.feed=="sncf" else (*BREIZH,None)
    raw,final=download_feed(a.feed,source=(url,source))
    digest=hashlib.sha256(raw).hexdigest()
    if a.feed=="sncf":
        if digest!=expected or not verified_redirect("sncf",final):
            raise ValueError("SNCF archive changed")
    elif stable_final_url(final)!=url:
        raise ValueError("Unexpected BreizhGo archive redirect")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,a.feed)
        cal=calendar_metadata(z,DAY)
        if not cal["date_covered"] or not cal["active_services"]:
            raise ValueError("Day not covered")
        result=rail(z) if a.feed=="sncf" else bus(z)
    payload={**result,"feed":a.feed,"source_url":source,"archive_url":url,
             "final_url":stable_final_url(final),"sha256":digest,"calendar_summary":cal,
             "service_date":DAY.isoformat(),"retrieved_at":datetime.now(timezone.utc).isoformat(),
             "promotion_count":0,"valid_for_2027":False}
    a.output.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if a.feed=="sncf":
        print("DATA58_FOCUS",json.dumps({k:{"best":v["best"],"direct_count":len(v["direct"])} for k,v in result["groups"].items()},ensure_ascii=False))
    else:
        print("DATA58_BUS",json.dumps({"routes":len(result["routes"]),"trips":len(result["trips"]),"stops":result["stops"]},ensure_ascii=False))

if __name__=="__main__":
    main()
